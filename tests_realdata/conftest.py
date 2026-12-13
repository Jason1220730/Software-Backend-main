"""真实业务数据对照套件的公共夹具。

与 tests/conftest.py 的区别：
  * 不插入、不修改、不删除任何 user_main 账号；
  * 账号与密码直接读自 db.sqlite3 中的现有业务数据；
  * 仅清理本套件自己可能写入的商品（goodname 以 realdata_probe_ 开头）。

登录接口会按 Django 正常机制写入 django_session（默认 2 周后过期），
属于会话数据而非业务数据，与主套件行为一致，不做额外清理。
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


def _connect():
    return sqlite3.connect(str(DB_PATH), timeout=10)


# ---------------------------------------------------------------------------
# 报告配置
# ---------------------------------------------------------------------------

def pytest_configure(config):
    REPORT_DIR.mkdir(exist_ok=True)


@pytest.hookimpl(optionalhook=True)
def pytest_html_report_title(report):
    report.title = "pytest 对照报告 · 真实业务数据（/good/upload/）"


@pytest.hookimpl(optionalhook=True)
def pytest_metadata(metadata, config):
    import django
    import jwt
    metadata["被测接口"] = UPLOAD_URL
    metadata["Django"] = django.get_version()
    metadata["PyJWT"] = jwt.__version__
    metadata["数据来源"] = "db.sqlite3 / user_main 现有账号（不插入数据）"
    metadata["说明"] = "与 tests/ 夹具套件对照使用，说明见 tests/README.md"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """把账号、请求与响应附到 HTML 报告的用例明细中。"""
    outcome = yield
    report = outcome.get_result()
    if report.when == "call" and pytest_html is not None:
        exchange = getattr(item, "http_exchange", None)
        if exchange:
            extra = getattr(report, "extras", [])
            extra.append(
                pytest_html.extras.text(
                    json.dumps(exchange, ensure_ascii=False, indent=2),
                    name="账号 / 请求 / 响应",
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
    session = requests.Session()
    try:
        session.get(LOGIN_URL, timeout=3)
    except requests.RequestException as exc:
        session.close()
        pytest.exit(
            f"Django 服务不可达：{BASE_URL}\n原始错误：{exc}",
            returncode=2,
        )
    yield session
    session.close()


@pytest.fixture(scope="session", autouse=True)
def cleanup_probe_goods():
    """只清理本套件自己写入的商品，不动任何账号与业务数据。"""
    yield
    con = _connect()
    try:
        con.execute(
            "DELETE FROM good_goodinfo "
            "WHERE substr(goodname, 1, 15) = 'realdata_probe_'"
        )
        con.commit()
    finally:
        con.close()


@pytest.fixture(scope="session")
def login(http):
    """用业务库中的真实用户名与密码登录，令牌原样透传。"""
    cache = {}

    def _login(username: str, password: str) -> str:
        if username not in cache:
            resp = http.post(
                LOGIN_URL,
                json={"username": username, "password": password},
                timeout=5,
            )
            body = resp.json()
            assert body.get("result") == 1, (
                f"真实账号 {username} 登录失败：{body}"
            )
            cache[username] = body["token"]
        return cache[username]

    return _login
