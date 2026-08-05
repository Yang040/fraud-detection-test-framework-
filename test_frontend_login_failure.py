import pytest
from playwright.sync_api import sync_playwright

def test_login_failure():
    with sync_playwright() as p:
        # 启动无头浏览器，关闭网络隔离
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        page.goto("http://127.0.0.1:5173/", wait_until="domcontentloaded")
        page.fill('input[placeholder="请输入账号"]', "admin")
        page.fill('input[placeholder="请输入密码"]',"wrongpassword")
        page.click(".login-btn")
        page.wait_for_selector(".el-message__content", timeout=5000)
        page.screenshot(path="screenshots/login_failed.png")
        assert "status code 500" in page.text_content('.el-message__content')
        browser.close()