"""
约定：
  * 本文件只提供测试基础设施，不修改任何业务源码；
  * 测试专用账号在 session 开始时写入 db.sqlite3，结束时自动删除；
  * 每次 HTTP 交互会写入 HTML 报告的用例明细，便于对失败结果做归因。

运行前提：先启动 Django 服务（见 tests/README.md）。
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

import pytest
import requests

try:
    import pytest_html
except ImportError:  # 未安装 pytest-html 时仍可用 pytest 跑用例
    pytest_html = None


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db.sqlite3"
REPORT_DIR = ROOT / "reports"

BASE_URL = os.getenv("PYTEST_BASE_URL", "http://127.0.0.1:8000")
LOGIN_URL = f"{BASE_URL}/user/login/"
UPLOAD_URL = f"{BASE_URL}/good/upload/"

# 测试专用账号：ID 取高段位，避免与业务数据冲突。
# 两个账号分别对应「已填微信号」与「未填微信号」两种前置条件。
ACCOUNTS = (
    (9101, "pytest_wxid",   "pytest123", "pytest_wxid@test.local",   "wx_pytest_001"),
    (9102, "pytest_nowxid", "pytest123", "pytest_nowxid@test.local", ""),
)
ACCOUNT_IDS = tuple(row[0] for row in ACCOUNTS)


def _connect():
    return sqlite3.connect(str(DB_PATH), timeout=10)


def _prepare_accounts():
    """幂等写入测试账号：先删后插，避免上次异常退出残留脏数据。"""
    con = _connect()
    try:
        con.executemany("DELETE FROM user_main WHERE ID = ?", [(i,) for i in ACCOUNT_IDS])
        con.executemany(
            "INSERT INTO user_main (ID, username, password, email, wxid) "
            "VALUES (?, ?, ?, ?, ?)",
            ACCOUNTS,
        )
        con.commit()
    finally:
        con.close()


def _cleanup():
    """清理测试账号，并移除测试可能写入的商品记录（goodname 带 pytest_ 前缀）。"""
    con = _connect()
    try:
        con.executemany("DELETE FROM user_main WHERE ID = ?", [(i,) for i in ACCOUNT_IDS])
        con.execute("DELETE FROM good_goodinfo WHERE goodname LIKE 'pytest_%'")
        con.commit()
    finally:
        con.close()


# ---------------------------------------------------------------------------
# 报告配置
# ---------------------------------------------------------------------------

def pytest_configure(config):
    REPORT_DIR.mkdir(exist_ok=True)


@pytest.hookimpl(optionalhook=True)
def pytest_html_report_title(report):
    report.title = "pytest 自动化测试报告 · 发布商品模块（/good/upload/）"


@pytest.hookimpl(optionalhook=True)
def pytest_metadata(metadata, config):
    """把运行环境写进报告表头，便于对失败结果分层归因。"""
    import django
    import jwt
    metadata["被测接口"] = UPLOAD_URL
    metadata["Django"] = django.get_version()
    metadata["PyJWT"] = jwt.__version__
    metadata["说明"] = "用例设计与结果说明见 tests/README.md"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """把每条用例的请求与响应附到 HTML 报告的用例明细中。"""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and pytest_html is not None:
        exchange = getattr(item, "http_exchange", None)
        if exchange:
            extra = getattr(report, "extras", [])
            extra.append(
                pytest_html.extras.text(
                    json.dumps(exchange, ensure_ascii=False, indent=2),
                    name="HTTP 请求 / 响应",
                )
            )
            report.extras = extra


# ---------------------------------------------------------------------------
# 夹具
# ---------------------------------------------------------------------------

@pytest.fixture(scope="session")
def upload_url():
    return UPLOAD_URL


@pytest.fixture(scope="session")
def http():
    """会话级 HTTP 客户端；服务不可达时给出可操作提示，而不是一堆连接栈。"""
    session = requests.Session()
    try:
        session.get(LOGIN_URL, timeout=3)
    except requests.RequestException as exc:
        session.close()
        pytest.exit(
            f"Django 服务不可达：{BASE_URL}\n"
            "请先执行：python manage.py runserver 127.0.0.1:8000\n"
            f"原始错误：{exc}",
            returncode=2,
        )
    yield session
    session.close()


@pytest.fixture(scope="session", autouse=True)
def accounts():
    """准备并清理测试专用账号；autouse 保证异常退出时也会执行清理。"""
    _prepare_accounts()
    try:
        yield ACCOUNTS
    finally:
        _cleanup()


@pytest.fixture(scope="session")
def login(http):
    """返回按用户名获取登录令牌的函数。

    令牌由 /user/login/ 下发后原样透传给被测接口，不做任何加工——
    接口契约要求客户端透传，测试代码不应模拟服务端的解析逻辑。
    """
    cache = {}

    def _login(username: str, password: str = "pytest123") -> str:
        if username not in cache:
            resp = http.post(
                LOGIN_URL,
                json={"username": username, "password": password},
                timeout=5,
            )
            body = resp.json()
            assert body.get("result") == 1, f"登录接口返回异常：{body}"
            cache[username] = body["token"]
        return cache[username]

    return _login
