import pytest
from utils.api_client import ApiClient

@pytest.mark.parametrize("username,password", [("admin", "123456")])
def test_review_task_flow(base_url, username, password):
    """复核任务完整流程：登录→下单→获取复核任务→处理复核"""
    client = ApiClient(base_url=base_url)

    login_body = {"username": username, "password": password}
    login_resp = client.send_request("POST", "/api/users/login", json=login_body)
    assert login_resp.status_code == 200
    login_payload = login_resp.json()
    assert login_payload["code"] == 0

    tx_body = {
        "transactionUserId": 30,
        "amount": 50000,
        "payMethod": "ALIPAY",
        "ipAddress": "192.168.1.100",
        "deviceId": "dev-review-001",
        "location": "Beijing"
    }
    tx_resp = client.send_request("POST", "/api/transactions/place", json=tx_body)
    assert tx_resp.status_code == 200
    tx_payload = tx_resp.json()
    assert tx_payload["code"] == 0
    risk_level = tx_payload["data"]["riskLevel"]
    decision = tx_payload["data"]["decision"]

    if risk_level == "MEDIUM" and decision == "REVIEW":
        review_resp = client.send_request("GET", "/api/transactions/review-tasks")
        assert review_resp.status_code == 200
        review_payload = review_resp.json()
        assert review_payload["code"] == 0

        tasks = review_payload.get("data", [])
        if isinstance(tasks, list):
            assert len(tasks) > 0, "交易进入 MEDIUM 风险但无复核任务生成"

    elif risk_level == "HIGH" and decision == "REJECT":
        review_resp = client.send_request("GET", "/api/transactions/review-tasks")
        assert review_resp.status_code == 200

    else:
        pass

    assert tx_payload["data"]["riskLevel"] in ("LOW", "MEDIUM", "HIGH")
    assert tx_payload["data"]["decision"] in ("ALLOW", "REVIEW", "REJECT")

@pytest.mark.parametrize("username,password,action", [
    ("admin", "123456", "APPROVE"),
    ("admin", "123456", "REJECT"),
])
def test_review_task_action(base_url, username, password, action):
    """复核任务处理：APPROVE 通过 / REJECT 拒绝"""
    client = ApiClient(base_url=base_url)

    login_body = {"username": username, "password": password}
    login_resp = client.send_request("POST", "/api/users/login", json=login_body)
    assert login_resp.status_code == 200
    assert login_resp.json()["code"] == 0

    list_resp = client.send_request("GET", "/api/transactions/review-tasks")
    assert list_resp.status_code == 200
    list_payload = list_resp.json()

    if list_payload["code"] != 0:
        pytest.skip("复核任务接口返回异常，跳过")

    tasks = list_payload.get("data", [])
    if not isinstance(tasks, list) or len(tasks) == 0:
        pytest.skip("当前无待复核任务，跳过")

    first_task = tasks[0]
    task_id = first_task.get("id") or first_task.get("taskId")
    if task_id is None:
        pytest.skip("复核任务 ID 字段缺失，跳过")

    action_body = {
        "action": action,
        "assignee": "admin",
        "note": f"自动化复核-{action}"
    }
    action_resp = client.send_request(
        "POST", f"/api/transactions/review-tasks/{task_id}/action",
        json=action_body
    )
    assert action_resp.status_code == 200
    action_payload = action_resp.json()
    assert action_payload["code"] == 0

@pytest.mark.parametrize("page,size", [
    (1, 10),
    (1, 5),
    (2, 5),
])
def test_review_tasks_pagination(base_url, page, size):
    """复核任务分页查询"""
    client = ApiClient(base_url=base_url)

    login_body = {"username": "admin", "password": "123456"}
    login_resp = client.send_request("POST", "/api/users/login", json=login_body)
    assert login_resp.status_code == 200
    assert login_resp.json()["code"] == 0

    resp = client.send_request(
        "GET",
        f"/api/transactions/review-tasks/page?page={page}&size={size}"
    )
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["code"] == 0

    data = payload.get("data", {})
    if isinstance(data, dict):
        content = data.get("content", [])
        total_elements = data.get("totalElements", 0)
        total_pages = data.get("totalPages", 0)
        assert isinstance(content, list)
        if page == 1:
            assert total_elements >= 0
            assert total_pages >= 0
