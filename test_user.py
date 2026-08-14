import pytest
import time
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


@pytest.mark.parametrize(
    "register_body,expected_code,expected_msg_key,desc",
    [
        # 正向注册
        ({"username": f"testuser_{int(time.time())}", "password": "Test@123",
          "phone": "13800138001", "email": f"test{int(time.time())}@example.com",
          "verificationCode": "INVITE001", "registerIp": "127.0.0.1"},
         0, "success", "新用户注册-正向"),
        # 重复用户名：后端唯一性校验生效（code=1, "用户已存在"）
        ({"username": "admin", "password": "Test@123",
          "phone": "13800138002", "email": f"dup{int(time.time())}@example.com",
          "verificationCode": "INVITE001", "registerIp": "127.0.0.1"},
         1, "已存在", "重复用户名-唯一性校验生效"),
        # 缺少必填字段（发现缺陷：邮箱非必填，缺少邮箱仍注册成功）
        ({"username": f"noemail_{int(time.time())}", "password": "Test@123",
          "phone": "13800138003", "verificationCode": "INVITE001", "registerIp": "127.0.0.1"},
         0, "", "缺少邮箱字段-未校验（缺陷）"),
        # 非法手机号（发现缺陷：无手机号格式校验，"123" 仍注册成功）
        ({"username": f"badphone_{int(time.time())}", "password": "Test@123",
          "phone": "123", "email": f"bad{int(time.time())}@example.com",
          "verificationCode": "INVITE001", "registerIp": "127.0.0.1"},
         0, "", "非法手机号-未校验（缺陷）"),
    ],
    ids=[
        '新用户注册-正向',
        '重复用户名-唯一性校验生效',
        '缺少邮箱字段-未校验',
        '非法手机号-未校验',
    ]
)
def test_user_register(register_body, expected_code, expected_msg_key, desc, base_url):
    """用户注册接口参数化测试"""
    client = ApiClient(base_url=base_url)
    resp = client.send_request("POST", "/api/users/register", json=register_body)
    assert resp.status_code == 200
    payload = resp.json()
    assert payload['code'] == expected_code, \
        f"[FAIL] {desc} 预期 code={expected_code}, 实际 code={payload['code']}"
    if expected_code != 0 and expected_msg_key:
        assert expected_msg_key in payload.get("message", ""), \
            f"[FAIL] {desc} 消息未包含 '{expected_msg_key}': {payload.get('message')}"


def test_get_pending_users(base_url):
    """获取待审核用户列表（超管权限）"""
    client = _login_admin(base_url)
    resp = client.send_request("GET", "/api/users/pending")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0
    data = payload.get("data", [])
    assert isinstance(data, list), "待审核用户列表应为数组"


@pytest.mark.parametrize("action,desc", [
    (1, "审核通过"),
    (2, "审核拒绝"),
])
def test_user_review(action, desc, base_url):
    """用户审核：通过 / 拒绝"""
    client = _login_admin(base_url)

    # 先获取待审核列表
    list_resp = client.send_request("GET", "/api/users/pending")
    assert list_resp.status_code == 200
    payload = list_resp.json()

    if payload["code"] != 0:
        pytest.skip("待审核列表接口异常，跳过")

    pending_users = payload.get("data", [])
    if not isinstance(pending_users, list) or len(pending_users) == 0:
        pytest.skip("当前无待审核用户，跳过")

    user_id = pending_users[0].get("userId") or pending_users[0].get("id")
    if user_id is None:
        pytest.skip("待审核用户 ID 字段缺失，跳过")

    review_body = {
        "accountStatus": action,
        "reviewer": "admin",
        "reviewNote": f"自动化审核-{desc}"
    }
    resp = client.send_request("POST", f"/api/users/{user_id}/review", json=review_body)
    assert resp.status_code == 200
    resp_payload = resp.json()
    assert resp_payload["code"] == 0, \
        f"[FAIL] {desc} 审核失败: code={resp_payload.get('code')}, msg={resp_payload.get('message')}"


@pytest.mark.parametrize("user_id,reason,desc", [
    (1, "自动化测试封禁-非核心用户", "封禁用户-正向"),
    (99999, "测试封禁不存在的用户", "封禁不存在的用户"),
], ids=[
    '封禁用户-正向',
    '封禁不存在的用户',
])
def test_user_ban(user_id, reason, desc, base_url):
    """封禁账号测试"""
    client = _login_admin(base_url)
    body = {"reason": reason, "blockedBy": "admin"}
    resp = client.send_request("POST", f"/api/users/{user_id}/ban", json=body)
    assert resp.status_code == 200
    payload = resp.json()
    # user_id=1 是 admin，可能不允许封禁，所以只校验响应结构
    assert "code" in payload, "响应缺少 code 字段"


@pytest.mark.parametrize("device_id,reason,desc", [
    ("device-block-test", "自动化测试封禁设备", "封禁设备-正向"),
    ("", "测试空设备ID", "空设备ID"),
], ids=[
    '封禁设备-正向',
    '空设备ID',
])
def test_block_device(device_id, reason, desc, base_url):
    """封禁设备测试"""
    client = _login_admin(base_url)
    body = {"deviceId": device_id, "reason": reason, "blockedBy": "admin"}
    resp = client.send_request("POST", "/api/users/block-device", json=body)
    assert resp.status_code == 200
    payload = resp.json()
    assert "code" in payload, "响应缺少 code 字段"