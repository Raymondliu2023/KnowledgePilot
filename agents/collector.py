
import os
import requests
from bs4 import BeautifulSoup
from pptx import Presentation
import docx2txt
from PyPDF2 import PdfReader

class Collector:
    @staticmethod
    def collect_from_web(url: str) -> dict:
        resp = requests.get(url)
        soup = BeautifulSoup(resp.text, 'html.parser')
        title = soup.title.string if soup.title else url
        content = soup.get_text()
        return {"title": title, "content": content, "tags": ["网页采集"]}

    @staticmethod
    def collect_from_api(api_url: str, params=None) -> dict:
        resp = requests.get(api_url, params=params)
        data = resp.json()
        return {"title": str(data.get('title', api_url)), "content": str(data), "tags": ["API采集"]}

    @staticmethod
    def manual_entry(title: str, content: str, tags: list) -> dict:
        return {"title": title, "content": content, "tags": tags}

    @staticmethod
    def collect_from_local(directory: str) -> list:
        entries = []
        file_list = []
        uncollected_files = []
        uncollected_exts = {}
        for root, _, files in os.walk(directory):
            for fname in files:
                fpath = os.path.join(root, fname)
                file_list.append(fpath)
        total = len(file_list)
        print(f"开始采集目录 {directory}，共 {total} 个文件。")
        for idx, fpath in enumerate(file_list, 1):
            fname = os.path.basename(fpath)
            entry = None
            ext = fname.lower()
            if ext.endswith('.html'):
                with open(fpath, 'r', encoding='utf-8') as f:
                    soup = BeautifulSoup(f.read(), 'html.parser')
                    title = soup.title.string if soup.title else fname
                    content = soup.get_text()
                    entry = {"title": title, "content": content, "tags": ["本地HTML"], "path": fpath}
            elif ext.endswith('.md'):
                with open(fpath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    entry = {"title": fname, "content": content, "tags": ["本地Markdown"], "path": fpath}
            elif ext.endswith('.txt'):
                with open(fpath, 'r', encoding='utf-8') as f:
                    content = f.read()
                    entry = {"title": fname, "content": content, "tags": ["本地TXT"], "path": fpath}
            elif ext.endswith('.ppt') or ext.endswith('.pptx'):
                try:
                    prs = Presentation(fpath)
                    text = []
                    for slide in prs.slides:
                        for shape in slide.shapes:
                            if hasattr(shape, "text"):
                                text.append(shape.text)
                    content = "\n".join(text)
                    entry = {"title": fname, "content": content, "tags": ["本地PPT"], "path": fpath}
                except Exception as e:
                    entry = {"title": fname, "content": f"[PPT解析失败: {e}]", "tags": ["本地PPT"], "path": fpath}
            elif ext.endswith('.docx') or ext.endswith('.doc'):
                try:
                    content = docx2txt.process(fpath)
                    entry = {"title": fname, "content": content, "tags": ["本地DOC"], "path": fpath}
                except Exception as e:
                    entry = {"title": fname, "content": f"[DOC解析失败: {e}]", "tags": ["本地DOC"], "path": fpath}
            elif ext.endswith('.pdf'):
                try:
                    reader = PdfReader(fpath)
                    text = []
                    for page in reader.pages:
                        text.append(page.extract_text() or "")
                    content = "\n".join(text)
                    entry = {"title": fname, "content": content, "tags": ["本地PDF"], "path": fpath}
                except Exception as e:
                    entry = {"title": fname, "content": f"[PDF解析失败: {e}]", "tags": ["本地PDF"], "path": fpath}
            elif ext.endswith('.xlsx'):
                try:
                    import openpyxl
                    wb = openpyxl.load_workbook(fpath, data_only=True)
                    text = []
                    for sheet in wb.worksheets:
                        for row in sheet.iter_rows(values_only=True):
                            row_str = '\t'.join([str(cell) if cell is not None else '' for cell in row])
                            text.append(row_str)
                    content = '\n'.join(text)
                    entry = {"title": fname, "content": content, "tags": ["本地XLSX"], "path": fpath}
                except Exception as e:
                    entry = {"title": fname, "content": f"[XLSX解析失败: {e}]", "tags": ["本地XLSX"], "path": fpath}
            elif ext.endswith('.csv'):
                try:
                    with open(fpath, 'r', encoding='utf-8') as f:
                        content = f.read()
                    entry = {"title": fname, "content": content, "tags": ["本地CSV"], "path": fpath}
                except Exception as e:
                    entry = {"title": fname, "content": f"[CSV采集失败: {e}]", "tags": ["本地CSV"], "path": fpath}
            elif ext.endswith('.eml'):
                try:
                    with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    entry = {"title": fname, "content": content, "tags": ["本地EML"], "path": fpath}
                except Exception as e:
                    entry = {"title": fname, "content": f"[EML采集失败: {e}]", "tags": ["本地EML"], "path": fpath}
            elif ext.endswith('.jpg') or ext.endswith('.jpeg'):
                try:
                    import base64
                    with open(fpath, 'rb') as img_file:
                        img_bytes = img_file.read()
                        img_b64 = base64.b64encode(img_bytes).decode('utf-8')
                    entry = {"title": fname, "content": img_b64, "tags": ["本地图片"], "path": fpath}
                except Exception as e:
                    entry = {"title": fname, "content": f"[图片采集失败: {e}]", "tags": ["本地图片"], "path": fpath}
            if entry:
                print(f"[{idx}/{total}] 已采集: {fpath}")
                entries.append(entry)
            else:
                print(f"[{idx}/{total}] 未采集: {fpath}")
                uncollected_files.append(fpath)
                extname = os.path.splitext(fname)[1].lower()
                if extname:
                    uncollected_exts[extname] = uncollected_exts.get(extname, 0) + 1
                else:
                    uncollected_exts['(no extension)'] = uncollected_exts.get('(no extension)', 0) + 1
        print(f"采集完成：共采集 {len(entries)} 个文件。")
        if uncollected_files:
            print(f"未采集文件数：{len(uncollected_files)}")
            print("未采集文件扩展名统计：")
            for ext, count in sorted(uncollected_exts.items(), key=lambda x: -x[1]):
                print(f"  {ext}: {count}")
        else:
            print("所有文件均已采集，无未采集文件。")
        return entries
