#!/usr/bin/env python3
"""零售科技舆情监测系统 - 主入口

用法:
    python main.py              # 立即执行一次监测并启动定时任务
    python main.py --once       # 仅执行一次监测，不启动定时任务
    python main.py --schedule   # 仅启动定时任务（等待到设定时间执行）
"""

import argparse
import sys
import logging

from retail_monitor.utils.logger import setup_logging
from retail_monitor.pipeline import Pipeline
from retail_monitor.scheduler import start_scheduler


def main():
    parser = argparse.ArgumentParser(
        description="零售科技舆情监测系统"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="仅执行一次监测，不启动定时任务",
    )
    parser.add_argument(
        "--schedule",
        action="store_true",
        help="仅启动定时任务，等待到设定时间执行",
    )
    args = parser.parse_args()

    logger = setup_logging()
    logger.info("零售科技舆情监测系统启动")

    try:
        pipeline = Pipeline()
    except ValueError as e:
        logger.error("初始化失败: %s", e)
        sys.exit(1)

    if args.schedule:
        # 仅启动定时任务
        logger.info("定时模式: 等待定时执行...")
        start_scheduler(pipeline.run)
    elif args.once:
        # 仅运行一次
        logger.info("单次运行模式")
        pipeline.run()
    else:
        # 立即运行一次，然后启动定时任务
        logger.info("立即运行并启动定时任务")
        pipeline.run()
        start_scheduler(pipeline.run)


if __name__ == "__main__":
    main()
