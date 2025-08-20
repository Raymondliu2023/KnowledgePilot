from flask import Flask, request, jsonify, send_from_directory
import json
import os

app = Flask(__name__, static_folder='static')
KB_PATH = os.path.join(os.path.dirname(__file__), '../knowledge_base/knowledge.json')

def load_kb():
    with open(KB_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def search_kb(query):
    kb = load_kb()
    results = []
    for item in kb:
        if query.lower() in item.get('title', '').lower() or query.lower() in item.get('content', '').lower():
            results.append(item)
    return results

@app.route('/api/search')
def api_search():
    query = request.args.get('query', '')
    results = search_kb(query)
    return jsonify({'results': results})

@app.route('/api/qa')
def api_qa():
    question = request.args.get('question', '')
    # 简单问答：返回最相关条目内容
    kb = load_kb()
    for item in kb:
        if question.lower() in item.get('content', '').lower():
            return jsonify({'answer': item.get('content', '')})
    return jsonify({'answer': '未找到相关答案。'})


@app.route('/')
def serve_index():
    return app.send_static_file('index.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
