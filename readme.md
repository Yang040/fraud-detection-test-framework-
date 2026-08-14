# 慧眼鉴诈风控系统 - 自动化测试框架

> 针对个人毕业设计「实时交易风控系统」（Vue3 + SpringBoot + MySQL + Python XGBoost）独立设计并实现的全栈自动化测试框架，覆盖接口自动化、UI 自动化、安全扫描、性能压测及缺陷闭环管理。

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Pytest](https://img.shields.io/badge/Pytest-7.4+-green)
![CI](https://img.shields.io/badge/CI-GitHub%20Actions-brightgreen)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 项目亮点

| 维度 | 数据 |
|---|---|
| 接口自动化用例 | **63 条**（登录 13 + 交易 16 + 安全 7 + 复核 6 + 用户 11 + 看板 10） |
| 安全测试 | 扫描 **7 个**核心接口，发现 **P0 级越权漏洞**（7/7 无鉴权） |
| 性能压测 | Locust **50 并发**，覆盖登录 + 交易两条核心链路 |
| 缺陷管理 | 累计发现 **7 个 Bug**（1 个 P0 / 2 个中危 / 4 个低危），1 个已修复闭环 |
| 持续集成 | GitHub Actions 自动触发，Allure 报告 Artifact 自动归档 + Pages 在线部署 |

---

## 技术栈

| 分类 | 技术 |
|---|---|
| 测试框架 | Pytest + parametrize 数据驱动 |
| 接口测试 | Python Requests / Session 会话保持 |
| UI 自动化 | Playwright (Chromium Headless) |
| 性能压测 | Locust |
| 测试报告 | Allure |
| CI/CD | GitHub Actions |
| 被测系统 | Vue3 + SpringBoot + MySQL + Python XGBoost |

---

## 项目结构

```
├── .github/workflows/
│   └── ci.yml                    # GitHub Actions CI 配置
├── conftest.py                   # 全局 Fixture（base_url）
├── ci_verify.py                  # CI 框架验证脚本（无后端时验证结构完整性）
├── utils/
│   ├── __init__.py
│   └── api_client.py             # ApiClient 封装（Session/超时/异常统一管理）
├── test_login.py                 # 登录接口参数化测试（13 条用例）
├── test_transaction.py           # 交易下单参数化测试（16 条用例：核心 + 参数校验 + 分页）
├── test_security.py              # 安全测试：未授权访问扫描（7 个接口）
├── test_review.py                # 复核任务测试（3 个函数：流程 + 操作 + 分页）
├── test_user.py                  # 用户管理测试（注册/审核/封禁/设备封禁，11 条用例）
├── test_dashboard.py             # 风险看板 & 用户画像测试（10 条用例）
├── test_frontend_login.py        # UI 自动化：登录成功流程 + 截图
├── test_frontend_login_failure.py# UI 自动化：登录失败流程 + 截图
├── locustfile.py                 # Locust 压测脚本（登录 + 交易）
├── api_doc.md                    # 接口文档 + 7 个 Bug 详细记录
├── reports/
│   └── 性能测试报告.md            # Locust 压测分析报告
├── screenshots/                  # UI 测试截图存档
├── requirements.txt              # Python 依赖
└── readme.md
```

---

## 测试覆盖概览

### 1. 接口自动化测试（63 条用例）

**登录接口** `POST /api/users/login` — 13 条用例：

| 用例 ID | 场景 | 预期结果 |
|---|---|---|
| 登录成功-admin | 正向凭证 | code=0, 返回用户信息 |
| 登录失败-空用户名 | 用户名为空 | code=-1, "不能为空" |
| 登录失败-空密码 | 密码为空 | code=-1, "不能为空" |
| 登录失败-用户不存在 | 不存在的用户 | code=1, "用户不存在" |
| 登录失败-密码错误 | 正确用户+错误密码 | code=1, "密码错误" |
| 登录失败-SQL注入尝试 | `' OR '1'='1` | code=1, "用户不存在" |
| 登录失败-超长用户名 | 200+ 字符 | code=1, "用户不存在" |
| 登录失败-XSS密码 | `<script>alert(1)</script>` | code=1, "密码错误" |
| 登录失败-XSS用户名 | `<img src=x onerror=alert(1)>` | code=1, "用户不存在" |
| 登录失败-全空格用户名 | 全空格 | code=-1, "不能为空" |
| 登录失败-全空格密码 | 全空格 | code=-1, "不能为空" |
| 登录失败-特殊字符密码 | Unicode/emoji 混合 | code=1, "密码错误" |
| 登录失败-大小写敏感 | ADMIN（大写） | code=1, "用户不存在" |

**交易接口** `POST /api/transactions/place` — 16 条用例：

| 分类 | 用例 | 说明 |
|---|---|---|
| 核心风控 | 低风险-小额交易 (LOW/ALLOW) | 100元 ALIPAY |
| 核心风控 | 中风险-触发复核 (MEDIUM/REVIEW) | 20000元 ALIPAY |
| 核心风控 | 金额为0 | 参数校验失败 |
| 核心风控 | 金额为负数 | 参数校验失败 |
| 核心风控 | 非法支付方式-BUG006 | "CASH" 应被拦截（待修复） |
| 参数校验 | 缺少transactionUserId | 必填校验 |
| 参数校验 | 缺少amount | 必填校验 |
| 参数校验 | 缺少payMethod | 必填校验 |
| 参数校验 | 非法用户ID (99999) | 用户不存在 |
| 多支付方式 | 微信支付-正向 | WECHAT 通道 |
| 多支付方式 | 银行卡-正向 | BANK_CARD 通道 |
| 边界测试 | 超大金额 (99999999) | 无金额上限校验（缺陷） |
| 分页查询 | 第1页5条 | 字段完整性校验 |
| 分页查询 | 第1页10条 | 字段完整性校验 |
| 分页查询 | 第2页5条 | 翻页验证 |
| 分页查询 | 第999页（空页） | 空页返回验证 |

**安全测试**（7 条）、**复核任务**（6 条）、**用户管理**（11 条）、**风险看板**（10 条）详细用例见各 test_*.py 源文件。

### 2. 安全测试：未授权访问扫描（P0 级漏洞）

编写 `test_security.py` 脚本，不携带任何 Cookie/Token，直接调用 7 个需认证接口：

| 接口 | 所需权限 | 越权结果 |
|---|---|---|
| POST /api/transactions/place | 已登录 | 越权通过 |
| GET /api/transactions/review-tasks | 已登录 | 越权通过 |
| GET /api/transactions/dashboard | 已登录 | 越权通过 |
| GET /api/users/pending | 超级管理员 | 越权通过 |
| POST /api/users/1/review | 超级管理员 | 越权通过 |
| POST /api/users/1/ban | 超级管理员 | 越权通过 |
| POST /api/users/block-device | 管理员 | 越权通过 |

**结论**：7/7 接口拦截率 0%，根因为后端缺失统一拦截器，详见 [BUG-002](api_doc.md)。

### 3. UI 自动化测试

基于 Playwright 无头浏览器，覆盖登录成功/失败两种场景，自动截图存档至 `screenshots/`。

### 4. 性能压测

基于 Locust 对登录与交易接口开展 50 并发压测，关键指标：

| 接口 | P50 | P95 | P99 | P99.9 |
|---|---|---|---|---|
| 登录 | 6ms | 380ms | 1600ms | 6600ms |
| 交易下单 | 190ms | 870ms | 3300ms | 7200ms |

> 完整压测数据见 [reports/性能测试报告.md](reports/性能测试报告.md)

---

## 缺陷管理（7 个 Bug）

| Bug ID | 描述 | 严重等级 | 状态 |
|---|---|---|---|
| BUG-001 | 模型评分百分比显示异常（5833%） | 低危 | 已修复 |
| BUG-002 | 全系统接口缺少认证（P0 越权漏洞） | **高危** | 待修复 |
| BUG-003 | 登录接口用户枚举漏洞 | 中危 | 待修复 |
| BUG-004 | 登录接口全表加载性能隐患 | 低危 | 待修复 |
| BUG-005 | 风控引擎缺失模型高分短路机制 | 中危 | 待修复 |
| BUG-006 | payMethod 缺少枚举校验 | 低危 | 待修复 |
| BUG-007 | 交易接口并发性能瓶颈 | 低危 | 待修复 |

每个 Bug 均记录了：发现过程、问题代码、根因分析、修复建议。详见 [api_doc.md](api_doc.md)。

---

## 持续集成

GitHub Actions CI 配置文件：[.github/workflows/ci.yml](.github/workflows/ci.yml)

**CI 流程**：
1. 检出代码 → 安装 Python 3.10 → 安装依赖
2. 检测后端服务可达性：
   - 可达 → 运行全量 Pytest 用例
   - 不可达 → 运行 `ci_verify.py` 框架结构验证
3. 生成 Allure 报告 → 上传为 Artifact（保留 14 天）

**触发条件**：push 到 main/master/develop 分支、Pull Request、手动触发

---

## 快速启动

### 环境准备

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装 Playwright 浏览器（UI 测试需要）
playwright install chromium
```

### 运行测试

```bash
# 运行全量接口测试（63 条用例）并生成 Allure 报告
pytest -v --alluredir=allure-results
allure serve allure-results

# 分模块运行
pytest -v test_login.py          # 登录接口
pytest -v test_transaction.py    # 交易接口
pytest -v test_security.py       # 安全扫描
pytest -v test_review.py         # 复核任务
pytest -v test_user.py           # 用户管理
pytest -v test_dashboard.py      # 风险看板

# 运行安全扫描
python test_security.py

# 运行 UI 自动化测试（需先启动前端）
pytest -v test_frontend_login.py

# 运行 Locust 压测（浏览器打开 http://localhost:8089）
locust -f locustfile.py --host http://localhost:8080
```

### 被测系统启动

```bash
# 启动 SpringBoot 后端（默认 8080 端口）
mvn spring-boot:run

# 启动 Vue 前端（默认 5173 端口）
npm run dev -- --host 0.0.0.0
```

---

## 测试账号

| 角色 | 账号 | 密码 |
|---|---|---|
| 超级管理员 | admin | 123456 |
| 普通管理员 | 需注册后由超管审核 | - |