import logging
from logging.config import dictConfig

from pythonjsonlogger import jsonlogger

from app.core.config import Settings


def configure_logging(settings: Settings) -> None:
    dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "json": {
                    "()": jsonlogger.JsonFormatter,
                    "fmt": "%(asctime)s %(levelname)s %(name)s %(message)s",
                }
            },
            "handlers": {
                "default": {
                    "class": "logging.StreamHandler",
                    "formatter": "json",
                }
            },
            "root": {
                "handlers": ["default"],
                "level": settings.app_log_level.upper(),
            },
            "loggers": {
                "uvicorn": {"level": settings.app_log_level.upper()},
                "uvicorn.error": {"level": settings.app_log_level.upper()},
                "uvicorn.access": {"level": settings.app_log_level.upper()},
            },
        }
    )
    logging.getLogger(__name__).info("logging_configured", extra={"service": settings.app_name})

