"""CI 框架验证脚本 - 在无后端服务时验证测试框架结构完整性"""
import sys
import inspect


def main():
    sys.path.insert(0, '.')

    from utils.api_client import ApiClient
    from test_login import test_login
    from test_transaction import test_transaction

    sig = inspect.signature(test_login)
    params = list(sig.parameters.keys())
    assert 'username' in params and 'expected_code' in params, \
        'test_login 参数不完整'

    sig2 = inspect.signature(test_transaction)
    params2 = list(sig2.parameters.keys())
    assert 'amount' in params2 and 'expected_riskLevel' in params2, \
        'test_transaction 参数不完整'

    print('[PASS] 测试框架结构验证通过')
    print('[PASS] ApiClient 可正常导入')
    print('[INFO] 注意：真实接口测试需要后端服务，CI默认只做框架级验证')


if __name__ == '__main__':
    main()