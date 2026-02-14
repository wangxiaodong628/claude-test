"""核心处理流水线 - 串联抓取、分析、报告全流程"""

import logging
from datetime import datetime

from retail_monitor.fetchers.news_fetcher import NewsFetcher
from retail_monitor.analyzers.claude_analyzer import ClaudeAnalyzer
from retail_monitor.reporters.email_reporter import EmailReporter
from retail_monitor.storage.database import Database

logger = logging.getLogger(__name__)


class Pipeline:
    """主处理流水线"""

    def __init__(self):
        self.db = Database()
        self.fetcher = NewsFetcher()
        self.analyzer = ClaudeAnalyzer()
        self.reporter = EmailReporter()

    def run(self):
        """执行完整的监测流程"""
        logger.info("=" * 60)
        logger.info("开始执行零售科技舆情监测流程")
        logger.info("=" * 60)

        # 1. 抓取新闻
        logger.info("[1/4] 正在抓取新闻...")
        articles = self.fetcher.fetch_all()
        logger.info("抓取完成: %d 篇文章", len(articles))

        if not articles:
            logger.warning("未抓取到任何文章，流程终止")
            return

        # 2. 存储并分析
        logger.info("[2/4] 正在分析文章...")
        analyzed_count = 0
        for article in articles:
            article_id = self.db.insert_article(article)
            if article_id is None:
                continue

            # 尝试补充全文
            if len(article.get("content", "")) < 200:
                full_text = self.fetcher.fetch_article_full_text(article["url"])
                if full_text:
                    article["content"] = full_text

            # Claude 分析
            analysis = self.analyzer.analyze_article(article)
            if analysis:
                self.db.insert_analysis(article_id, analysis)
                article.update(analysis)
                analyzed_count += 1

        logger.info("分析完成: %d 篇文章", analyzed_count)

        # 3. 生成每日总结
        logger.info("[3/4] 正在生成每日总结...")
        today_articles = self.db.get_today_articles()
        daily_summary = self.analyzer.generate_daily_summary(today_articles)

        # 4. 生成并发送报告
        logger.info("[4/4] 正在生成并发送报告...")
        html_report = self.reporter.generate_html(today_articles, daily_summary)

        report_date = datetime.now().strftime("%Y-%m-%d")
        self.db.save_report(report_date, html_report, len(today_articles))

        # 保存本地副本
        report_path = (
            self.db.db_path.replace("retail_monitor.db", "")
            + f"report_{report_date}.html"
        )
        try:
            from pathlib import Path

            report_file = Path(report_path)
            report_file.parent.mkdir(parents=True, exist_ok=True)
            report_file.write_text(html_report, encoding="utf-8")
            logger.info("报告已保存至: %s", report_path)
        except OSError as e:
            logger.warning("保存本地报告失败: %s", e)

        # 发送邮件
        if self.reporter.send_email(html_report):
            self.db.mark_report_sent(report_date)
            logger.info("邮件报告发送成功")
        else:
            logger.warning("邮件发送失败，报告已保存至数据库和本地文件")

        # 输出统计
        stats = self.db.get_stats()
        logger.info("-" * 40)
        logger.info("本次运行统计:")
        logger.info("  今日文章数: %d", stats["today_articles"])
        logger.info("  历史总文章: %d", stats["total_articles"])
        logger.info("=" * 60)
