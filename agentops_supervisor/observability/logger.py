import logging
import os
import json
from datetime import datetime

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

class StructuredLogger:
    def __init__(self, name="agentops"):
        self.logger = logging.getLogger(name)

        # Prevent duplicate handlers if reloaded
        if not self.logger.handlers:
            self.logger.setLevel(LOG_LEVEL)

            handler = logging.StreamHandler()
            handler.setFormatter(self.JSONFormatter())

            self.logger.addHandler(handler)

    class JSONFormatter(logging.Formatter):
        def format(self, record):
            log_data = {
                "timestamp": datetime.utcnow().isoformat(),
                "level": record.levelname,
                "logger": record.name,
                "message": record.getMessage(),
                "module": record.module,
                "line": record.lineno
            }
            return json.dumps(log_data)

    def info(self, message: str, **kwargs):
        self.logger.info(f"{message} {json.dumps(kwargs)}")

    def error(self, message: str, **kwargs):
        self.logger.error(f"{message} {json.dumps(kwargs)}")

    def debug(self, message: str, **kwargs):
        self.logger.debug(f"{message} {json.dumps(kwargs)}")
