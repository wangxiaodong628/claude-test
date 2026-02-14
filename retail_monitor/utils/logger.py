"""日志配置模块"""

import logging
import sys
from pathlib import Path

from retail_monitor.config import LOG_DIR, LOG_LEVEL


def setup_logging():
    """配置全局日志"""
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # 控制台输出
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)

    # 文件输出
    file_handler = logging.FileHandler(
        LOG_DIR / "retail_monitor.log", encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    # 根日志配置
    root_logger = logging.getLogger("retail_monitor")
    root_logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    return root_logger
