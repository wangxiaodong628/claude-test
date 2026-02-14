"""Claude API 分析模块 - 使用 Claude 对新闻进行智能分析"""

import json
import logging
from typing import Optional

import anthropic

from retail_monitor.config import ANTHROPIC_API_KEY, CLAUDE_MODEL

logger = logging.getLogger(__name__)

ANALYSIS_PROMPT = """你是一位零售科技行业分析师。请分析以下新闻文章，并以 JSON 格式返回分析结果。

文章标题: {title}
文章来源: {source}
文章内容: {content}
关联关键词: {keyword}
关联公司: {company}

请返回以下 JSON 格式（不要包含其他文本，只返回 JSON）：
{{
    "summary": "50字以内的中文摘要",
    "sentiment": "positive/negative/neutral 之一",
    "relevance_score": 0.0到1.0之间的相关性评分（与零售科技的相关程度）,
    "key_points": ["关键信息点1", "关键信息点2", "关键信息点3"],
    "industry_impact": "对零售科技行业的潜在影响（一句话）"
}}"""

DAILY_SUMMARY_PROMPT = """你是一位零售科技行业分析师。以下是今日监测到的所有零售科技相关新闻摘要。
请撰写一份简洁的每日行业总结（中文），包含：

1. 今日要闻概览（3-5条重点）
2. 重点公司动态（汉朔科技、SES-imagotag、Pricer）
3. 行业趋势观察
4. 值得关注的信号

今日新闻数据：
{articles_json}

请以结构化的中文文本输出，适合作为邮件报告内容。"""


class ClaudeAnalyzer:
    """使用 Claude API 分析新闻"""

    def __init__(self):
        if not ANTHROPIC_API_KEY:
            raise ValueError("未配置 ANTHROPIC_API_KEY")
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        self.model = CLAUDE_MODEL

    def analyze_article(self, article: dict) -> Optional[dict]:
        """分析单篇文章"""
        try:
            prompt = ANALYSIS_PROMPT.format(
                title=article.get("title", ""),
                source=article.get("source", ""),
                content=article.get("content", "")[:2000],
                keyword=article.get("keyword", ""),
                company=article.get("company", ""),
            )

            message = self.client.messages.create(
                model=self.model,
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )

            response_text = message.content[0].text.strip()

            # 提取 JSON（处理可能的 markdown 包裹）
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0]
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0]

            analysis = json.loads(response_text.strip())
            logger.info("文章分析完成: %s", article.get("title", "")[:40])
            return analysis

        except json.JSONDecodeError as e:
            logger.error("JSON 解析失败: %s", e)
            return {
                "summary": article.get("title", ""),
                "sentiment": "neutral",
                "relevance_score": 0.5,
                "key_points": [],
                "industry_impact": "",
            }
        except anthropic.APIError as e:
            logger.error("Claude API 调用失败: %s", e)
            return None

    def generate_daily_summary(self, articles: list[dict]) -> str:
        """生成每日行业总结"""
        if not articles:
            return "今日未监测到相关新闻。"

        # 准备文章摘要数据
        summaries = []
        for a in articles:
            summaries.append(
                {
                    "title": a.get("title", ""),
                    "source": a.get("source", ""),
                    "summary": a.get("summary", ""),
                    "sentiment": a.get("sentiment", ""),
                    "relevance_score": a.get("relevance_score", 0),
                    "keyword": a.get("keyword", ""),
                    "company": a.get("company", ""),
                }
            )

        try:
            prompt = DAILY_SUMMARY_PROMPT.format(
                articles_json=json.dumps(summaries, ensure_ascii=False, indent=2)
            )

            message = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}],
            )

            summary = message.content[0].text.strip()
            logger.info("每日总结生成完成，共 %d 字", len(summary))
            return summary

        except anthropic.APIError as e:
            logger.error("生成每日总结失败: %s", e)
            return "每日总结生成失败，请查看日志。"
