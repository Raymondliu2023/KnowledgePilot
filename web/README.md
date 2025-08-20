# KnowledgePilot Web API

## 说明

- `app.py`：Flask 后端，提供 `/api/search` 和 `/api/qa` 接口，直接读取 `knowledge_base/knowledge.json`。
- 启动：`python app.py`
- 前端可通过 HTTP 请求调用接口。

## API
- `/api/search?query=关键词`：返回相关知识条目列表
- `/api/qa?question=问题`：返回最相关条目内容
