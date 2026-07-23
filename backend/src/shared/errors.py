"""类型化错误层级。所有业务异常继承 AppError，全局 handler 统一处理。"""

from __future__ import annotations


class AppError(Exception):
    code: str = "APP_ERROR"
    status_code: int = 500
    is_operational: bool = True

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if code is not None:
            self.code = code
        if status_code is not None:
            self.status_code = status_code

    def to_dict(self, request_id: str | None = None) -> dict[str, object]:
        return {
            "title": self.code,
            "status": self.status_code,
            "detail": self.message,
            "request_id": request_id or "",
        }


class NotFoundError(AppError):
    code = "NOT_FOUND"
    status_code = 404

    def __init__(self, resource: str, identifier: object | None = None) -> None:
        target = f"{resource} not found" if identifier is None else f"{resource} not found: {identifier}"
        super().__init__(target)


class ValidationError(AppError):
    code = "VALIDATION_ERROR"
    status_code = 422

    def __init__(self, errors: list[dict[str, object]] | str) -> None:
        if isinstance(errors, str):
            super().__init__(errors)
            self.errors: list[dict[str, object]] = []
        else:
            super().__init__("输入校验失败")
            self.errors = errors


class UnauthorizedError(AppError):
    code = "UNAUTHORIZED"
    status_code = 401

    def __init__(self, message: str = "未授权") -> None:
        super().__init__(message)


class ForbiddenError(AppError):
    code = "FORBIDDEN"
    status_code = 403

    def __init__(self, message: str = "禁止访问") -> None:
        super().__init__(message)
