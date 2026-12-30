# 慧眼鉴诈风控系统 - 接口自动化与安全测试

> 针对个人毕业设计「实时交易风控系统」（Vue3 + SpringBoot + MySQL + Python XGBoost）独立设计并实现的接口自动化与安全测试：封装统一请求客户端，用 Pytest 参数化覆盖 6 大模块共 63 条用例，并通过未授权访问扫描发现全系统接口缺少鉴权。

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Pytest](https://img.shields.io/badge/Pytest-7.4+-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 项目亮点

| 维度 | 数据 |
|---|---|
| 接口自动化用例 | **63 条**（登录 13 + 交易 16 + 安全 7 + 复核 6 + 用户 11 + 看板 10） |
| 安全测试 | 扫描 **7 个**核心接口，发现 **7/7 无鉴权越权**（BUG-002） |
| 缺陷管理 | 累计发现 **7 个缺陷**（严重 1 / 一般 2 / 轻微 4），1 个已修复闭环 |

---

## 技术栈

| 分类 | 技术 |
|---|---|
| 测试框架 | Pytest + parametrize 数据驱动 |
| 接口测试 | Python Requests / Session 会话保持 |
| 被测系统 | Vue3 + SpringBoot + MySQL + Python XGBoost |

---

## 项目结构

```
├── conftest.py                   # 全局 Fixture（base_url）
├── utils/
│   ├── __init__.py
│   └── api_client.py             # ApiClient 封装（Session/超时/异常统一管理）
├── test_login.py                 # 登录接口参数化测试（13 条用例）
├── test_transaction.py           # 交易下单参数化测试（16 条用例：核心 + 参数校验 + 分页）
├── test_security.py              # 安全测试：未授权访问扫描（7 个接口）
├── test_review.py                # 复核任务测试（3 个函数：流程 + 操作 + 分页）
├── test_user.py                  # 用户管理测试（注册/审核/封禁/设备封禁，11 条用例）
├── test_dashboard.py             # 风险看板 & 用户画像测试（10 条用例）
├── api_doc.md                    # 接口文档 + 7 个缺陷详细记录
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

### 2. 安全测试：未授权访问扫描（BUG-002）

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

---

## 缺陷管理（7 个缺陷）

| Bug ID | 描述 | 严重等级 | 状态 |
|---|---|---|---|
| BUG-001 | 模型评分百分比显示异常（5833%） | 轻微 | 已修复 |
| BUG-002 | 全系统接口缺少认证（7/7 越权） | **严重** | 待修复 |
| BUG-003 | 登录接口用户枚举漏洞 | 一般 | 待修复 |
| BUG-004 | 登录接口全表加载性能隐患 | 轻微 | 待修复 |
| BUG-005 | 风控引擎缺失模型高分短路机制 | 一般 | 待修复 |
| BUG-006 | payMethod 缺少枚举校验 | 轻微 | 待修复 |
| BUG-007 | 交易接口并发性能瓶颈 | 轻微 | 待修复 |

每个缺陷均记录了：发现过程、问题代码、根因分析、修复建议。详见 [api_doc.md](api_doc.md)。

---

## 快速启动

### 环境准备

```bash
# 安装 Python 依赖
pip install -r requirements.txt
```

### 运行测试

```bash
# 运行全量接口测试（63 条用例）
pytest -v

# 分模块运行
pytest -v test_login.py          # 登录接口
pytest -v test_transaction.py    # 交易接口
pytest -v test_security.py       # 安全扫描
pytest -v test_review.py         # 复核任务
pytest -v test_user.py           # 用户管理
pytest -v test_dashboard.py      # 风险看板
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
