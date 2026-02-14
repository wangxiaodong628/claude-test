"""定时任务调度模块"""

import logging
import time

import schedule

from retail_monitor.config import SCHEDULE_TIME

logger = logging.getLogger(__name__)


def start_scheduler(job_func):
    """启动定时任务，每天在配置时间运行"""
    schedule.every().day.at(SCHEDULE_TIME).do(job_func)
    logger.info("定时任务已设置: 每天 %s 执行", SCHEDULE_TIME)

    # 立即显示下次运行时间
    next_run = schedule.next_run()
    logger.info("下次运行时间: %s", next_run)

    while True:
        schedule.run_pending()
        time.sleep(60)
