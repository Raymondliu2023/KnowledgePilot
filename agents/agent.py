import os
import json
import threading
import time
from typing import List, Dict, Any
from agents.collector import Collector
import openai
from dotenv import load_dotenv
load_dotenv()

class KnowledgeAgent:
    def __init__(self, kb_path: str = "./knowledge_base"):
        self.last_search_results = []
        self.last_search_index = 0
    def __init__(self, kb_path: str = "./knowledge_base"):
        self.kb_path = kb_path
        os.makedirs(self.kb_path, exist_ok=True)
        self.kb_file = os.path.join(self.kb_path, "knowledge.json")
        if not os.path.exists(self.kb_file):
            with open(self.kb_file, "w", encoding="utf-8") as f:
                json.dump([], f)
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        if self.openai_api_key:
            openai.api_key = self.openai_api_key

    def add_entry(self, entry: Dict[str, Any]):
        kb = self._load_kb()
        # 避免重复导入（按标题和内容简单去重）
        for item in kb:
            if item['title'] == entry['title'] and item['content'] == entry['content']:
                print("该条目已存在，未重复添加。")
                return
        kb.append(entry)
        self._save_kb(kb)
        print(f"已保存新知识条目: {entry.get('title', '')}")

    def _show_search_results(self, batch_size=3):
        results = self.last_search_results
        idx = self.last_search_index
        total = len(results)
        if idx >= total:
            print("没有更多条目可展示。")
            return
        end = min(idx + batch_size, total)
        for i, item in enumerate(results[idx:end], idx + 1):
            content = item.get('content', '')
            summary = content[:200].replace('\n', ' ')
            if len(content) > 200:
                summary += '...'
            print(f"[{i}] 标题: {item.get('title', '无标题')}")
            print(f"    分类: {item.get('category', '未分类')}")
            print(f"    摘要: {summary}")
        self.last_search_index = end
        if end < total:
            print(f"... 输入'more'可查看更多，共{total}条，已展示{end}条。")
        if end < total:
            print(f"... 输入'more'可查看更多，共{total}条，已展示{end}条。")

    def manual_entry(self, title: str, content: str, tags: list):
        entry = Collector.manual_entry(title, content, tags)
        entry["category"] = self.classify(entry)
        self.add_entry(entry)

    def search(self, query: str) -> List[Dict[str, Any]]:
        kb = self._load_kb()
        # 支持关键词检索
        results = [item for item in kb if query.lower() in json.dumps(item, ensure_ascii=False).lower()]
        # 支持对话式自然语言检索（如有API KEY则用OpenAI辅助）
        if not results and self.openai_api_key:
            context = "\n".join([f"标题: {item['title']} 内容: {item['content']}" for item in kb])
            prompt = f"知识库内容如下：\n{context}\n请根据上述内容回答：{query}"
            try:
                response = openai.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "system", "content": "你是知识库检索助手。"},
                              {"role": "user", "content": prompt}]
                )
                answer = response.choices[0].message.content.strip()
                # 返回包含AI检索结果的条目
                return [{"title": "AI对话检索结果", "content": answer, "tags": ["AI对话"], "path": ""}]
            except Exception as e:
                return [{"title": "AI检索出错", "content": str(e), "tags": ["AI对话"], "path": ""}]
        return results

    def classify(self, entry: Dict[str, Any]) -> str:
        if "技术" in entry.get("tags", []):
            return "技术类"
        elif "生活" in entry.get("tags", []):
            return "生活类"
        return "其他"

    def qa(self, question: str) -> str:
        if not self.openai_api_key:
            return "[请设置OPENAI_API_KEY环境变量以启用AI问答]"
        kb = self._load_kb()
        context = "\n".join([f"标题: {item['title']} 内容: {item['content']}" for item in kb])
        prompt = f"知识库内容如下：\n{context}\n请根据上述内容回答：{question}"
        try:
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "system", "content": "你是知识库问答助手。"},
                          {"role": "user", "content": prompt}]
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            return f"[AI问答出错: {e}]"

    def run(self):
        print("欢迎使用个人知识库Agent！")
        while True:
            cmd = input("请输入命令(add/search/qa/web/api/import_local/exit): ").strip()
            if cmd == "add":
                title = input("标题: ")
                content = input("内容: ")
                tags = input("标签(逗号分隔): ").split(",")
                self.manual_entry(title, content, tags)
            elif cmd == "search":
                query = input("请输入检索关键词: ")
                results = self.search(query)
                if not results:
                    print("未找到相关知识条目。")
                else:
                    print(f"共找到 {len(results)} 条相关知识条目：")
                    for i, item in enumerate(results, 1):
                        content = item.get('content', '')
                        summary = content[:200].replace('\n', ' ')
                        if len(content) > 200:
                            summary += '...'
                        print(f"[{i}] 标题: {item.get('title', '无标题')}")
                        print(f"    分类: {item.get('category', '未分类')}")
                        print(f"    全路径: {item.get('path', '未知')}")
                        print(f"    摘要: {summary}")
            elif cmd == "web":
                url = input("请输入要采集的网页URL: ").strip()
                try:
                    entry = Collector.collect_from_web(url)
                    entry["category"] = "网页采集"
                    entry["path"] = url
                    self.add_entry(entry)
                    print(f"已采集网页: {entry['title']}")
                    # 打印采集内容摘要
                    content = entry.get('content', '')
                    summary = content[:500].replace('\n', ' ')
                    if len(content) > 500:
                        summary += '...'
                    print(f"采集内容摘要: {summary}")
                except Exception as e:
                    print(f"网页采集失败: {e}")
            elif cmd == "exit":
                print("已退出知识库Agent。")
                break
            else:
                print("未知命令，请重试。")

    def _load_kb(self) -> List[Dict[str, Any]]:
        with open(self.kb_file, "r", encoding="utf-8") as f:
            return json.load(f)

    def _save_kb(self, kb: List[Dict[str, Any]]):
        with open(self.kb_file, "w", encoding="utf-8") as f:
            json.dump(kb, f, ensure_ascii=False, indent=2)
