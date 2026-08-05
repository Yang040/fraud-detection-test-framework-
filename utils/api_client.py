import requests


class ApiClient:
    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()

    def send_request(self, method, endpoint, **kwargs):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        print(f"发送 {method} 请求: {url}")
        try:
            response = self.session.request(method, url, timeout=10, **kwargs)
            print(f"响应状态码: {response.status_code}")
            if response.status_code >= 400:
                print(f"警告: 状态码 {response.status_code}")
            return response
        except requests.Timeout:
            print(f"错误：请求超时 - {url}")
            raise
        except requests.ConnectionError:
            print(f"错误：连接失败 - {url}")
            raise