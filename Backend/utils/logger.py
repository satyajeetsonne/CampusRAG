import logging
import re


DATABASE_URL_PATTERN = re.compile(
    r"(?i)(?:postgres(?:ql)?(?:\+\w+)?:\/\/)[^\s]+"
)


class DatabaseUrlRedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = DATABASE_URL_PATTERN.sub("[REDACTED_DATABASE_URL]", str(record.msg))
        if record.args:
            record.args = tuple(
                "[REDACTED_DATABASE_URL]"
                if isinstance(arg, str) and DATABASE_URL_PATTERN.search(arg)
                else arg
                for arg in record.args
            )
        return True


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    root_logger = logging.getLogger()
    if not any(isinstance(item, DatabaseUrlRedactionFilter) for item in root_logger.filters):
        root_logger.addFilter(DatabaseUrlRedactionFilter())


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
