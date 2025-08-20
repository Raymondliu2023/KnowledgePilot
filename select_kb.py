import json
import os

def get_knowledge_roots(config_path="./config.json"):
    if not os.path.exists(config_path):
        return []
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
    return config.get("knowledge_roots", [])

if __name__ == "__main__":
    roots = get_knowledge_roots()
    print("可用知识库根路径：")
    for idx, path in enumerate(roots, 1):
        print(f"[{idx}] {path}")
    selected = input("请输入要导入的知识库编号（可用逗号分隔多个）：").strip()
    indices = [int(i) for i in selected.split(",") if i.isdigit() and 1 <= int(i) <= len(roots)]
    selected_paths = [roots[i-1] for i in indices]
    print(f"已选择导入路径: {selected_paths}")
    # 自动采集并写入知识库
    from agents.collector import Collector
    import os
    import json
    kb_file = os.path.join("knowledge_base", "knowledge.json")
    all_entries = []
    for path in selected_paths:
        all_entries.extend(Collector.collect_from_local(path))
    print(f"采集到 {len(all_entries)} 条知识条目。正在写入知识库……")
    with open(kb_file, "w", encoding="utf-8") as f:
        json.dump(all_entries, f, ensure_ascii=False, indent=2)
    print("知识库写入完成！")
