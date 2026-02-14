"""邮件报告模块 - 生成 HTML 报告并通过邮件发送"""

import json
import logging
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from jinja2 import Template

from retail_monitor.config import (
    EMAIL_SMTP_HOST,
    EMAIL_SMTP_PORT,
    EMAIL_SENDER,
    EMAIL_PASSWORD,
    EMAIL_RECIPIENTS,
)

logger = logging.getLogger(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI',
                         'PingFang SC', 'Microsoft YaHei', sans-serif;
            background-color: #f5f5f5;
            margin: 0;
            padding: 20px;
            color: #333;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: #fff;
            border-radius: 8px;
            overflow: hidden;
            box-shadow: 0 2px 12px rgba(0,0,0,0.1);
        }
        .header {
            background: linear-gradient(135deg, #1a73e8, #0d47a1);
            color: #fff;
            padding: 30px;
            text-align: center;
        }
        .header h1 { margin: 0; font-size: 24px; }
        .header .date { opacity: 0.9; margin-top: 8px; font-size: 14px; }
        .stats {
            display: flex;
            justify-content: space-around;
            padding: 20px;
            background: #f8f9fa;
            border-bottom: 1px solid #e0e0e0;
        }
        .stat-item { text-align: center; }
        .stat-num {
            font-size: 28px;
            font-weight: bold;
            color: #1a73e8;
        }
        .stat-label { font-size: 12px; color: #666; margin-top: 4px; }
        .section { padding: 20px 30px; }
        .section h2 {
            font-size: 18px;
            color: #1a73e8;
            border-bottom: 2px solid #1a73e8;
            padding-bottom: 8px;
            margin-top: 24px;
        }
        .summary-text {
            line-height: 1.8;
            white-space: pre-wrap;
            background: #f8f9fa;
            padding: 16px;
            border-radius: 6px;
            border-left: 4px solid #1a73e8;
        }
        .article-card {
            border: 1px solid #e0e0e0;
            border-radius: 6px;
            padding: 16px;
            margin-bottom: 12px;
            transition: box-shadow 0.2s;
        }
        .article-card:hover { box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        .article-title {
            font-size: 15px;
            font-weight: bold;
            margin-bottom: 6px;
        }
        .article-title a { color: #1a73e8; text-decoration: none; }
        .article-meta { font-size: 12px; color: #888; margin-bottom: 8px; }
        .article-summary { font-size: 13px; color: #555; line-height: 1.6; }
        .tag {
            display: inline-block;
            padding: 2px 8px;
            border-radius: 3px;
            font-size: 11px;
            margin-right: 4px;
        }
        .tag-positive { background: #e8f5e9; color: #2e7d32; }
        .tag-negative { background: #ffebee; color: #c62828; }
        .tag-neutral { background: #e3f2fd; color: #1565c0; }
        .tag-keyword { background: #f3e5f5; color: #6a1b9a; }
        .tag-company { background: #fff3e0; color: #e65100; }
        .relevance-bar {
            display: inline-block;
            width: 60px;
            height: 6px;
            background: #e0e0e0;
            border-radius: 3px;
            overflow: hidden;
            vertical-align: middle;
        }
        .relevance-fill {
            height: 100%;
            background: #1a73e8;
            border-radius: 3px;
        }
        .footer {
            text-align: center;
            padding: 20px;
            font-size: 12px;
            color: #999;
            border-top: 1px solid #e0e0e0;
        }
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>零售科技舆情日报</h1>
        <div class="date">{{ report_date }}</div>
    </div>

    <div class="stats">
        <div class="stat-item">
            <div class="stat-num">{{ total_articles }}</div>
            <div class="stat-label">今日文章</div>
        </div>
        <div class="stat-item">
            <div class="stat-num">{{ positive_count }}</div>
            <div class="stat-label">正面报道</div>
        </div>
        <div class="stat-item">
            <div class="stat-num">{{ negative_count }}</div>
            <div class="stat-label">负面报道</div>
        </div>
        <div class="stat-item">
            <div class="stat-num">{{ company_mentions }}</div>
            <div class="stat-label">公司提及</div>
        </div>
    </div>

    <div class="section">
        <h2>每日行业总结</h2>
        <div class="summary-text">{{ daily_summary }}</div>
    </div>

    <div class="section">
        <h2>详细文章列表</h2>
        {% for article in articles %}
        <div class="article-card">
            <div class="article-title">
                <a href="{{ article.url }}">{{ article.title }}</a>
            </div>
            <div class="article-meta">
                {{ article.source }} | {{ article.published_at }}
                {% if article.keyword %}
                <span class="tag tag-keyword">{{ article.keyword }}</span>
                {% endif %}
                {% if article.company %}
                <span class="tag tag-company">{{ article.company }}</span>
                {% endif %}
                {% if article.sentiment %}
                <span class="tag tag-{{ article.sentiment }}">
                    {{ article.sentiment }}
                </span>
                {% endif %}
                {% if article.relevance_score %}
                <span style="margin-left:8px;">
                    相关度:
                    <span class="relevance-bar">
                        <span class="relevance-fill"
                              style="width:{{ (article.relevance_score * 100)|int }}%">
                        </span>
                    </span>
                </span>
                {% endif %}
            </div>
            <div class="article-summary">
                {{ article.summary or article.content[:200] }}
            </div>
        </div>
        {% endfor %}

        {% if not articles %}
        <p style="text-align:center;color:#999;padding:40px;">
            今日暂无监测到相关新闻
        </p>
        {% endif %}
    </div>

    <div class="footer">
        零售科技舆情监测系统 | 自动生成于 {{ generated_at }}
        <br>监测关键词: 电子价签 / 智能购物车 / 货架相机 / 零售机器人
    </div>
</div>
</body>
</html>
"""


class EmailReporter:
    """HTML 邮件报告生成与发送"""

    def __init__(self):
        self.template = Template(HTML_TEMPLATE)

    def generate_html(
        self, articles: list[dict], daily_summary: str
    ) -> str:
        """生成 HTML 报告内容"""
        now = datetime.now()

        # 统计数据
        positive_count = sum(
            1 for a in articles if a.get("sentiment") == "positive"
        )
        negative_count = sum(
            1 for a in articles if a.get("sentiment") == "negative"
        )
        company_mentions = sum(1 for a in articles if a.get("company"))

        # 解析 key_points
        for article in articles:
            if isinstance(article.get("key_points"), str):
                try:
                    article["key_points"] = json.loads(article["key_points"])
                except (json.JSONDecodeError, TypeError):
                    article["key_points"] = []

        html = self.template.render(
            report_date=now.strftime("%Y年%m月%d日"),
            total_articles=len(articles),
            positive_count=positive_count,
            negative_count=negative_count,
            company_mentions=company_mentions,
            daily_summary=daily_summary,
            articles=articles,
            generated_at=now.strftime("%Y-%m-%d %H:%M:%S"),
        )

        return html

    def send_email(self, html_content: str, subject: str = None) -> bool:
        """发送 HTML 邮件"""
        if not EMAIL_SENDER or not EMAIL_PASSWORD:
            logger.error("未配置邮件发送者或密码")
            return False

        if not EMAIL_RECIPIENTS:
            logger.error("未配置收件人列表")
            return False

        if subject is None:
            subject = (
                f"零售科技舆情日报 - "
                f"{datetime.now().strftime('%Y年%m月%d日')}"
            )

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = EMAIL_SENDER
        msg["To"] = ", ".join(EMAIL_RECIPIENTS)

        # 纯文本备选
        text_part = MIMEText("请使用支持 HTML 的邮件客户端查看本报告。", "plain", "utf-8")
        html_part = MIMEText(html_content, "html", "utf-8")
        msg.attach(text_part)
        msg.attach(html_part)

        try:
            with smtplib.SMTP(EMAIL_SMTP_HOST, EMAIL_SMTP_PORT) as server:
                server.starttls()
                server.login(EMAIL_SENDER, EMAIL_PASSWORD)
                server.sendmail(EMAIL_SENDER, EMAIL_RECIPIENTS, msg.as_string())

            logger.info("邮件发送成功，收件人: %s", EMAIL_RECIPIENTS)
            return True

        except smtplib.SMTPException as e:
            logger.error("邮件发送失败: %s", e)
            return False
