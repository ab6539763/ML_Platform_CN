"""服务启动入口。"""

import uvicorn

from platform_common.config.settings import get_settings


def main() -> None:
    settings = get_settings()
    uvicorn.run(
        "data_service.app:create_app",
        factory=True,
        host=settings.data_service_host,
        port=settings.data_service_port,
        reload=settings.is_dev,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
