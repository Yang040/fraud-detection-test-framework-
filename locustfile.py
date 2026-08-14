"""
慧眼鉴诈风控系统 - Locust 压测脚本
压测两个核心接口：
  1. POST /api/users/login  - 登录接口（验证 BUG-004 全表加载性能隐患）
  2. POST /api/transactions/place - 交易下单接口（验证风控引擎吞吐）

运行方式（headless 模式，输出 CSV 报告）：
  G:\anaconda\envs\locust-test\python.exe -m locust ^
    --headless --users 50 --spawn-rate 10 --run-time 2m ^
    --host http://localhost:8080 ^
    --csv=reports/locust_result

Web UI 模式：
  G:\anaconda\envs\locust-test\Scripts\locust.exe ^
    -f locustfile.py --host http://localhost:8080
  浏览器打开 http://localhost:8089
"""
import random
import string
from locust import HttpUser, task, between, tag


def gen_random_id(prefix: str, length: int = 8) -> str:
    """生成随机字符串，避免触发高频/关联规则"""
    chars = string.ascii_lowercase + string.digits
    return f"{prefix}-{''.join(random.choices(chars, k=length))}"


def gen_random_ip() -> str:
    """生成随机内网 IP，避免触发同 IP 关联规则"""
    return f"192.168.{random.randint(2, 254)}.{random.randint(2, 254)}"


# 登录账号池：admin 是系统中存在的用户（userRole=2 超管）
# 注意：登录接口使用 findAll() 全表加载（BUG-004），并发下会放大性能问题
LOGIN_USERNAMES = ["admin"]


class RiskControlUser(HttpUser):
    """风控系统压测用户：混合登录 + 交易下单场景"""

    wait_time = between(0.5, 2)  # 每次请求间隔 0.5~2 秒

    def on_start(self):
        """每个虚拟用户启动时执行一次：登录获取会话"""
        # 登录接口不做会话缓存，让每个请求都触发登录
        # 因为 BUG-004 要测的就是"每次登录全表加载"的性能影响

    @tag("login")
    @task(2)  # 权重 2：压测登录（BUG-004 全表加载）
    def test_login(self):
        username = random.choice(LOGIN_USERNAMES)
        payload = {"username": username, "password": "123456"}
        with self.client.post(
            "/api/users/login",
            json=payload,
            catch_response=True,
            name="POST /api/users/login",
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}")
                return
            code = resp.json().get("code")
            if code != 0:
                # 登录失败也算响应成功但记录原因
                msg = resp.json().get("message", "")
                resp.success()  # 不标记失败，只是登录逻辑错了，HTTP 还是通的

    @tag("transaction")
    @task(5)  # 权重 5：主要压测交易下单（风控引擎吞吐）
    def test_transaction_place(self):
        # 动态生成用户身份标识，避免触发高频/关联规则
        transaction_user_id = random.randint(20, 30)  # 使用 init-test-users 创建的账号
        amount = random.choice([100, 1000, 5000, 10000, 20000])
        pay_method = random.choice(["ALIPAY", "WECHAT"])
        payload = {
            "transactionUserId": transaction_user_id,
            "amount": amount,
            "payMethod": pay_method,
            "ipAddress": gen_random_ip(),
            "deviceId": gen_random_id("dev"),
            "location": "Beijing",
        }
        with self.client.post(
            "/api/transactions/place",
            json=payload,
            catch_response=True,
            name=f"POST /api/transactions/place (amount={amount})",
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}")
                return
            code = resp.json().get("code")
            if code not in (0, -1):
                # code=-1 是参数校验失败（如 amount=0），也正常响应
                resp.failure(f"业务code={code}")
