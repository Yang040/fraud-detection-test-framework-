import pytest
from utils.api_client import ApiClient


def _login_admin(base_url):
    """登录获取超管会话"""
    client = ApiClient(base_url=base_url)
    login_resp = client.send_request("POST", "/api/users/login", json={
        "username": "admin", "password": "123456"
    })
    assert login_resp.status_code == 200
    assert login_resp.json()["code"] == 0
    return client


def test_dashboard_structure(base_url):
    """风险看板数据结构校验"""
    client = _login_admin(base_url)
    resp = client.send_request("GET", "/api/transactions/dashboard")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0

    data = payload.get("data", {})
    assert isinstance(data, dict), "看板数据应为对象"

    # 校验关键指标存在
    expected_keys = ["totalTransactions", "highRiskCount", "mediumRiskCount",
                     "lowRiskCount", "totalAmount"]
    for key in expected_keys:
        assert key in data, f"看板数据缺少关键字段: {key}"
        assert isinstance(data[key], (int, float)), f"字段 {key} 应为数值类型"


@pytest.mark.parametrize("user_id,desc", [
    (20, "已存在用户画像查询"),
    (99999, "不存在用户画像查询"),
], ids=[
    '已存在用户画像',
    '不存在用户画像',
])
def test_user_profile(user_id, desc, base_url):
    """用户画像查询"""
    client = _login_admin(base_url)
    resp = client.send_request("GET", f"/api/transactions/user-profile/{user_id}")
    assert resp.status_code == 200
    payload = resp.json()
    assert "code" in payload, "响应缺少 code 字段"
    assert "data" in payload, "响应缺少 data 字段"


def test_transaction_user_list(base_url):
    """交易用户列表查询"""
    client = _login_admin(base_url)
    resp = client.send_request("GET", "/api/transactions/transaction-users")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    data = payload.get("data", [])
    assert isinstance(data, list), "交易用户列表应为数组"


def test_manual_detect(base_url):
    """手动触发欺诈检测"""
    client = _login_admin(base_url)

    # 先下单获取交易ID
    tx_body = {
        "transactionUserId": 20,
        "amount": 100,
        "payMethod": "ALIPAY",
        "ipAddress": "10.0.0.1",
        "deviceId": "dev-detect-test",
        "location": "Beijing"
    }
    tx_resp = client.send_request("POST", "/api/transactions/place", json=tx_body)
    assert tx_resp.status_code == 200
    tx_payload = tx_resp.json()
    if tx_payload["code"] != 0:
        pytest.skip("交易下单失败，跳过手动检测测试")
        return

    tx_id = tx_payload["data"]["transactionId"]

    # 手动触发检测
    detect_resp = client.send_request("POST", f"/api/transactions/{tx_id}/detect")
    assert detect_resp.status_code == 200
    detect_payload = detect_resp.json()
    assert "code" in detect_payload, "响应缺少 code 字段"


@pytest.mark.parametrize("anomaly_type,note,desc", [
    ("MANUAL_REVIEW", "自动化异常标记-人工复核", "手动复核标记"),
    ("SUSPICIOUS", "自动化异常标记-可疑交易", "可疑交易标记"),
], ids=[
    '手动复核标记',
    '可疑交易标记',
])
def test_mark_anomaly(anomaly_type, note, desc, base_url):
    """异常标记测试"""
    client = _login_admin(base_url)

    # 先下单获取交易ID
    tx_body = {
        "transactionUserId": 21,
        "amount": 200,
        "payMethod": "ALIPAY",
        "ipAddress": "10.0.0.2",
        "deviceId": "dev-anomaly-test",
        "location": "Beijing"
    }
    tx_resp = client.send_request("POST", "/api/transactions/place", json=tx_body)
    assert tx_resp.status_code == 200
    tx_payload = tx_resp.json()
    if tx_payload["code"] != 0:
        pytest.skip("交易下单失败，跳过异常标记测试")
        return

    tx_id = tx_payload["data"]["transactionId"]

    mark_body = {"anomalyType": anomaly_type, "note": note}
    mark_resp = client.send_request("POST", f"/api/transactions/{tx_id}/mark-anomaly", json=mark_body)
    assert mark_resp.status_code == 200
    mark_payload = mark_resp.json()
    assert "code" in mark_payload, "响应缺少 code 字段"


def test_user_profile_update(base_url):
    """手动触发用户画像更新"""
    client = _login_admin(base_url)
    resp = client.send_request("POST", "/api/transactions/user-profile/20/update")
    assert resp.status_code == 200
    payload = resp.json()
    assert "code" in payload, "响应缺少 code 字段"


def test_init_test_users(base_url):
    """初始化测试用户"""
    client = _login_admin(base_url)
    resp = client.send_request("POST", "/api/transactions/init-test-users?count=5")
    assert resp.status_code == 200
    payload = resp.json()
    assert "code" in payload, "响应缺少 code 字段"


def test_push_transactions(base_url):
    """推送模拟交易数据"""
    client = _login_admin(base_url)
    resp = client.send_request("POST", "/api/transactions/push-transactions?count=5")
    assert resp.status_code == 200
    payload = resp.json()
    assert "code" in payload, "响应缺少 code 字段"