"""全局异常处理器注册。"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from platform_common.constants.error_codes import ErrorCode
from platform_common.exceptions import BizException
from platform_common.middleware.trace import get_trace_id
from platform_common.schemas.response import ApiResponse


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器。"""

    @app.exception_handler(BizException)
    async def biz_exception_handler(request: Request, exc: BizException) -> JSONResponse:
        trace_id = get_trace_id() or getattr(request.state, "trace_id", "")
        body = ApiResponse.fail(
            code=exc.code,
            message=exc.message,
            trace_id=trace_id,
            data=exc.details if exc.details else None,
        )
        return JSONResponse(
            status_code=exc.http_status,
            content=body.model_dump(mode="json"),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        trace_id = get_trace_id() or getattr(request.state, "trace_id", "")
        details = {"errors": exc.errors()}
        body = ApiResponse.fail(
            code=ErrorCode.VALIDATION_ERROR.value,
            message=ErrorCode.VALIDATION_ERROR.message,
            trace_id=trace_id,
            data=details,
        )
        return JSONResponse(status_code=422, content=body.model_dump(mode="json"))

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        trace_id = get_trace_id() or getattr(request.state, "trace_id", "")
        body = ApiResponse.fail(
            code=exc.status_code,
            message=str(exc.detail),
            trace_id=trace_id,
        )
        return JSONResponse(status_code=exc.status_code, content=body.model_dump(mode="json"))

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        trace_id = get_trace_id() or getattr(request.state, "trace_id", "")
        body = ApiResponse.fail(
            code=ErrorCode.INTERNAL_ERROR.value,
            message=ErrorCode.INTERNAL_ERROR.message,
            trace_id=trace_id,
        )
        return JSONResponse(status_code=500, content=body.model_dump(mode="json"))
