"""小红书扫码登录 + 数据采集（基于 Playwright）"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.collectors.base import BaseCollector
from src.domain.signal import Signal

# Session 持久化路径
SESSION_DIR = Path.home() / ".market-sentiment-tracker" / "sessions"
XHS_SESSION_FILE = SESSION_DIR / "xiaohongshu.json"

SEARCH_KEYWORDS = ["A股", "股票", "基金理财"]


class XiaohongshuCollector(BaseCollector):
    """
    小红书采集器（Playwright 方案）。

    首次使用需扫码登录（会弹出浏览器窗口显示二维码）。
    登录后 session 持久化到本地，后续无需重复登录。
    """

    name = "小红书"
    source_type = "kol"
    source_layer = "public"
    credibility = 0.5
    market = ["cn"]
    schedule = "daily"

    def is_available(self) -> bool:
        """检查是否有保存的 session"""
        return XHS_SESSION_FILE.exists()

    def collect(self) -> list[Signal]:
        """采集小红书财经相关笔记"""
        if not self.is_available():
            return []

        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            return []

        all_signals = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(storage_state=str(XHS_SESSION_FILE))
            page = context.new_page()

            for keyword in SEARCH_KEYWORDS[:2]:
                signals = self._search_keyword(page, keyword)
                all_signals.extend(signals)
                time.sleep(2)  # 请求间隔

            context.close()
            browser.close()

        return all_signals

    def _search_keyword(self, page, keyword: str) -> list[Signal]:
        """搜索某个关键词的笔记，并获取正文内容"""
        signals = []
        try:
            url = f"https://www.xiaohongshu.com/search_result?keyword={keyword}&source=web_search_result_notes&type=51&sort=time_descending"
            page.goto(url, wait_until="networkidle", timeout=20000)
            time.sleep(3)

            # 精确选择器：section.note-item
            cards = page.query_selector_all("section.note-item")

            for card in cards[:10]:  # 限制10条（需逐个点击获取正文）
                sig = self._parse_card_with_content(page, card, keyword)
                if sig:
                    signals.append(sig)
                time.sleep(1)  # 点击间隔避免限频
        except Exception:
            pass
        return signals

    def _parse_card_with_content(self, page, card, keyword: str) -> Optional[Signal]:
        """解析笔记卡片 + 点击获取正文"""
        try:
            # 标题
            title_el = card.query_selector(".footer .title span")
            title = title_el.inner_text().strip() if title_el else ""
            if not title or len(title) < 3:
                return None

            # 笔记 ID
            link_el = card.query_selector("a[href*='/explore/'], a[href*='/search_result/']")
            href = link_el.get_attribute("href") if link_el else ""
            note_id = ""
            if "/explore/" in href:
                note_id = href.split("/explore/")[1].split("?")[0]
            elif "/search_result/" in href:
                note_id = href.split("/search_result/")[1].split("?")[0]

            if not note_id:
                return None

            # 作者
            author_el = card.query_selector(".author .name")
            author = author_el.inner_text().strip() if author_el else ""

            # 点赞数
            like_el = card.query_selector(".card-bottom-wrapper span.count, .like-wrapper .count")
            like_text = like_el.inner_text().strip() if like_el else "0"
            heat = self._parse_count(like_text)

            # 点击获取正文
            content = self._get_note_content(page, card)

            return Signal(
                id=f"xhs:{note_id}",
                source=self.name,
                source_type=self.source_type,
                source_layer=self.source_layer,
                credibility=self.credibility,
                market="cn",
                title=f"{title} (@{author})" if author else title,
                content=content,
                published_at=datetime.now(),
                sentiment_score=None,
                sentiment_label=None,
                symbols=[],
                heat=heat,
                url=f"https://www.xiaohongshu.com/explore/{note_id}",
            )
        except Exception:
            return None

    def _get_note_content(self, page, card) -> Optional[str]:
        """点击笔记卡片，从弹窗获取正文"""
        try:
            cover = card.query_selector("a.cover")
            if not cover:
                return None

            cover.click()
            time.sleep(2)

            # 从弹窗获取正文
            desc_el = page.query_selector("#detail-desc")
            content = desc_el.inner_text().strip() if desc_el else None

            # 关闭弹窗（按 Esc 或点击遮罩）
            page.keyboard.press("Escape")
            time.sleep(0.5)

            if content and len(content) > 10:
                return content[:1000]  # 限制长度
            return None
        except Exception:
            # 确保弹窗关闭
            try:
                page.keyboard.press("Escape")
            except Exception:
                pass
            return None

    def _parse_count(self, text: str) -> int:
        """解析 '1.2万' 这种格式"""
        text = text.strip()
        if not text or text == "赞":
            return 0
        if "万" in text:
            return int(float(text.replace("万", "")) * 10000)
        try:
            return int(text)
        except ValueError:
            return 0


def login():
    """
    扫码登录小红书。
    
    运行此函数会弹出浏览器窗口，显示小红书登录二维码。
    扫码后 session 自动保存到本地。
    """
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("请先安装 playwright: pip install playwright && python -m playwright install chromium")
        return False

    SESSION_DIR.mkdir(parents=True, exist_ok=True)

    print("正在打开小红书登录页面...")
    print("请用小红书 APP 扫描二维码登录")
    print()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)  # 有头模式，用户可以看到二维码
        context = browser.new_context()
        page = context.new_page()

        page.goto("https://www.xiaohongshu.com", wait_until="networkidle")

        # 等待用户扫码登录（检测登录成功的标志）
        print("等待扫码登录... (最长等待 120 秒)")
        try:
            # 登录成功后会出现用户头像或首页内容
            page.wait_for_selector('[data-v-a264b01a], .user-info, .side-bar .user', timeout=120000)
            print("\n✓ 登录成功！")
        except Exception:
            # 也可能是 URL 变化
            time.sleep(5)
            if "xiaohongshu.com" in page.url and "/login" not in page.url:
                print("\n✓ 登录成功！")
            else:
                print("\n✗ 登录超时，请重试")
                browser.close()
                return False

        # 保存 session
        context.storage_state(path=str(XHS_SESSION_FILE))
        print(f"Session 已保存到: {XHS_SESSION_FILE}")

        browser.close()

    return True


if __name__ == "__main__":
    login()
