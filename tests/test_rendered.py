import sys
import unittest
from unittest.mock import Mock, patch

from crawlers import jingrace, rendered


CARD = """<div class="competition-card">
<h3 class="card-title">测试英语竞赛</h3>
<div class="schedule-item"><span class="schedule-label">报名</span>
<span class="schedule-value">全国报名截止：2026年9月7日20:00</span></div>
<div class="schedule-item"><span class="schedule-label">比赛</span>
<span class="schedule-value">初赛：2027年2月29日</span></div>
<a class="btn-primary" href="/contest">查看</a></div>"""


class RenderedSources(unittest.TestCase):
    def test_static_first(self):
        with patch.object(jingrace, "retry_get", return_value=Mock(text=CARD)), \
             patch.object(jingrace, "render_cards") as render:
            row, = jingrace.crawl_jingrace()
        render.assert_not_called()
        self.assertEqual(row["timeline"]["registrationDeadline"], "2026-09-07")
        self.assertIsNone(row["timeline"]["competitionDate"])
        self.assertEqual(row["officialUrl"], "https://www.jingrace.com/contest")

    def test_empty_static_and_incomplete_dates(self):
        card = CARD.replace("2026年9月7日", "9月7日").replace("2027", "2028")
        with patch.object(jingrace, "retry_get", return_value=Mock(text="<main/>")), \
             patch.object(jingrace, "render_cards", return_value=card):
            row, = jingrace.crawl_jingrace()
        self.assertIsNone(row["timeline"]["registrationDeadline"])
        self.assertEqual(row["timeline"]["competitionDate"], "2028-02-29")

    def test_hot_list_has_no_implicit_dates_or_pagination(self):
        item = """<div class="item"><a class="item-hit" href="/vse/test"></a>
        <div class="title-text">示例竞赛</div><div class="desc">创办于2024年5月1日</div></div>"""
        with patch.object(rendered, "render_cards", return_value=item * 2) as render:
            self.assertEqual(rendered.crawl_saikr_rendered(0), [])
            row, = rendered.crawl_saikr_rendered()
        render.assert_called_once()
        self.assertEqual(row["officialUrl"], "https://www.saikr.com/vse/test")
        self.assertFalse(any(row["timeline"].values()))

    def test_missing_browser_and_non_links(self):
        with patch.dict(sys.modules, {"playwright.sync_api": None}):
            self.assertEqual(rendered.crawl_saikr_rendered(), [])
        for href in ("javascript:void(0)", "#", "", "https://[broken"):
            self.assertFalse(rendered.public_link(jingrace.URL, href))
