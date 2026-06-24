"""统一返回体测试。"""

from platform_common.schemas.response import ApiResponse


def test_success_response() -> None:
    resp = ApiResponse.success(data={"key": "value"}, trace_id="trace-123")
    assert resp.code == 0
    assert resp.message == "success"
    assert resp.data == {"key": "value"}
    assert resp.trace_id == "trace-123"


def test_fail_response() -> None:
    resp = ApiResponse.fail(code=40100, message="未认证", trace_id="trace-456")
    assert resp.code == 40100
    assert resp.message == "未认证"
    assert resp.data is None
