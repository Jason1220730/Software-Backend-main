# 发布商品模块 · pytest 接口自动化测试

配套教学 PPT：`../_pytest_ppt/pytest自动化测试-发布商品案例.pptx`（第 5 页用例设计表、第 6 页脚本实现）。
本目录是 PPT 中示例脚本的**可运行工程实现**，并输出真实的 HTML 测试报告。

## 一、目录与文件

| 文件 | 作用 |
|---|---|
| `../pytest.ini` | pytest 配置：用例目录、报告路径、自定义标记 |
| `../requirements-test.txt` | 测试依赖（不改动项目原有 `requirements.txt`） |
| `../run_tests.py` | 一键运行脚本：启动服务 → 执行 pytest → 关闭服务 |
| `tests/conftest.py` | 公共夹具：HTTP 会话、登录取令牌、测试账号准备与清理、报告环境信息 |
| `tests/test_create_good.py` | 4 条参数化用例（TC01–TC04） |
| `../reports/report.html` | 运行后生成的测试报告（单文件，可直接用浏览器打开） |
| `../reports/pytest-console.txt` | 最近一次运行的控制台输出留存 |
| `../reports/server.log` | 一键脚本启动的 Django 服务日志 |
| `../tests_realdata/test_real_accounts.py` | 真实业务数据对照套件（不造数据，与夹具套件并列对比） |
| `../tests_realdata/conftest.py` | 对照套件的夹具与报告配置，仅清理自身写入的商品 |
| `../reports/realdata-report.html` | 对照套件独立生成的 HTML 报告 |

**零侵入说明**：全部为新增文件，未改动任何业务源码、配置或原有数据。
测试期间会在 `db.sqlite3` 临时写入 2 个专用账号（ID 9101 / 9102），
session 结束时由 `autouse` 夹具的 `finally` 自动删除，并清理 `goodname` 以 `pytest_` 开头的商品记录。

## 二、运行步骤

依赖已安装在 `.venv` 中。换一台机器或重建虚拟环境时，先执行一次：

```bat
.venv\Scripts\python.exe -m pip install -r requirements-test.txt
```

**解释器必须指向项目虚拟环境。** 测试依赖只安装在 `.venv` 内，
直接执行 `python -m pytest` 会调用系统 Python，报 `No module named pytest`。
系统 Python 同时缺少 `pytest-html`、`django` 与 `PyJWT`；即便另行安装 pytest，
也会因 `pytest.ini` 的 `--html` 参数以及 `conftest.py` 中读取 Django/PyJWT 版本的钩子而失败。
用下面的命令确认当前 `python` 的实际指向：

```bat
python -c "import sys; print(sys.executable)"
```

输出路径须包含 `.venv\Scripts\python.exe`；否则按下列三种方式之一指定解释器。
此外，终端工作目录须为工程根目录 `Software-Backend-main/`
（即 `pytest.ini` 所在目录），否则 `testpaths` 与报告相对路径均会失效。

### 方式一：一键运行（推荐，课堂演示用）

在工程根目录 `Software-Backend-main/` 打开终端，按所用终端选一条命令：

```bat
:: Windows CMD
.venv\Scripts\python.exe run_tests.py
```
```powershell
# Windows PowerShell
.\.venv\Scripts\python.exe run_tests.py
```
```bash
# Git Bash
.venv/Scripts/python.exe run_tests.py
```

脚本自动完成：检查依赖 → 启动 Django 服务 → 等待端口就绪 → 执行 pytest →
关闭服务 → 打印报告路径。不需要开第二个终端，由脚本启动的服务会在结束时自动关闭。
若 8000 端口已有服务在运行，脚本直接复用且**不会关闭它**，避免影响你手动启动的服务；
此时不会有启动与关闭步骤，属正常现象。

可透传 pytest 参数，例如只跑一条用例或精简输出：

```bat
.venv\Scripts\python.exe run_tests.py -k TC01
.venv\Scripts\python.exe run_tests.py -q
```

退出码与 pytest 一致：**0** 为全部通过，**1** 为存在失败用例，**2** 为环境错误。
令牌兼容修复后，当前环境预期为 **0**（`4 passed`）。

### 方式二：手动运行（便于观察服务日志）

终端 A 启动服务并保持运行，终端 B 执行测试；解释器写法同上表。

```bat
:: 终端 A
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload

:: 终端 B
.venv\Scripts\python.exe -m pytest
```

服务地址不是 `127.0.0.1:8000` 时，在运行测试的终端先设置环境变量（PowerShell）：

```powershell
$env:PYTEST_BASE_URL = "http://192.168.1.10:8000"
.\.venv\Scripts\python.exe -m pytest
```

一键脚本同样读取该变量，并会在对应端口启动服务，与手动方式保持一致。

### 方式三：激活虚拟环境后使用 `python -m pytest`

若需保留 `python -m pytest` 这一命令形式，先激活虚拟环境，
使当前终端的 `python` 指向 `.venv`：

```bat
:: Windows CMD
.venv\Scripts\activate.bat
python -m pytest
```
```powershell
# Windows PowerShell
# 若提示脚本被禁止执行，先运行一次：
# Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pytest
```
```bash
# Git Bash
source .venv/Scripts/activate
python -m pytest
```

激活成功的标志是命令行前缀出现 `(.venv)`。激活后仍需在终端 A 保持
Django 服务运行（同方式二）；退出虚拟环境执行 `deactivate`。

### 输出文件

- `reports/report.html`：测试报告（pytest-html，`--self-contained-html`，无需联网即可打开）。
  表头含 Django / PyJWT 版本，每条用例明细含完整的「请求 / 响应 / 期望」信息。
- `reports/pytest-console.txt`：最近一次运行的控制台输出留存。
- `reports/server.log`：一键脚本启动的 Django 服务日志。
- `reports/realdata-report.html`：真实业务数据对照套件的独立报告（见第八节）。

**报告路径与工作目录有关。** `pytest.ini` 中 `--html=reports/report.html`
为相对路径，pytest 按执行时的工作目录解析。在工程根目录运行时生成
`reports/report.html`；若从 `tests/` 目录运行（例如在 IDE 中右键该目录执行），
则生成 `tests/reports/report.html`。两份报告内容一致，交付与讲解时以工程根
`reports/report.html` 为准。

PyCharm 内置预览地址形如
`http://localhost:63342/Software-Backend-main/reports/report.html?_ijt=...`，
其中 `63342` 为 IDE 内置服务器端口，`_ijt` 与 `_ij_reload` 为 IDE 参数，
`sort=result` 表示报告表格按结果排序。该地址仅在 IDE 运行期间于本机有效，
不能跨机器访问，也不能作为交付链接。报告已用 `--self-contained-html` 生成，
直接分发 `report.html` 文件即可离线打开。

## 三、用例设计

被测接口 `POST /good/upload/` 的源码校验链（`good/views.py` 第 43–69 行）：

```
Check(token) == -1 ?  ->  Main.wxid 为空 ?  ->  写入 GoodInfo(onsale=True)
```

| 用例 | 前置条件 | 方法 | 期望 `result` | 期望 `message` | 覆盖点 |
|---|---|---|---|---|---|
| TC01 | 已登录 + 已填微信号 | POST | 1 | `上传成功!` | 正向主流程、写库 |
| TC02 | token = `"0"`（未登录） | POST | 0 | `请先登录!` | 登录态拦截 |
| TC03 | 已登录 + 微信号为空 | POST | 0 | `请先填写微信号后再上传商品!` | 业务前置校验 |
| TC04 | 非 POST 请求 | GET | 0 | `前端炸了!` | 方法约束 |

用例用 `@pytest.mark.parametrize` 参数化，1 个测试函数覆盖 4 个场景；
`conftest.py` 中的 `login` 夹具通过 `/user/login/` 获取令牌并原样透传，
`http` 夹具复用 `requests.Session()`。

## 四、当前环境的实测结论

运行环境（实测）：Python 3.13.1 / Django 6.0.4 / PyJWT 2.12.1 / pytest 9.2.0。
`python manage.py check` 通过，服务可正常加载。

**本次真实执行结果：`4 passed in 0.13s`**
（完整输出见 `reports/pytest-console.txt`，HTML 报告见 `reports/report.html`）。

| 用例 | 结果 | 实际响应 | 覆盖点 |
|---|---|---|---|
| TC01 | PASSED | `{'result': 1, 'message': '上传成功!', 'id': ...}` | 正向主流程，写库 |
| TC02 | PASSED | `{'result': 0, 'message': '请先登录!'}` | 登录态拦截 |
| TC03 | PASSED | `{'result': 0, 'message': '请先填写微信号后再上传商品!'}` | 业务前置校验 |
| TC04 | PASSED | `{'result': 0, 'message': '前端炸了!'}` | 请求方法约束 |

四条用例分别覆盖接口的三层判断：令牌校验、`wxid` 非空校验、请求方法约束。
TC01 写入的商品记录由 `conftest.py` 的 `autouse` 夹具在 session 结束时清理，
测试前后业务数据保持一致（8 个账号 / 0 条商品）。

## 五、已实施的令牌兼容修复

修复前，源码中 PyJWT 1.x 时代的写法与当前 PyJWT 2.12 不兼容，
`Check()` 恒返回 `-1`，TC01、TC03 无法进入业务分支，实测为 `2 failed / 2 passed`。
按用户授权，已对前后端做如下修改（仅调整兼容写法，不改变接口契约与业务逻辑）：

| 文件 | 修改前 | 修改后 |
|---|---|---|
| `zhenguo/token.py::Check` | `decode(token[1:-1], 'secret_key', algorithm='HS256')` | `decode(token, 'secret_key', algorithms=['HS256'])` |
| `zhenguo/token.py::TokenLevel` | 同上 | 同上 |
| `user/views.py::login` | `token = str(token)[1:]` | 移除该行，直接下发标准 JWT |

**令牌格式约定（前后端统一）**：`/user/login/` 下发标准 JWT 字符串（以 `eyJ` 开头），
客户端原样存入 `sessionStorage`，请求时原样放入 JSON body 的 `token` 字段，
服务端 `Check()` 直接 `decode`，不做任何切片或引号剥离。

前端同步修改：
- `src/store/index.js`：补充上述约定说明；初始化时清除历史遗留的
  「带首尾单引号」或「首字符被截断」的旧令牌，避免页面显示已登录却持续收到「请先登录!」。
- `src/components/Sign/SignInForm.vue`：登录成功处标注令牌为原样透传。

前端其余组件均为 `token: this.$store.state.token` 的原样透传，功能逻辑无需改动。

修复后实测：`Check(GetToken('test', 1)) == 7`，`Check('0') == -1`，
`/good/upload/` 可达「上传成功!」，pytest 结果为 `4 passed`。

> 影响面：`Check()` 被 `good / demand / inform / message / trade / user`
> 六个应用的视图共同调用，本次修复对所有需要登录的接口同时生效。
> 已登录用户需重新登录一次以换取新格式令牌。

## 六、与 PPT 的对应关系

| PPT 页 | 工程实现 |
|---|---|
| 第 4 页 核心用法 | `pytest.ini`（配置）、`@pytest.mark.parametrize`、`fixture`、原生 `assert` |
| 第 5 页 用例表 | `CASES` 中的 TC01–TC04 |
| 第 6 页 脚本实现 | `tests/conftest.py` + `tests/test_create_good.py` |
| 第 6 页 运行结果 | `reports/report.html`（真实结果，与课件标注一致） |

PPT 中 `tester` / `nowxid` 为教学示意账号名，工程中对应
`pytest_wxid` / `pytest_nowxid`；PPT 的 `4 passed in 0.13s` 为本机实测输出，
耗时依环境而异。

## 七、讲课补充：测试函数里应该调用谁

PPT 第 4 页的 `test_add` 示例为：

```python
@pytest.mark.parametrize("a, b, expected", [(1, 2, 3), (0, 0, 0), (-1, 1, 0)])
def test_add(a, b, expected):
    assert a + b == expected
```

该示例用于单独说明 `parametrize` 的语法，把被测逻辑内联在断言中，
其执行对象是 Python 的 `+` 运算符，业务代码未被调用。
讲解时需明确：这是语法演示的最小实现，不是真实测试的写法示范。
真实测试函数里应出现**对被测对象的一次调用**，而不是被测逻辑的重新实现。

| 测试层次 | 被测对象 | 调用方式 | 断言对象 |
|---|---|---|---|
| 单元测试 | 业务模块函数，如 `calc.add` | `from calc import add` → `add(a, b)` | 函数返回值 |
| 接口自动化（本课案例） | HTTP 接口 `/good/upload/` | `http.post(upload_url, json=payload)` | 响应报文 `result` 与 `message` |
| 直接调视图函数 | `good.views.creategood` | `RequestFactory` 构造 `HttpRequest` 后调用 | 需自行解析 `HttpResponse` |

本案例采用第二种层次。功能模块的实现函数名虽然是 `creategood`，
但不直接导入调用：视图函数依赖 `HttpRequest`，直接调用需额外构造请求对象，
且会绕过 URL 路由、中间件、CSRF 处理、HTTP 状态码与 JSON 序列化，
无法覆盖用户实际经过的链路。第 6 页通过真实 HTTP 请求由 Django 框架
间接触发 `creategood`，再断言响应报文，是接口自动化测试的对应写法。

工程实现可与该示例对照阅读：`tests/test_create_good.py` 中的调用为
`http.post(upload_url, ...)`，断言为 `body["result"]` 与 `body["message"]`。
第 4 页（函数级单元测试）与第 6 页（HTTP 接口自动化）构成测试层次的递进。

> 2026-11-22 记录：用户确认 PPT 第 4 页示例暂时保持原样，本节作为讲课补充材料，
> 不改动课件。

## 八、真实业务数据对照套件（两套报告并排对比）

### 为什么需要两套

主套件 `tests/` 在测试开始时用夹具插入两个专用账号（9101 `wxid` 非空、
9102 `wxid` 为空），结束时删除。它验证的是**接口契约**：
`Check(token)` → `Main.wxid == ""` 分支 → 写 `GoodInfo`，即代码逻辑是否符合预期。
夹具保证用例可重复执行、不污染业务库。

代价是**真实业务数据的状态不在被测范围内**。当前 `user_main` 中 8 个真实账号的
`wxid` 全部是空字符串，意味着没有任何真实账号能发布商品；但 TC01 用夹具账号
9101 人为补齐了这一前置条件，所以主报告是 `4 passed`，该问题被掩盖。

实测对照（进程内调用 `creategood`，不写库）：

| 使用的账号 | `wxid` | 接口返回 | 对照 TC01 期望 |
|---|---|---|---|
| 真实账号 `test`（ID=7） | `''` | `请先填写微信号后再上传商品!` | 期望「上传成功!」→ 必然失败 |
| 夹具账号 9101 | `wx_pytest_001` | `上传成功!` | 一致 → 通过 |

### 对照套件做什么

`tests_realdata/` **不插入、不修改、不删除任何账号**，收集期直接读取
`db.sqlite3` 中 `user_main` 的现有账号（排除 9101 / 9102），用库中真实密码
登录 `/user/login/`，再调用 `/good/upload/`：

| 用例 | 内容 |
|---|---|
| `test_business_data_has_publishable_account` | 环境体检：断言业务库至少存在一个 `wxid` 非空的账号 |
| `test_real_account_can_publish[...]` | 对每个真实账号参数化，走完整登录与发布链路，断言「上传成功!」 |

该目录不在 `pytest.ini` 的 `testpaths = tests` 内，**默认不进主套件**，
主报告保持 `4 passed`。讲课时显式指定目录运行，并另写一份独立报告：

```bat
.venv\Scripts\python.exe run_tests.py tests_realdata/ --html=reports/realdata-report.html
```

命令行 `--html` 会覆盖 `pytest.ini` 中的默认报告路径，两份报告互不覆盖，可并排展示。

### 本机实测结果

| 套件 | 报告 | 结果 |
|---|---|---|
| 夹具套件 `tests/` | `reports/report.html` | `4 passed in 0.11s`，退出码 0 |
| 真实数据套件 `tests_realdata/` | `reports/realdata-report.html` | `9 failed in 0.32s`，退出码 1 |

9 条失败 = 1 条环境体检 + 8 个真实账号逐一发布失败；每条用例明细都附有
账号 `wxid`、完整请求与响应、以及期望值。退出码 1 属于预期结果，不是运行错误。

### 讲解要点

- **全绿不等于业务可用**：`4 passed` 只证明「接口逻辑 + 夹具构造的前置条件」
  这一闭环成立；真实数据能否支撑业务，需要另一类不造数据的检查来回答。
- 两个层次的目标不同：TC03 验证的是 `wxid` 为空时代码是否正确拒绝（覆盖分支，有效）；
  对照套件验证的是业务库里是否存在可用账号（覆盖数据可用性）。
- 这也解释了最初红报告的价值：当时 TC01 的失败里本就有一层根因是
  「业务库缺少已填微信号的账号」，为了让失败单纯归因于 PyJWT，夹具把这一层补掉了；
  修复 `decode` 之后，这一层从报告里消失，需靠对照套件才能重新观测到。

### 副作用与边界

- 登录会按 Django 正常机制写入 `django_session`（默认 2 周后过期），
  属于会话数据，与主套件行为一致，不额外清理。
- 若将来给某个真实账号填了 `wxid`，该账号的发布用例会真正写入 `GoodInfo`；
  套件用 `realdata_probe_` 前缀命名商品，由 `autouse` 夹具在结束时删除，
  不污染业务表。账号数据始终只读。
- 想让对照套件也变绿，需要给业务库至少一个账号填写 `wxid`——属于改业务数据，
  不在本套件职责范围内。
