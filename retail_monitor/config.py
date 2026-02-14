"""全局配置模块"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# 项目根目录
BASE_DIR = Path(__file__).resolve().parent.parent

# Claude API
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-20250514")

# 监测关键词
KEYWORDS = [
    "电子价签",
    "智能购物车",
    "货架相机",
    "零售机器人",
    "electronic shelf label",
    "smart shopping cart",
    "shelf camera",
    "retail robot",
]

# 重点公司
COMPANIES = [
    "汉朔科技",
    "SES-imagotag",
    "Pricer",
    "Hanshow",
]

# 新闻源
NEWS_SOURCES = [
    {
        "name": "NewsAPI",
        "base_url": "https://newsapi.org/v2/everything",
        "api_key_env": "NEWSAPI_KEY",
    },
    {
        "name": "Bing News",
        "base_url": "https://api.bing.microsoft.com/v7.0/news/search",
        "api_key_env": "BING_NEWS_KEY",
    },
]

# 邮件配置
EMAIL_SMTP_HOST = os.getenv("EMAIL_SMTP_HOST", "smtp.gmail.com")
EMAIL_SMTP_PORT = int(os.getenv("EMAIL_SMTP_PORT", "587"))
EMAIL_SENDER = os.getenv("EMAIL_SENDER", "")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD", "")
EMAIL_RECIPIENTS = [
    addr.strip()
    for addr in os.getenv("EMAIL_RECIPIENTS", "").split(",")
    if addr.strip()
]

# 定时任务
SCHEDULE_TIME = os.getenv("SCHEDULE_TIME", "08:00")

# 数据库
DB_PATH = BASE_DIR / "data" / "retail_monitor.db"

# 日志
LOG_DIR = BASE_DIR / "logs"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
