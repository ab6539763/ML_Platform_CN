"""服务启动入口。"""

import uvicorn

from platform_common.config.settings import get_settings


def main() -> None:
    """启动 admin-service。"""
    settings = get_settings()
    uvicorn.run(
        "admin_service.app:create_app",
        factory=True,
        host=settings.admin_service_host,
        port=settings.admin_service_port,
        reload=settings.is_dev,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
