"""新闻抓取模块 - 从多个新闻源获取相关文章"""

import logging
import os
from datetime import datetime, timedelta

import requests
from bs4 import BeautifulSoup

from retail_monitor.config import KEYWORDS, COMPANIES, NEWS_SOURCES

logger = logging.getLogger(__name__)

# 请求超时（秒）
REQUEST_TIMEOUT = 30


class NewsFetcher:
    """多源新闻抓取器"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": "RetailMonitor/1.0 (News Aggregator)"}
        )

    def fetch_all(self) -> list[dict]:
        """从所有已配置源抓取新闻"""
        all_articles = []

        for source_cfg in NEWS_SOURCES:
            api_key = os.getenv(source_cfg["api_key_env"], "")
            if not api_key:
                logger.warning(
                    "跳过 %s: 未配置 API Key (%s)",
                    source_cfg["name"],
                    source_cfg["api_key_env"],
                )
                continue

            fetcher = self._get_fetcher(source_cfg["name"])
            if fetcher:
                articles = fetcher(source_cfg, api_key)
                all_articles.extend(articles)
                logger.info(
                    "从 %s 获取 %d 篇文章", source_cfg["name"], len(articles)
                )

        # 按公司名标记
        all_articles = self._tag_companies(all_articles)

        # 去重
        seen_urls = set()
        unique = []
        for a in all_articles:
            if a["url"] not in seen_urls:
                seen_urls.add(a["url"])
                unique.append(a)

        logger.info("共获取 %d 篇去重后文章", len(unique))
        return unique

    def _get_fetcher(self, source_name: str):
        fetchers = {
            "NewsAPI": self._fetch_newsapi,
            "Bing News": self._fetch_bing_news,
        }
        return fetchers.get(source_name)

    def _fetch_newsapi(self, source_cfg: dict, api_key: str) -> list[dict]:
        """从 NewsAPI 抓取"""
        articles = []
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        for keyword in KEYWORDS:
            try:
                resp = self.session.get(
                    source_cfg["base_url"],
                    params={
                        "q": keyword,
                        "from": yesterday,
                        "sortBy": "publishedAt",
                        "language": "zh",
                        "pageSize": 20,
                        "apiKey": api_key,
                    },
                    timeout=REQUEST_TIMEOUT,
                )
                resp.raise_for_status()
                data = resp.json()

                for item in data.get("articles", []):
                    articles.append(
                        {
                            "title": item.get("title", ""),
                            "url": item.get("url", ""),
                            "source": item.get("source", {}).get("name", ""),
                            "content": item.get("description", "")
                            or item.get("content", ""),
                            "published_at": item.get("publishedAt", ""),
                            "keyword": keyword,
                        }
                    )
            except requests.RequestException as e:
                logger.error("NewsAPI 请求失败 (keyword=%s): %s", keyword, e)

        # 英文搜索
        for keyword in KEYWORDS:
            try:
                resp = self.session.get(
                    source_cfg["base_url"],
                    params={
                        "q": keyword,
                        "from": yesterday,
                        "sortBy": "publishedAt",
                        "language": "en",
                        "pageSize": 20,
                        "apiKey": api_key,
                    },
                    timeout=REQUEST_TIMEOUT,
                )
                resp.raise_for_status()
                data = resp.json()

                for item in data.get("articles", []):
                    articles.append(
                        {
                            "title": item.get("title", ""),
                            "url": item.get("url", ""),
                            "source": item.get("source", {}).get("name", ""),
                            "content": item.get("description", "")
                            or item.get("content", ""),
                            "published_at": item.get("publishedAt", ""),
                            "keyword": keyword,
                        }
                    )
            except requests.RequestException as e:
                logger.error("NewsAPI EN 请求失败 (keyword=%s): %s", keyword, e)

        return articles

    def _fetch_bing_news(self, source_cfg: dict, api_key: str) -> list[dict]:
        """从 Bing News Search API 抓取"""
        articles = []

        for keyword in KEYWORDS:
            try:
                resp = self.session.get(
                    source_cfg["base_url"],
                    headers={"Ocp-Apim-Subscription-Key": api_key},
                    params={
                        "q": keyword,
                        "count": 20,
                        "freshness": "Day",
                        "mkt": "zh-CN",
                    },
                    timeout=REQUEST_TIMEOUT,
                )
                resp.raise_for_status()
                data = resp.json()

                for item in data.get("value", []):
                    articles.append(
                        {
                            "title": item.get("name", ""),
                            "url": item.get("url", ""),
                            "source": item.get("provider", [{}])[0].get(
                                "name", ""
                            )
                            if item.get("provider")
                            else "",
                            "content": item.get("description", ""),
                            "published_at": item.get("datePublished", ""),
                            "keyword": keyword,
                        }
                    )
            except requests.RequestException as e:
                logger.error("Bing News 请求失败 (keyword=%s): %s", keyword, e)

        return articles

    def _tag_companies(self, articles: list[dict]) -> list[dict]:
        """为文章标记涉及的重点公司"""
        for article in articles:
            text = f"{article.get('title', '')} {article.get('content', '')}"
            matched = [c for c in COMPANIES if c.lower() in text.lower()]
            article["company"] = ", ".join(matched) if matched else ""
        return articles

    def fetch_article_full_text(self, url: str) -> str:
        """尝试抓取文章全文"""
        try:
            resp = self.session.get(url, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            # 移除无关标签
            for tag in soup(["script", "style", "nav", "header", "footer"]):
                tag.decompose()

            # 提取正文
            article_tag = soup.find("article")
            if article_tag:
                return article_tag.get_text(strip=True)[:3000]

            paragraphs = soup.find_all("p")
            text = " ".join(p.get_text(strip=True) for p in paragraphs)
            return text[:3000]
        except Exception as e:
            logger.debug("全文抓取失败 (%s): %s", url, e)
            return ""
