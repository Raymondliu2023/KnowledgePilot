# Multi-Dimensional CPC (MCPC) System – Design Review Summary

Version: 1.0  
Status: Draft (Derived from original design review + analysis)  
Related Doc: `docs/risk-register.md`

---
## 1. Executive Overview
The MCPC system introduces configurable Cost-Per-Click (CPC) pricing across multiple business dimensions (e.g., partner, market, device, vertical, placement). Phase 1 deliberately ships a **Flat Mode** (single effective CPC per feature scope) while building a **scalable foundation** for future Base+Multiplier (B+M) expansion. Key priorities are correctness, auditability, rollback safety, and low operational friction.

Core goals:
- Increase pricing flexibility while preventing revenue leakage.
- Provide deterministic, explainable CPC resolution ("most-specific-wins").
- Support rapid config iteration via versioned snapshots (immutable + traceable).
- Minimize runtime latency (O(1) Redis lookup) and blast radius via safe Shadow launch.

Non-goals (Phase 1): Real-time editing UI, multiplier chaining, cross-feature config unification.

---
## 2. Scope & Out-of-Scope
In Scope (Phase 1):
- Flat Mode CPC resolution
- Dimension canonicalization, alias + wildcard expansion
- Versioned storage pipeline (author → validate → publish → load → serve)
- Shadow + Controlled (partial) rollout gating
- Observability: coverage, fallback ratio, Redis latency, revenue deltas
- Auditable S3 snapshot lineage & rollback

Out of Scope (Phase 1):
- Multiplier stacking (Base+Multiplier engine)
- Self-serve UI / Workflow engine
- Real-time invalidation / streaming reloads
- Cross-feature shared targeting language

---
## 3. Architecture (High Level)
```
 Authoring (YAML/JSON) --> Validation (Spark batch) --> Expansion (wildcards/aliases) -->
 Canonical Snapshot (S3, immutable) --> 'current.version' pointer --> Loader (lock + integrity) -->
 Redis Serving Layer --> Runtime Resolver (O(1) fetch) --> Metrics / Logs --> Reporting & Monitoring
```

### Key Components
| Component | Responsibility | Notes |
|-----------|----------------|-------|
| Author Specs | Source-of-truth config authored in repo or UI (future) | Must be deterministic & linted |
| Validator (Spark) | Structural + semantic checks; dimension coverage stats | Blocks publish on hard errors |
| Expander | Wildcard & alias materialization to explicit key space | Pre-compute to reduce runtime cost |
| Snapshot Writer | Writes timestamped immutable bundles + manifest | E.g. `s3://.../snapshots/2025-08-21T12:34:56Z/...` |
| Version Pointer | `current.version` small file pointing to active snapshot | Enables atomic promotion & rollback |
| Loader | Grabs pointer, idempotently loads into Redis under new namespace | Uses distributed lock (e.g. SETNX) |
| Runtime Resolver | Computes dimension key → fetches value → applies precedence rule | Strict precedence ladder |
| Observability Layer | Emits metrics, structured logs, diff events | Required for Shadow SLO gates |
| Reporting Pipeline | Downstream Click + Partner join for revenue QA | Correlates pre/post deltas |

---
## 4. Data & Versioning Model
- Each publish creates an immutable snapshot (manifest + expanded tables).
- `current.version` is the single mutable control point.
- Loader validates integrity hash (checksum) before promotion.
- Rollback = rewrite `current.version` pointer to prior manifest ID and reload.
- No in-place mutation; guarantees reproducibility & audit trails.

---
## 5. Config Resolution Logic (Flat Mode)
Resolution precedence (example):
1. Full match (all specified dimensions)
2. Subset matches in predefined priority order
3. Wildcard fallback(s)
4. Global default (hard-coded or explicit config)

“Most-specific-wins” is deterministic; ties handled by stable sort order seeded in expansion stage.

---
## 6. Launch Phases
| Phase | Purpose | Controls | Exit Criteria |
|-------|---------|----------|---------------|
| Shadow | Safety rehearsal; no pricing impact | Compare derived CPC vs legacy baseline | SLOs met (see below) |
| Controlled (x%) | Limited real impact | Traffic sampling + kill switch | Revenue delta within bounds |
| Full Rollout | Production default | Continuous monitoring | Sustained stability window |

---
## 7. Observability & SLOs
Primary Metrics (Phase 1):
- Coverage Rate: % requests resolved without falling back to default
- Fallback Ratio: fallback / total lookups (target < 5% steady-state)
- Redis P99 Latency: < 5 ms
- Version Drift Time (Shadow vs Active): < 15 min
- Revenue Delta (Feature vs Baseline): within ±1% (configurable guardrail)
- Join Success Rate (Reporting Pipeline): > 99.5%

Alerting Examples:
- Pager: Fallback Ratio > 10% for 5m OR Revenue Delta > +2%/-1.5% sustained
- Warning: Coverage Rate drop > 5pp day-over-day
- Informational: New version promoted (include manifest ID + diff summary)

---
## 8. Failure & Rollback Strategy
Failure Classes:
- Semantic Misconfiguration (bad targeting) → Block at validation
- Expansion Explosion (cardinality blow-up) → Hard threshold limit (fail fast)
- Loader Partial Success → Namespace isolation + health probe before pointer flip
- Runtime Drift (high fallback) → Automatic revert to previous version

Rollback Steps (Automated Target):
1. Freeze new promotions
2. Select last healthy manifest (metadata store or S3 list)
3. Repopulate Redis to side namespace
4. Health check (latency, coverage)
5. Atomically switch active namespace alias
6. Emit structured “rollback” audit log

---
## 9. Key Risks (Condensed)
See full details in `risk-register.md`.
| ID | Risk (Short) | Mitigation Snapshot |
|----|--------------|---------------------|
| R01 | Under-estimated fallback handling | Pre-launch synthetic coverage tests |
| R04 | Incorrect precedence logic | Golden test matrix + property tests |
| R08 | Load race causing partial data | Distributed lock + hash validation |
| R11 | Wildcard over-expansion | Cardinality thresholds + cost report |
| R14 | Revenue leakage in Shadow exit | Multi-window delta gating |
| R19 | Silent Redis eviction | Keyspace alerts + TTL policy |
| R21 | Stale version pointer | Drift monitor + promote SLA |

---
## 10. Open Questions
| Area | Question | Decision Needed By |
|------|----------|--------------------|
| Dimension Taxonomy | Freeze initial dimension list or allow dynamic registration? | Before first external authoring |
| Precedence Policy | Hard-coded ladder vs declarative priority matrix? | Prior to B+M prototype |
| Revenue Guardrails | Use absolute or blended baseline for multi-feature interactions? | Before Controlled Phase |
| Promotion Workflow | Manual approval required each publish? | Shadow mid-point |
| Audit Storage | Central metadata DB vs S3-only + Athena | Pre GA |

---
## 11. Immediate Next Steps (Execution Backlog)
1. Define canonical dimension registry + alias tables.
2. Implement validator (schema + semantic + coverage stats).
3. Build expansion module with deterministic ordering & cardinality guard.
4. Implement snapshot manifest format (hashes, counts, lineage pointers).
5. Loader with namespace isolation & health probe.
6. Runtime resolver function + unit + property tests.
7. Shadow instrumentation: dual-resolve & diff logging.
8. Metrics export (Prometheus / StatsD) & alert rules draft.
9. Synthetic coverage test harness (fixtures + golden outputs).
10. Revenue join pipeline instrumentation (baseline vs feature tag).

---
## 12. Future (Base+Multiplier Path – Not Phase 1)
Planned enhancements once Flat Mode stable:
- Base+Multiplier layering (e.g., Region base × Device multiplier)
- Merge conflict detection (override visualization)
- Self-serve UI with preview simulation
- Real-time partial invalidation (dimension-level)
- Policy-based promotion (auto-promote on green pipeline)

---
## 13. Quality & Governance Hooks
- Every manifest: checksum + dimension cardinality footprint
- Pre-Promote Gate: Validator PASS + coverage >= threshold + fallback <= threshold
- Post-Promote Bake: 30m observation; auto-revert if violating revenue guardrails
- Weekly Drift Report: Unused / redundant rules (cleanup targets)

---
## 14. Logging & Audit Strategy
Structured log fields per lookup:
```
version_id, request_id, dim_keys_resolved, rule_id_selected, fallback_used (bool),
latency_ms, coverage_flag, shadow_value, active_value, divergence_flag
```
Retention: 14 days hot (for incident triage), 90 days cold (Athena / object storage).

---
## 15. Testing Strategy
- Unit: Resolver precedence, wildcard resolution, conflict selection
- Property: Idempotent expansion + order stability
- Golden: Fixture inputs → expected CPC outputs across precedence ladder
- Load: Redis QPS + latency under 2× expected peak
- Chaos: Simulated partial load + pointer flip mid-traffic

---
## 16. Shadow Exit Criteria (Proposed)
All of:
- Coverage >= 95%
- Fallback Ratio <= 5%
- Revenue Delta within ±0.5% over rolling 3-day window
- No unresolved high severity incidents for 7 days
- Latency P99 within SLO for 3 consecutive days

---
## 17. Appendix A – Sample Manifest (Illustrative)
```json
{
  "manifest_id": "2025-08-21T12:34:56Z",
  "created_by": "pipeline@system",
  "dimensions": ["partner", "market", "device"],
  "rule_count": 18234,
  "hash": "sha256:...",
  "source_commit": "abc1234",
  "coverage_stats": {"market": 0.98, "device": 0.97},
  "parent": "2025-08-20T10:11:22Z"
}
```

---
## 18. Appendix B – Example Resolver Pseudocode
```python
def resolve(dimensions: dict, version: str) -> CPCResult:
    keys = build_specificity_sequence(dimensions)  # ordered most-specific -> least
    for k in keys:
        val = redis_get(version_namespace(version), k)
        if val is not None:
            return CPCResult(value=val, rule_key=k, fallback=False)
    return CPCResult(value=GLOBAL_DEFAULT, rule_key="__default__", fallback=True)
```

---
## 19. Change Log
| Version | Date | Change |
|---------|------|--------|
| 1.0 | 2025-08-21 | Initial extraction & consolidation from design review |

---
Questions or updates: open an issue or update this document alongside `risk-register.md`.
