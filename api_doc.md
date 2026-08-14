在线交易欺诈检测系统 - 接口文档
项目业务流程概述
本项目是一个基于规则引擎与机器学习融合的实时风控系统，用于对交易进行风险识别与分级处置。

典型业务流程如下：

用户（普通管理员）通过 /api/users/login 登录系统，获得会话凭证（Cookie）。

登录后，用户可通过 /api/transactions/place 发起交易下单请求。系统自动触发风控引擎：

规则引擎（5条规则）对交易特征进行评分（满分100分），权重60%；

Python 机器学习模型（XGBoost）对交易进行预测打分，权重40%；

加权融合后得到综合评分 FinalScore = RuleScore × 0.6 + ModelScore × 0.4。

根据综合评分判定风险等级并执行对应操作：

FinalScore ≥ 80：HIGH风险 → 自动拒绝交易（REJECT），并生成复核任务；

50 ≤ FinalScore < 80：MEDIUM风险 → 进入人工复核（REVIEW），生成 t_review_task；

FinalScore < 50：LOW风险 → 直接放行（ALLOW）。

复核员通过 /api/transactions/review-tasks 获取待复核任务列表，并通过 /api/transactions/review-tasks/{taskId}/action 处理任务（APPROVE 或 REJECT）。

超级管理员可查看风险看板 /api/transactions/dashboard、管理用户注册审核、封禁设备或账号等。

系统支持 Python 模型调用失败时自动降级到 Java Mock 评分，保障核心流程不受影响。所有交易、规则命中、模型评分均落库存储，支持审计追溯。

📌 基础信息
Base URL：http://localhost:8080

认证方式：基于 Cookie 的 Session 认证（登录后自动携带）

响应格式：统一 JSON，结构为 {"code": 0, "data": ..., "msg": "..."}

测试账号：admin / 123456（超级管理员）

🔐 用户认证相关
1. 用户登录
POST /api/users/login

请求体：
{"username": "admin", "password": "123456"}

响应示例：
{"code": 0, "data": {"userId": 1, "username": "admin", "userRole": 2}, "msg": "登录成功"}

2. 用户注册
POST /api/users/register

请求体：
{"username": "newuser", "password": "password", "phone": "13800138000", "email": "user@example.com", "verificationCode": "企业名称或邀请码", "registerIp": "127.0.0.1"}

3. 获取待审核用户列表（仅超级管理员）
GET /api/users/pending

4. 审核用户（仅超级管理员）
POST /api/users/{userId}/review

请求体：
{"accountStatus": 1, "reviewer": "admin", "reviewNote": "审核备注"}

💰 交易与风控相关
5. 交易下单（核心接口）
POST /api/transactions/place

请求体：
{"transactionUserId": 1, "amount": 6999, "payMethod": "ALIPAY", "ipAddress": "114.114.114.114", "deviceId": "device-001", "location": "Beijing"}

注意：transactionUserId 必须是系统中已存在的用户 ID。

响应示例：
{"code": 0, "data": {"transactionId": 123, "riskLevel": "LOW", "decision": "ALLOW", "finalScore": 25}, "msg": "交易处理成功"}

6. 订单分页查询
GET /api/transactions/page

参数：userId（Long，可选），page（Integer，默认1），size（Integer，默认10）

7. 欺诈检测（手动触发）
POST /api/transactions/{txId}/detect

8. 异常标记
POST /api/transactions/{txId}/mark-anomaly

请求体：
{"anomalyType": "MANUAL_REVIEW", "note": "管理员人工标记"}

📋 复核任务相关
9. 获取复核任务列表
GET /api/transactions/review-tasks

10. 复核任务处理
POST /api/transactions/review-tasks/{taskId}/action

请求体：
{"action": "APPROVE", "assignee": "admin", "note": "人工复核通过"}

action 可选值：APPROVE（通过）、REJECT（拒绝）。

11. 复核任务分页查询
GET /api/transactions/review-tasks/page

参数：page（Integer，默认1），size（Integer，默认10），status（String，可选 PENDING/APPROVED/REJECTED）

📊 风险看板与用户画像
12. 风险看板统计
GET /api/transactions/dashboard

13. 获取用户画像
GET /api/transactions/user-profile/{transactionUserId}

14. 更新用户画像（手动触发）
POST /api/transactions/user-profile/{transactionUserId}/update

🛠️ 辅助接口
15. 获取交易用户列表
GET /api/transactions/transaction-users

16. 初始化测试用户
POST /api/transactions/init-test-users?count=10

17. 推送模拟交易数据
POST /api/transactions/push-transactions?count=10

18. 封禁设备（仅超级管理员）
POST /api/users/block-device

请求体：
{"deviceId": "device-001", "reason": "高风险交易封禁"}

19. 封禁账号（仅超级管理员）
POST /api/users/{userId}/ban

请求体：
{"reason": "高风险交易封禁账号"}

🔒 权限说明
接口	所需权限
/api/users/login、/api/users/register	无需登录
/api/users/pending、/api/users/{userId}/review、/api/users/block-device、/api/users/{userId}/ban	超级管理员
其他所有接口	已登录用户（普通管理员及以上）
🧪 测试账号
超级管理员：admin / 123456

普通管理员：需注册后由超级管理员审核通过
### BUG-001：模型评分百分比显示异常
- **发现时间**：2026-08-02
- **接口**：POST /api/transactions/place
- **现象**：reason 字段显示 "AI模型预测欺诈概率: 5833.00%"，概率值远超 100%
- **预期**：概率应在 0%~100% 之间
- **实际**：显示为 5833.00%
- **原因**：Python 模型已将预测概率转换为 0~100 的百分数值（如 58.33），但 Java 后端在拼接显示字符串时又乘了一次 100，导致 58.33 被显示成 5833.00%
- **修复**：移除 Java 侧对模型评分的二次乘 100 操作（或调整为只保留原始百分数值）
- **严重程度**：低（仅前端展示问题，不影响风控决策和数据库落库的正确性）
- **状态**：✅ 已修复
- ### BUG-002：全系统接口缺少认证与权限校验（严重安全漏洞）
- **发现时间**：2026-08-02
- **测试范围**：7个需登录/需管理员权限的接口
- **测试方法**：不携带任何Cookie或Token，直接调用接口
- **测试结果**：7/7 全部越权通过，拦截率 0%
- **涉及接口**：
  - POST /api/transactions/place（需登录）→ 越权通过
  - GET /api/transactions/review-tasks（需登录）→ 越权通过
  - GET /api/transactions/dashboard（需登录）→ 越权通过
  - GET /api/users/pending（需超管）→ 越权通过
  - POST /api/users/1/review（需超管）→ 越权通过
  - POST /api/users/1/ban（需超管）→ 越权通过
  - POST /api/users/block-device（需管理员）→ 越权通过
- **根因**：SpringBoot 后端未配置拦截器（Interceptor）或 AOP 切面进行统一的权限校验。登录接口仅做了明文密码比对（`user.getPassword().equals(request.password())`），未生成 Session/Token，后续请求无法区分用户身份。
- **严重程度**：**高危**——任何知道接口地址的人都可以直接操作交易、审核用户、封禁设备
- **修复建议**：
  1. 引入 JWT 认证机制（符合前后端分离架构，避免 Session 跨域问题）
  2. 后端添加拦截器，校验所有需认证接口的 Authorization 头
  3. 区分角色权限，超管接口额外校验 userRole
  4. 密码应加盐哈希存储（如 BCrypt），禁止明文比对
- **状态**：待修复
- ### BUG-003：登录接口存在用户枚举漏洞（中危）
- **发现时间**：2026-08-04
- **接口**：POST /api/users/login
- **测试方法**：分别使用「不存在的用户名」与「存在的用户名+错误密码」两种场景请求登录接口，对比返回信息
- **测试结果**：
  - 用户不存在时返回：`{"code": 1, "message": "用户不存在"}`
  - 密码错误时返回：`{"code": 1, "message": "密码错误"}`
- **风险**：两种失败场景返回不同的 message，攻击者可据此**批量探测系统中的有效用户名**——返回"用户不存在"则跳过，返回"密码错误"则将该用户名加入字典进行密码爆破，显著降低暴力破解成本
- **严重程度**：**中危**——不直接造成系统破坏，但为撞库/暴力破解提供前置信息
- **根因**：后端在 login 业务逻辑中针对"用户查询为空"与"密码不匹配"分别抛出了语义不同的异常信息，未遵循"失败信息统一化"的安全设计原则
- **修复建议**：
  1. 两种失败场景统一返回 `"用户名或密码错误"`，不区分用户名是否存在
  2. 前端提示信息同步统一，避免通过文案差异泄露用户存在性
  3. 可配合登录失败次数限制、IP 维度频控进一步缓解爆破风险
- **状态**：待修复
- ### BUG-004：登录接口全表加载存在性能隐患（低危）
- **发现时间**：2026-08-04
- **接口**：POST /api/users/login
- **发现过程**：在分析 SQL 注入测试未成功的原因时，审查后端 login 实现代码，发现用户查询逻辑未将用户名下推到数据库层
- **问题代码**：
  ```java
  Optional<User> userOpt = userRepository.findAll().stream()
          .filter(u -> u.getUsername().equals(request.username()))
          .findFirst();
  ```
- **风险**：
  1. `findAll()` 会将整张 user 表全部加载到 JVM 内存，再用 Stream 过滤，时间复杂度 O(N)
  2. 用户量增长后内存占用线性上升，10 万用户量级可能引发 OOM 或响应超时
  3. 高并发登录场景下，每个请求都触发全表加载，数据库 IO 与 JVM 内存压力成倍放大
  4. 该写法同时导致 SQL 注入测试失效——用户名未进入 SQL 语句，注入 payload 被当作普通字符串与内存中的 username 做 `.equals()` 比对，掩盖了真实的注入风险面
- **严重程度**：**低危**——当前数据量下不影响功能，但属于可扩展性缺陷
- **修复建议**：
  1. 改为 `userRepository.findByUsername(request.username())`，将过滤条件下推到数据库层
  2. 对应 SQL 走 `SELECT * FROM user WHERE username = ?`，配合 username 字段索引，复杂度降至 O(log N)
  3. 同时采用 MyBatis 的 `#{}` 参数占位符或 JPA 的方法命名查询，确保参数化查询防注入
- **状态**：待修复
- **实测数据（Locust 50并发压测，2026-08-05）**：
  - P50 = 6ms（单请求极快）
  - P99 = 1600ms（50并发下飙升至1.6秒）
  - P99.9 = 6600ms（6.6秒）
  - P99/P50 劣化倍数 = **267倍**，并发下长尾延迟严重
  - 数据来源：[reports/性能测试报告.md](reports/性能测试报告.md)
- ### BUG-005：风控引擎缺失模型高分短路机制（中危）
- **发现时间**：2026-08-04
- **接口**：POST /api/transactions/place
- **发现过程**：在参数化测试中反复触发大额交易，观察到 AI 模型预测欺诈概率为 100% 时，系统仅判定为中风险（MEDIUM）并进入人工复核，而非直接拒绝
- **问题代码**：
  ```java
  BigDecimal finalScore = BigDecimal.valueOf(ruleScore * 0.6)
          .add(modelScore.multiply(BigDecimal.valueOf(0.4)))
          .setScale(2, RoundingMode.HALF_UP);
  String level = finalScore.compareTo(BigDecimal.valueOf(80)) >= 0 ? "HIGH"
          : finalScore.compareTo(BigDecimal.valueOf(50)) >= 0 ? "MEDIUM" : "LOW";
  String decision = "HIGH".equals(level) ? "REJECT" : "MEDIUM".equals(level) ? "REVIEW" : "ALLOW";
  ```
- **风险**：
  1. 模型预测欺诈概率 100% 时，因规则评分偏低（如 65 分），综合评分被稀释为 79 分，仅触发 MEDIUM 进入人工复核队列，而非 HIGH 自动拒绝
  2. 业务后果：100% 欺诈交易在复核员下班或队列堆积期间可能被放行，错过最佳拦截窗口
  3. 根因：评分逻辑仅采用加权公式 + 阈值判断，缺少"模型评分超阈值直接 REJECT"的短路机制，高置信度欺诈信号被低规则评分稀释
- **严重程度**：**中危**——影响风控引擎核心决策能力，但不直接破坏系统功能
- **修复建议**：
  1. 在加权评分前增加模型短路判断：`if (modelScore >= 90) { return REJECT; }`
  2. 或采用"加权评分 + 一票否决"双轨制：综合评分定档位，但模型评分超阈值直接 override 为 HIGH
  3. 阈值需业务侧确认（建议 85~95 区间），避免模型误报导致正常交易被拒
- **状态**：待修复
- ### BUG-006：交易接口 payMethod 缺少枚举校验（低危）
- **发现时间**：2026-08-04
- **接口**：POST /api/transactions/place
- **测试方法**：传入非法支付方式 "CASH"，观察后端是否拦截
- **测试结果**：后端返回 `{"code": 0, "message": "success"}`，交易正常下单成功，未做枚举值校验
- **风险**：任意字符串均可作为 payMethod 入库，可能污染数据库 pay_method 字段，影响后续按支付方式统计的准确性
- **严重程度**：**低危**——不影响风控决策，但属于输入校验缺失
- **修复建议**：
  1. Controller 层对 payMethod 做枚举校验，仅允许 ALIPAY / WECHAT / BANK_CARD 等合法值
  2. 可使用 `@Pattern` 正则注解或自定义枚举校验注解
- **状态**：待修复
- ### BUG-007：交易接口并发性能瓶颈（低危）
- **发现时间**：2026-08-05
- **接口**：POST /api/transactions/place
- **发现方法**：Locust 50 并发压测，持续 3 分钟
- **实测数据**：
  - P50 = 190~250ms（正常）
  - P95 = 820~930ms
  - P99 = 2100~4400ms（2-4秒）
  - P99.9 = 7000~7400ms（7秒）
  - P99/P50 劣化倍数 = 10~20 倍
- **可能根因**：
  1. Python XGBoost 模型推理受 GIL 限制，并发下请求排队
  2. MySQL 写入竞争（每笔交易都要落库）
  3. 风控规则引擎计算开销
- **严重程度**：**低危**——毕设系统未做并发优化，属预期范围
- **修复建议**：
  1. 模型推理服务改用异步或多进程（如 gunicorn 多 worker）
  2. 数据库写入使用连接池
  3. 风控规则计算结果可加缓存（相同输入命中缓存）
- **状态**：待修复
- **数据来源**：[reports/性能测试报告.md](reports/性能测试报告.md)