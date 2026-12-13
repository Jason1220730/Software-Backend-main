"""「发布商品」接口 pytest 自动化测试用例（对应教学 PPT 第 5 页 TC01–TC04）。

被测接口：POST /good/upload/  ->  zhenguo/urls.py  ->  good.views.creategood
源码校验链（good/views.py 第 43–69 行）：
    Check(token) 登录校验  ->  Main.wxid 非空校验  ->  写入 GoodInfo(onsale=True)

断言对象是接口契约：HTTP 状态码、响应体 result 与 message。
"""
import pytest

# 用例编号 / 登录账号 / 令牌类型 / 请求方法 / 期望 result / 期望 message
# 实际账号由 conftest.py 的 fixture 准备。
CASES = [
    ("TC01", "pytest_wxid",   "valid",   "post", 1, "上传成功!"),
    ("TC02", "pytest_wxid",   "invalid", "post", 0, "请先登录!"),
    ("TC03", "pytest_nowxid", "valid",   "post", 0, "请先填写微信号后再上传商品!"),
    ("TC04", None,            None,      "get",  0, "前端炸了!"),
]


@pytest.mark.interface
@pytest.mark.parametrize(
    "case,user,token_kind,method,expect_result,expect_message",
    CASES,
)
def test_create_good(
    http,
    upload_url,
    login,
    case,
    user,
    token_kind,
    method,
    expect_result,
    expect_message,
    request,
):
    payload = {
        "name": f"pytest_{case}_二手教材",
        "description": "pytest 自动化测试数据",
        "category": 1,
        "price": 25.0,
    }
    if token_kind == "valid":
        payload["token"] = login(user)
    elif token_kind == "invalid":
        payload["token"] = "0"

    kwargs = {"timeout": 5}
    if method == "post":
        kwargs["json"] = payload
    resp = getattr(http, method)(upload_url, **kwargs)
    body = resp.json()

    # 写入 HTML 报告的用例明细，失败时可直接看到「期望 vs 实际」
    request.node.http_exchange = {
        "用例": case,
        "请求": {"method": method.upper(), "url": upload_url, "json": payload},
        "响应": {"status_code": resp.status_code, "body": body},
        "期望": {"result": expect_result, "message": expect_message},
    }

    assert resp.status_code == 200, (
        f"[{case}] HTTP 状态码期望 200，实际 {resp.status_code}"
    )
    assert body["result"] == expect_result, (
        f"[{case}] result 期望 {expect_result}，实际 {body.get('result')}；"
        f"完整响应：{body}"
    )
    assert body["message"] == expect_message, (
        f"[{case}] message 期望 {expect_message!r}，实际 {body.get('message')!r}；"
        f"完整响应：{body}"
    )
