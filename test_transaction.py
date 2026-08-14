import pytest
from utils.api_client import ApiClient


@pytest.mark.parametrize(
    "transactionUserId,amount,payMethod,ipAddress,deviceId,expected_code,expected_riskLevel,expected_decision",
    [
        # 正向 - 风控三档
        (20, 100, 'ALIPAY', '192.168.1.1', 'dev-001', 0, 'LOW', 'ALLOW'),
        (21, 20000, 'ALIPAY', '192.168.1.2', 'dev-002', 0, 'MEDIUM', 'REVIEW'),
        # 反向 - 参数校验
        (22, 0, 'ALIPAY', '192.168.1.3', 'dev-003', -1, None, None),
        (23, -100, 'ALIPAY', '192.168.1.4', 'dev-004', -1, None, None),
        # BUG-006：payMethod 缺少枚举校验
        (24, 100, 'CASH', '192.168.1.5', 'dev-005', 0, 'LOW', 'ALLOW'),
    ],
    ids=[
        '低风险-小额交易',
        '中风险-触发复核',
        '金额为0',
        '金额为负数',
        '非法支付方式-BUG006未修复',
    ]
)
def test_transaction(transactionUserId, amount, payMethod, ipAddress, deviceId,
                     expected_code, expected_riskLevel, expected_decision, base_url):
    """交易下单核心测试：风控三档 + 参数校验 + BUG-006"""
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
        if payMethod != 'CASH':
            trans_id = data['transactionId']
            get_resp = client.send_request("GET", "/api/transactions/page?page=1&size=10")
            assert get_resp.status_code == 200
            content = get_resp.json()["data"]["content"]
            assert any(item["id"] == trans_id for item in content), \
                f"未找到 ID 为 {trans_id} 的记录，落库失败"


@pytest.mark.parametrize(
    "body,expected_code,desc",
    [
        # 缺少必填参数
        ({"amount": 100, "payMethod": "ALIPAY", "ipAddress": "10.0.0.1", "deviceId": "dev-x", "location": "Beijing"}, -1, "缺少transactionUserId"),
        ({"transactionUserId": 20, "payMethod": "ALIPAY", "ipAddress": "10.0.0.1", "deviceId": "dev-x", "location": "Beijing"}, -1, "缺少amount"),
        ({"transactionUserId": 20, "amount": 100, "ipAddress": "10.0.0.1", "deviceId": "dev-x", "location": "Beijing"}, -1, "缺少payMethod"),
        # 非法用户ID
        ({"transactionUserId": 99999, "amount": 100, "payMethod": "ALIPAY", "ipAddress": "10.0.0.1", "deviceId": "dev-x", "location": "Beijing"}, -1, "不存在的用户ID"),
        # 其他支付方式
        ({"transactionUserId": 25, "amount": 100, "payMethod": "WECHAT", "ipAddress": "10.0.0.1", "deviceId": "dev-wechat", "location": "Beijing"}, 0, "微信支付-正向"),
        ({"transactionUserId": 26, "amount": 500, "payMethod": "BANK_CARD", "ipAddress": "10.0.0.1", "deviceId": "dev-bank", "location": "Beijing"}, 0, "银行卡-正向"),
        # 边界：超大金额（发现缺陷：交易接口未设置金额上限，99999999 直接放行）
        ({"transactionUserId": 27, "amount": 99999999, "payMethod": "ALIPAY", "ipAddress": "10.0.0.1", "deviceId": "dev-big", "location": "Beijing"}, 0, "超大金额-无金额上限（缺陷）"),
    ],
    ids=[
        '缺少transactionUserId',
        '缺少amount',
        '缺少payMethod',
        '非法用户ID',
        '微信支付-正向',
        '银行卡-正向',
        '超大金额-无上限（缺陷）',
    ]
)
def test_transaction_param_validation(body, expected_code, desc, base_url):
    """交易下单参数校验：必填校验 + 边界值 + 多支付方式"""
    client = ApiClient(base_url=base_url)
    trans_resp = client.send_request("POST", "/api/transactions/place", json=body)
    assert trans_resp.status_code == 200
    payload = trans_resp.json()
    assert payload['code'] == expected_code, \
        f"[FAIL] {desc} 预期 code={expected_code}, 实际 code={payload['code']}, msg={payload.get('message')}"


@pytest.mark.parametrize("page,size,expect_fields", [
    (1, 5, True),
    (1, 10, True),
    (2, 5, True),
    (999, 10, False),  # 空页
])
def test_transaction_pagination(page, size, expect_fields, base_url):
    """交易分页查询：验证分页参数与返回结构"""
    client = ApiClient(base_url=base_url)
    resp = client.send_request("GET", f"/api/transactions/page?page={page}&size={size}")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload['code'] == 0

    data = payload.get("data", {})
    if isinstance(data, dict):
        content = data.get("content", [])
        if expect_fields:
            assert isinstance(content, list)
            for item in content:
                assert "id" in item, "交易记录缺少 id 字段"
                assert "riskLevel" in item, "交易记录缺少 riskLevel 字段"
                assert "transactionStatus" in item, "交易记录缺少 transactionStatus 字段"
        else:
            assert len(content) == 0, f"第 {page} 页应为空，实际返回 {len(content)} 条"