import pytest
import requests
from utils.api_client import ApiClient

@pytest.mark.parametrize("username,password,expected_code,expected_msg_key,expected_data",
                         [('admin','123456',0,'success',{'username':"admin",'userRole':2}),
                          ('','123456',-1,'不能为空',None),
                          ('admin','',-1,'不能为空',None),
                          ('02','123456',1,'用户不存在',None),
                          ('admin','12',1,'密码错误',None),
                          ("admin' OR '1'='1",'123456',1,'用户不存在',None),
                          ('aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa',
                           '123456',1,'用户不存在',None),
                          ('admin','<script>alert(1)</script>',1,'密码错误',None),
                          ('<img src=x onerror=alert(1)>','123456',1,'用户不存在',None),
                          ('   ','123456',-1,'不能为空',None),
                          ('admin','   ', -1,'不能为空',None),
                          ('admin','caféパスワード密码🎉',1,'密码错误',None),
                          ('ADMIN','123456',1,'用户不存在',None)],
ids=[
        '登录成功-admin',
        '登录失败-空用户名',
        '登录失败-空密码',
        '登录失败-用户不存在',
        '登录失败-密码错误',
        '登录失败-SQL注入尝试',
        '登录失败-超长用户名',
        '登录失败-XSS密码',
        '登录失败-XSS用户名',
        '登录失败-全空格用户名',
        '登录失败-全空格密码',
        '登录失败-特殊字符密码',
        '登录失败-大小写敏感',
    ]
                         )

def test_login(username,password,expected_code,expected_msg_key,expected_data,base_url):
    client = ApiClient(base_url=base_url)
    body={"username": username,"password": password}
    login_response = client.send_request("POST","/api/users/login",json=body)
    assert login_response.status_code == 200
    payload = login_response.json()
    assert payload['code'] == expected_code
    if expected_msg_key != 'success':
        assert expected_msg_key in payload.get('message', '')
    if expected_data is not None:
        data = payload["data"]
        for key, value in expected_data.items():
            assert data[key] == value
