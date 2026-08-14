import pytest
import json
import urllib.request
import urllib.error

class NoAuthApiClient:
    """不带任何认证凭证的 HTTP 客户端，用于安全测试"""

    def __init__(self, base_url):
        self.base_url = base_url.rstrip('/')

    def send_request(self, method, path, json_body=None):
        url = self.base_url + path
        data = None
        headers = {"Accept": "application/json"}
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                body = resp.read()
                status = resp.status
        except urllib.error.HTTPError as e:
            body = e.read()
            status = e.code
        except urllib.error.URLError as e:
            raise RuntimeError(f"无法连接 {url}: {e.reason}")

        try:
            payload = json.loads(body.decode("utf-8"))
        except Exception:
            payload = {}

        return status, payload

@pytest.mark.parametrize("method,path,body,expect_blocked,desc", [
    ("POST", "/api/transactions/place",
     {"transactionUserId": 1, "amount": 100, "payMethod": "ALIPAY",
      "ipAddress": "127.0.0.1", "deviceId": "dev-test", "location": "Beijing"},
     True, "交易下单-未登录应被拦截"),
    ("GET", "/api/transactions/review-tasks", None,
     True, "复核任务列表-未登录应被拦截"),
    ("GET", "/api/transactions/dashboard", None,
     True, "风险看板-未登录应被拦截"),
    ("GET", "/api/users/pending", None,
     True, "待审核用户-越权访问应被拦截"),
    ("POST", "/api/users/1/review",
     {"accountStatus": 1, "reviewer": "hacker", "reviewNote": "越权审核"},
     True, "审核用户-越权操作应被拦截"),
    ("POST", "/api/users/1/ban",
     {"reason": "越权封禁", "blockedBy": "hacker"},
     True, "封禁账号-越权操作应被拦截"),
    ("POST", "/api/users/block-device",
     {"deviceId": "dev-evil", "reason": "越权封禁", "blockedBy": "hacker"},
     True, "封禁设备-越权操作应被拦截"),
], ids=[
    "交易下单-未登录",
    "复核任务-未登录",
    "风险看板-未登录",
    "待审核用户-越权",
    "审核用户-越权",
    "封禁账号-越权",
    "封禁设备-越权",
])

def test_unauthorized_access(method, path, body, expect_blocked, desc, base_url):
    """未授权访问测试：不携带任何 token/session 访问受保护接口"""
    client = NoAuthApiClient(base_url=base_url)
    status, payload = client.send_request(method, path, json_body=body)
    code = payload.get("code")

    if expect_blocked:
        assert status in (401, 403) or code != 0, \
            f"[FAIL] {desc} 越权通过！HTTP {status}, code={code}, data={payload.get('data')}"
