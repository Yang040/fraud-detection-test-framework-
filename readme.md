# 慧眼鉴诈风控系统 - 自动化测试框架

本项目针对个人毕业设计 **「慧眼鉴诈系统」**（Vue3 + SpringBoot + MySQL）搭建的全栈自动化测试框架，涵盖接口自动化、UI 自动化、权限安全扫描及缺陷管理，旨在确保风控引擎与业务链路的稳定性。

## 🔧 技术栈
- **测试框架**：Pytest + Allure
- **接口自动化**：Python Requests / Session 会话保持 / 数据驱动
- **UI 自动化**：Playwright (Chromium Headless)
- **后端栈**：SpringBoot + MySQL + Python (XGBoost)
- **前端栈**：Vue3 + Element-Plus

## 📁 项目结构
├── conftest.py # 全局 Fixture（base_url、login_key）
├── utils/
│ └── api_client.py # 核心封装：ApiClient 类（统一请求、异常捕获、Session 管理）
├── test_login.py # 接口用例：登录模块（正向/反向场景）
├── test_transaction.py # 接口用例：交易下单 + 数据持久化链路验证
├── test_unauthorized_access.py # 安全测试：全站接口越权漏洞扫描
├── test_frontend_login.py # UI 用例：前端登录流程自动化 + 截图
├── api_doc.md # 接口文档、真实 Bug 记录与修复方案
├── screenshots/ # UI 测试截图存档
├── reports/ # pytest-html 基础报告
├── allure-results/ # Allure 源数据
└── README.md

## 📊 测试覆盖概览

### 1. 接口自动化测试
- **封装设计**：基于 `ApiClient` 实现对 `Base URL`、`Session`、超时重试的统一管理，测试用例只需关注业务参数。
- **业务链路**：覆盖 **“登录 → 获取 token → 交易下单 → 风控评分 → 分页查询”** 全链路，验证数据落库一致性。
- **参数化**：对登录接口进行正常/异常凭证的数据驱动测试。

### 2. 权限安全扫描 (高危)
- **发现**：通过编写未授权访问脚本，扫描 7 个核心业务接口。
- **结论**：系统后端缺失统一拦截器，**7/7 接口均可无需登录直接调用**（含审核用户、封禁设备等高危操作）。
- **报告**：已记录高危缺陷 `BUG-003`，并提出引入 JWT 认证的修复方案。

### 3. UI 自动化测试
- **方案**：使用 Playwright 无头浏览器模拟真实用户操作。
- **覆盖**：自动打开登录页 -> 输入凭证 -> 点击登录 -> 验证跳转后页面元素 -> 截图存档。
- **价值**：解决了接口正常但前端渲染异常难以排查的问题。

### 4. 缺陷管理实例
在测试过程中，我已将发现的问题完整记录于 `api_doc.md`：
- **[BUG-002]** 模型评分显示异常（5833.00%）：Python 与 Java 层均做了一次乘 100 操作。
- **[BUG-003]** 全系统越权漏洞（P0 级）：因仅做明文密码比对，缺失拦截器与 JWT 机制。
- **解决闭环**：均完成了“定位根因 -> 修复代码 -> 回归验证”的闭环处理。

## ⚡ 如何运行

### 1. 环境准备
确保本地已安装 Python 3.x、Node.js、Java、MySQL。
```bash
# 初始化测试依赖
pip install -r requirements.txt
playwright install chromium
# 启动 SpringBoot（默认 8080 端口）
mvn spring-boot:run
# 启动 Vue 前端（默认 5173 端口，务必加 --host 避免无头浏览器解析故障）
npm run dev -- --host 0.0.0.0
# 运行全量测试并生成 Allure 可视化报告
pytest -v --alluredir=allure-results
allure serve allure-results

# 仅运行接口测试
pytest -v test_login.py test_transaction.py

# 仅运行 UI 测试（会生成截图）
pytest -v test_frontend_login.py