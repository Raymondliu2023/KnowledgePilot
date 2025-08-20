import requests
import webbrowser
import json
from urllib.parse import urlencode

class OneNoteAPI:
    def __init__(self, client_id, client_secret, redirect_uri):
        self.client_id = client_id
        self.client_secret = client_secret
        self.redirect_uri = redirect_uri
        self.token_url = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
        self.auth_url = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
        self.scope = "Notes.Read"
        self.access_token = None

    def get_auth_url(self):
        params = {
            "client_id": self.client_id,
            "response_type": "code",
            "redirect_uri": self.redirect_uri,
            "response_mode": "query",
            "scope": self.scope,
        }
        return f"{self.auth_url}?{urlencode(params)}"

    def fetch_token(self, code):
        data = {
            "client_id": self.client_id,
            "scope": self.scope,
            "code": code,
            "redirect_uri": self.redirect_uri,
            "grant_type": "authorization_code",
            "client_secret": self.client_secret,
        }
        resp = requests.post(self.token_url, data=data)
        resp.raise_for_status()
        self.access_token = resp.json()["access_token"]
        return self.access_token

    def get_diary_pages(self):
        if not self.access_token:
            raise Exception("Access token required. Run fetch_token() first.")
        url = "https://graph.microsoft.com/v1.0/me/onenote/pages"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        resp = requests.get(url, headers=headers)
        resp.raise_for_status()
        return resp.json()

    def get_page_content(self, page_id):
        url = f"https://graph.microsoft.com/v1.0/me/onenote/pages/{page_id}/content"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        resp = requests.get(url, headers=headers)
        resp.raise_for_status()
        return resp.text

# 使用方法（需先在Azure注册应用，获取client_id、client_secret、redirect_uri）：
# api = OneNoteAPI(client_id, client_secret, redirect_uri)
# print("请在浏览器打开以下链接并授权:", api.get_auth_url())
# code = input("输入授权后获得的code:")
# api.fetch_token(code)
# pages = api.get_diary_pages()
# for page in pages['value']:
#     print(page['title'], page['id'])
#     content = api.get_page_content(page['id'])
#     print(content)
