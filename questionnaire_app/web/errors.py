"""Consistent safe error pages for HTTP and unexpected application failures."""

from flask import Flask, current_app, render_template
from werkzeug.exceptions import HTTPException


def register_error_handlers(application: Flask) -> None:
    """Register user-friendly error responses without exposing internals."""

    @application.errorhandler(HTTPException)
    def render_http_error(error: HTTPException):
        default_messages = {
            400: "提交的信息不符合要求，请检查后重试。",
            401: "请登录后再继续操作。",
            403: "你没有访问此页面的权限。",
            404: "没有找到你要访问的页面或问卷。",
            413: "提交内容过大，请精简后重试。",
            429: "操作过于频繁，请稍后再试。",
            502: "服务暂时不可用，请稍后重试。",
            503: "该功能暂时不可用，请稍后重试。",
        }
        default_names = {
            400: "请求有误",
            401: "需要登录",
            403: "访问受限",
            404: "页面未找到",
            413: "内容过大",
            429: "请稍后再试",
            502: "服务暂时不可用",
            503: "功能暂时不可用",
        }
        description = str(error.description)
        if "<" in description or not any("\u4e00" <= character <= "\u9fff" for character in description):
            description = default_messages.get(error.code, "请求暂时无法完成。")
        return (
            render_template(
                "errors/error.html",
                status_code=error.code,
                error_name=default_names.get(error.code, error.name),
                error_message=description,
            ),
            error.code,
        )

    @application.errorhandler(Exception)
    def render_unexpected_error(error: Exception):
        if isinstance(error, HTTPException):
            return error
        current_app.logger.exception("Unexpected application error", exc_info=error)
        return (
            render_template(
                "errors/error.html",
                status_code=500,
                error_name="服务器暂时出了点问题",
                error_message="请稍后重试；如果问题持续出现，请联系系统管理员。",
            ),
            500,
        )
