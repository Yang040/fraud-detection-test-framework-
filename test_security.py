#!/usr/bin/env python3
"""
未授权访问测试脚本
不登录直接访问需要权限的接口，验证系统是否正确拦截

运行方式：
    python3 test_security.py [base_url]

默认目标：http://localhost:8080
"""
import json
import sys
import urllib.request
import urllib.error


class Response:
    """简单封装 HTTP 响应，模拟 requests.Response 的常用接口"""

    def __init__(self, status_code: int, body: bytes):
        self.status_code = status_code
        self._body = body
        self._json_cache = None

    def json(self):
        if self._json_cache is None:
            try:
                self._json_cache = json.loads(self._body.decode("utf-8"))
            except Exception:
                self._json_cache = {}
        return self._json_cache

    @property
    def text(self):
        try:
            return self._body.decode("utf-8")
        except Exception:
            return ""


class ApiClient:
    """简易 HTTP 客户端，不携带任何凭证（无 token / 无 cookie）"""

    def __init__(self, base_url: str, timeout: int = 10):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def send_request(self, method: str, path: str, json_body=None) -> Response:
        url = self.base_url + path
        data = None
        headers = {"Accept": "application/json"}
        if json_body is not None:
            data = json.dumps(json_body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return Response(resp.status, resp.read())
        except urllib.error.HTTPError as e:
            # 4xx / 5xx 也要返回，方便上层判断
            return Response(e.code, e.read())
        except urllib.error.URLError as e:
            raise RuntimeError(f"无法连接 {url}: {e.reason}")


def banner(title: str):
    print("\n" + "=" * 64)
    print(title)
    print("=" * 64)


def test_unauthorized_access(base_url: str):
    """不登录，直接访问需要权限的接口，验证系统是否正确拦截"""
    client = ApiClient(base_url=base_url)

    banner("未授权访问测试（不携带任何 token / session）")

    # 一组「应当需要登录或特定角色」的接口及最小请求体
    cases = [
        ("POST", "/api/transactions/place",
         {"transactionUserId": 1, "amount": 100, "payMethod": "ALIPAY",
          "ipAddress": "127.0.0.1", "deviceId": "dev-test", "location": "Beijing"},
         "交易下单（应需登录）"),
        ("GET", "/api/transactions/review-tasks", None, "复核任务列表（应需登录）"),
        ("GET", "/api/transactions/dashboard", None, "风险看板（应需登录）"),
        ("GET", "/api/users/pending", None, "待审核用户列表（应需超级管理员）"),
        ("POST", "/api/users/1/review",
         {"accountStatus": 1, "reviewer": "hacker", "reviewNote": "越权审核"},
         "审核用户（应需超级管理员）"),
        ("POST", "/api/users/1/ban",
         {"reason": "越权封禁", "blockedBy": "hacker"},
         "封禁账号（应需超级管理员）"),
        ("POST", "/api/users/block-device",
         {"deviceId": "dev-evil", "reason": "越权封禁", "blockedBy": "hacker"},
         "封禁设备（应需管理员）"),
    ]

    leaked = 0  # 被成功越权访问的接口数
    for method, path, body, desc in cases:
        try:
            resp = client.send_request(method, path, json_body=body)
            payload = resp.json()
            code = payload.get("code")
            data_present = payload.get("data") is not None
            # 安全的判定：HTTP 401/403，或业务 code != 0（被业务层拒绝）
            safe = resp.status_code in (401, 403) or code != 0
            flag = "[PASS] 已拦截" if safe else "[FAIL] 越权通过"
            if not safe:
                leaked += 1
            print(f"\n{flag} {desc}")
            print(f"  {method} {path}")
            print(f"  HTTP {resp.status_code} | code={code} | data非空={data_present}")
        except Exception as e:
            print(f"\n[ERR ] {desc} 请求失败: {e}")
            print(f"  {method} {path}")

    banner("测试总结")
    total = len(cases)
    print(f"共测试 {total} 个接口，越权通过 {leaked} 个，拦截 {total - leaked} 个")
    if leaked == 0:
        print("结论：所有接口均做了权限校验，系统安全。")
    elif leaked == total:
        print("结论：所有接口均无权限校验，系统处于「裸奔」状态。")
    else:
        print(f"结论：{leaked}/{total} 接口缺少权限校验，存在越权风险。")


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
    print(f"目标地址：{base}")
    try:
        test_unauthorized_access(base)
    except RuntimeError as e:
        print(f"\n[错误] {e}")
        print("请确认后端已启动：cd backend && mvn spring-boot:run")
        sys.exit(1)
