import logging
import structlog
import logging


class DebugHandler(logging.Handler):
    def emit(self, record: logging.LogRecord):
        print(
            "LOGGER:",
            repr(record.name),
            "|",
            record.levelname,
            "|",
            record.getMessage(),
        )



def setup_logging():
    logging.disable(logging.INFO)
    logging.getLogger().addHandler(DebugHandler())

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="%Y-%m-%d %H:%M:%S"),
            structlog.dev.ConsoleRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(),
    )


