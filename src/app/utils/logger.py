import sys
from pathlib import Path
from loguru import logger

# 1. Define Log Paths
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "trading_agent.log"
JSON_LOG_FILE = LOG_DIR / "trading_agent.json.log"

# 2. Configure Logger
# Remove default handler (prevents duplicate logs)
logger.remove()

# A. Console Handler (Human Readable - for development)
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
    colorize=True
)

# B. File Handler (JSON - for analysis/debugging)
# Rotation: New file every 10 MB. Retention: Keep last 10 days.
logger.add(
    JSON_LOG_FILE,
    serialize=True,  # Saves as JSON
    rotation="10 MB",
    retention="10 days",
    level="DEBUG" 
)

# C. File Handler (Human Readable - for quick checks)
logger.add(
    LOG_FILE,
    rotation="1 day",
    retention="7 days",
    level="INFO"
)

# Export the configured logger
__all__ = ["logger"]