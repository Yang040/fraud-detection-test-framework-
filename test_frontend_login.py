import pytest
from playwright.sync_api import sync_playwright


def test_login_ui():
    with sync_playwright() as p:
        # 启动无头浏览器，关闭网络隔离
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        # 2. 打开登录页（URL 换成你自己的前端地址）
        page.goto("http://127.0.0.1:5173/", wait_until="domcontentloaded")

        # 3. 填写用户名（选择器自己去 F12 找，可能类似 '#username' 或 'input[name="username"]'）
        page.fill('input[placeholder="请输入账号"]', "admin")

        # 4. 填写密码
        page.fill('input[placeholder="请输入密码"]', "123456")

        # 5. 点击登录按钮
        page.click(".login-btn")

        # 6. 等待跳转成功（可能是某个元素出现，比如导航栏、用户名显示）
        page.wait_for_selector(".nav-item.active", timeout=5000)

        # 7. 截图保存
        page.screenshot(path="screenshots/login_success.png")

        # 8. 断言页面内容（比如页面上是否显示了 "admin" 或某个预期文字）
        assert "交易下单" in page.text_content(".nav-item.active")

        # 9. 关闭浏览器
        browser.close()