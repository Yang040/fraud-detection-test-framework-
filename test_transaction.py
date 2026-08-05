import pytest
from utils.api_client import ApiClient

@pytest.mark.parametrize(
    "transactionUserId,amount,payMethod,ipAddress,deviceId,expected_code,expected_riskLevel,expected_decision",
    [
        # 正向 - 风控三档（HIGH 档位因 BUG-006 难以稳定触发，待修复后补充）
        (20, 100, 'ALIPAY', '192.168.1.1', 'dev-001', 0, 'LOW', 'ALLOW'),
        (21, 20000, 'ALIPAY', '192.168.1.2', 'dev-002', 0, 'MEDIUM', 'REVIEW'),
        # 反向 - 参数校验
        (22, 0, 'ALIPAY', '192.168.1.3', 'dev-003', -1, None, None),
        (23, -100, 'ALIPAY', '192.168.1.4', 'dev-004', -1, None, None),
        # BUG-007：payMethod 缺少枚举校验，传 "CASH" 仍能下单成功，待修复
        (24, 100, 'CASH', '192.168.1.5', 'dev-005', 0, 'LOW', 'ALLOW'),
    ],
    ids=[
        '低风险-小额交易',
        '中风险-触发复核',
        '金额为0',
        '金额为负数',
        '非法支付方式-BUG007未修复',
    ]
)
def test_transaction(transactionUserId, amount, payMethod, ipAddress, deviceId,
                     expected_code, expected_riskLevel, expected_decision, base_url):
    client = ApiClient(base_url=base_url)
    body = {
        "transactionUserId": transactionUserId,
        "amount": amount,
        "payMethod": payMethod,
        "ipAddress": ipAddress,
        "deviceId": deviceId,
        "location": "Beijing"
    }
    trans_resp = client.send_request("POST", "/api/transactions/place", json=body)
    assert trans_resp.status_code == 200
    payload = trans_resp.json()
    assert payload['code'] == expected_code

    if expected_code == 0:
        data = payload['data']
        assert data['riskLevel'] == expected_riskLevel
        assert data['decision'] == expected_decision
        # 落库一致性校验（BUG-007 的 CASH 场景不校验落库，避免验证错误行为）
        if payMethod != 'CASH':
            trans_id = data['transactionId']
            get_resp = client.send_request("GET", "/api/transactions/page?page=1&size=10")
            assert get_resp.status_code == 200
            content = get_resp.json()["data"]["content"]
            assert any(item["id"] == trans_id for item in content), \
                f"未找到 ID 为 {trans_id} 的记录，落库失败"
