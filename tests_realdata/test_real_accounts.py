"""真实业务数据对照套件（与 tests/ 的夹具套件并列，用于课堂对比）。

差异：本套件不插入任何账号，直接读取 db.sqlite3 中 user_main 的现有账号，
用真实密码登录 /user/login/ 后调用 /good/upload/。

目的：把「夹具造数据」掩盖的业务数据问题显性化。当前库中 8 个真实账号
wxid 全为空，TC01 在夹具套件里通过，在真实数据下必然失败。

默认不被 pytest.ini 的 testpaths = tests 收集，主报告保持 4 passed 不受影响。

运行（工程根目录）：
    .venv\\Scripts\\python.exe run_tests.py tests_realdata/ --html=reports/realdata-report.html
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db.sqlite3"


def _load_real_accounts():
    """收集期读取业务库真实账号，排除夹具专用 ID 9101 / 9102。"""
    con = sqlite3.connect(str(DB_PATH), timeout=10)
    try:
        rows = con.execute(
            "SELECT ID, username, password, wxid FROM user_main "
            "WHERE ID NOT IN (9101, 9102) ORDER BY ID"
        ).fetchall()
    finally:
        con.close()
    return [
        {"id": r[0], "username": r[1], "password": r[2], "wxid": r[3]}
        for r in rows
    ]


REAL_ACCOUNTS = _load_real_accounts()
CASE_IDS = [f"ID{a['id']}-{a['username']}" for a in REAL_ACCOUNTS]


def test_business_data_has_publishable_account():
    """环境体检：业务库至少需有一个已填微信号的账号，发布功能才可用。"""
    filled = [a for a in REAL_ACCOUNTS if a["wxid"]]
    assert filled, (
        f"业务库 user_main 共 {len(REAL_ACCOUNTS)} 个真实账号，"
        f"wxid 非空的 {len(filled)} 个；"
        "当前没有任何真实账号能够发布商品。"
    )


@pytest.mark.parametrize("account", REAL_ACCOUNTS, ids=CASE_IDS)
def test_real_account_can_publish(http, upload_url, login, account, request):
    """用真实账号走完整链路，断言接口应返回「上传成功!」。"""
    token = login(account["username"], account["password"])
    payload = {
        "token": token,
        "name": f"realdata_probe_{account['username']}_教材",
        "description": "真实业务数据对照用例",
        "category": 1,
        "price": 25.0,
    }
    resp = http.post(upload_url, json=payload, timeout=5)
    body = resp.json()

    request.node.http_exchange = {
        "账号": {
            "ID": account["id"],
            "username": account["username"],
            "wxid": account["wxid"],
        },
        "请求": {"method": "POST", "url": upload_url, "json": payload},
        "响应": {"status_code": resp.status_code, "body": body},
        "期望": {"result": 1, "message": "上传成功!"},
    }



    assert resp.status_code == 200, (
        f"[{account['username']}] HTTP 状态码期望 200，实际 {resp.status_code}"
    )
    assert body.get("result") == 1 and body.get("message") == "上传成功!", (
        f"真实账号 {account['username']}（ID={account['id']}, "
        f"wxid={account['wxid']!r}）未能发布商品；"
        f"期望 {{'result': 1, 'message': '上传成功!'}}，实际 {body}"
    )
