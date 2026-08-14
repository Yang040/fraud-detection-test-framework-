"""CI 框架验证测试 - 无后端服务时验证测试框架结构完整性，并生成 Allure 报告"""
import sys
import inspect
import pytest
import allure

sys.path.insert(0, '.')


@allure.feature("框架结构验证")
@allure.story("ApiClient 导入检查")
def test_api_client_importable():
    """验证 ApiClient 可正常导入"""
    from utils.api_client import ApiClient
    assert ApiClient is not None


@allure.feature("框架结构验证")
@allure.story("test_login 参数化检查")
def test_login_parametrize():
    """验证 test_login 参数化装饰器生效"""
    from test_login import test_login
    sig = inspect.signature(test_login)
    params = list(sig.parameters.keys())
    assert 'username' in params, 'test_login 缺少 username 参数'
    assert 'expected_code' in params, 'test_login 缺少 expected_code 参数'
    assert 'base_url' in params, 'test_login 缺少 base_url fixture'


@allure.feature("框架结构验证")
@allure.story("test_transaction 参数化检查")
def test_transaction_parametrize():
    """验证 test_transaction 参数化装饰器生效"""
    from test_transaction import test_transaction
    sig = inspect.signature(test_transaction)
    params = list(sig.parameters.keys())
    assert 'amount' in params, 'test_transaction 缺少 amount 参数'
    assert 'expected_riskLevel' in params, 'test_transaction 缺少 expected_riskLevel 参数'
    assert 'expected_decision' in params, 'test_transaction 缺少 expected_decision 参数'


@allure.feature("框架结构验证")
@allure.story("conftest fixture 检查")
def test_base_url_fixture():
    """验证 conftest.py 提供 base_url fixture"""
    from conftest import base_url
    assert base_url is not None


@allure.feature("框架结构验证")
@allure.story("test_security 模块导入检查")
def test_security_module_importable():
    """验证 test_security 模块可正常导入"""
    from test_security import test_unauthorized_access, NoAuthApiClient
    assert test_unauthorized_access is not None
    assert NoAuthApiClient is not None


@allure.feature("框架结构验证")
@allure.story("test_review 模块导入检查")
def test_review_module_importable():
    """验证 test_review 模块可正常导入"""
    from test_review import test_review_task_flow, test_review_task_action, test_review_tasks_pagination
    assert test_review_task_flow is not None
    assert test_review_task_action is not None
    assert test_review_tasks_pagination is not None


@allure.feature("框架结构验证")
@allure.story("test_user 模块导入检查")
def test_user_module_importable():
    """验证 test_user 模块可正常导入"""
    from test_user import test_user_register, test_get_pending_users, test_user_review, test_user_ban, test_block_device
    assert test_user_register is not None
    assert test_get_pending_users is not None


@allure.feature("框架结构验证")
@allure.story("test_dashboard 模块导入检查")
def test_dashboard_module_importable():
    """验证 test_dashboard 模块可正常导入"""
    from test_dashboard import test_dashboard_structure, test_user_profile, test_manual_detect, test_mark_anomaly
    assert test_dashboard_structure is not None
    assert test_user_profile is not None
