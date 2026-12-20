import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch, Mock

import requests
import main
from crawlers import devpost, icpc, jingsai52, saikr, retry


class Sources(unittest.TestCase):
    def test_distinct_contests_and_equivalent_parentheses(self):
        rows = main.merge_and_dedupe([[{"name": name} for name in (
            "全国大学生数学建模竞赛", "美国大学生数学建模竞赛",
            "全国大学生生命科学竞赛(CULSC)", "全国大学生生命科学竞赛（CULSC）")]])
        self.assertEqual(len(rows), 3)

    def test_expired_seed_is_not_mixed_with_next_year(self):
        seed = dict(name="三创赛", timeline=dict(registrationDeadline="2000-01-01", competitionDate="2000-02-01"))
        live = dict(name="三创赛", timeline=dict(registrationDeadline="2099-01-01"))
        row, = main.merge_and_dedupe([[seed], [live]])
        self.assertEqual(row["timeline"]["registrationDeadline"], "2099-01-01")
        self.assertIsNone(row["timeline"]["competitionDate"])

    def test_all_dynamic_feeds_empty_prevents_publish(self):
        with ExitStack() as stack:
            for name in vars(main):
                if name.startswith('crawl_'):
                    stack.enter_context(patch.object(main, name, return_value=[]))
            write = stack.enter_context(patch.object(main, 'write_snapshot'))
            with self.assertRaisesRegex(RuntimeError, '全部动态'):
                main.main()
            write.assert_not_called()

    def test_partial_success_produces_matching_snapshots(self):
        import json
        with tempfile.TemporaryDirectory() as work, ExitStack() as stack:
            stack.enter_context(patch.object(main, "__file__", str(Path(work) / "main.py")))
            for name in vars(main):
                if name.startswith("crawl_"):
                    stack.enter_context(patch.object(main, name, return_value=[]))
            main.crawl_official_deadlines.side_effect = lambda rows: rows
            main.crawl_devpost.return_value = [
                {"id": "example", "name": "Example", "officialUrl": "https://example.devpost.com/"},
                {"id": "invalid", "name": "Missing link"}]
            stack.enter_context(patch.object(main, "validate_and_discover_urls",
                                             side_effect=lambda rows: (rows, dict(ok=1, failed=0, fixed=0))))
            main.main()
            snapshot = (Path(work) / "frontend/data.json").read_bytes()
            self.assertEqual(snapshot, (Path(work) / "data/competitions.json").read_bytes())
            data = json.loads(snapshot)
            self.assertEqual(sum(data["source_counts"].values()), 1)
            self.assertEqual(data["total"], len(data["competitions"]))
            self.assertTrue(any(row["id"] == "example" for row in data["competitions"]))

    def test_icpc_separate_stations_and_cross_year(self):
        index = Mock(text='<ul class="item-list"><a href="summary.htm">2026 ICPC Asia EC各区域赛情况汇总<span>[2026-08-05]</span></a></ul>')
        summary = Mock(content='''<table><tr><td>赛站</td></tr>
            <tr><td>武汉</td><td>10月31-11月01日</td><td>详情</td></tr>
            <tr><td>香港</td><td>2027年1月09日-10日</td><td>详情</td></tr></table>'''.encode())
        with patch.object(icpc, 'retry_get', side_effect=[index, summary]):
            rows = main.merge_and_dedupe([icpc.crawl_icpc_regional()])
        self.assertEqual([x['timeline']['competitionDate'] for x in rows], ['2026-10-31', '2027-01-09'])

    def test_devpost_ignores_bad_rows(self):
        resp = Mock()
        resp.json.return_value = {'hackathons': [None, dict(title='Example', url='https://example.devpost.com/',
            open_state='open', submission_period_dates='Dec 01, 2026 - Jan 25, 2027')]}
        with patch.object(devpost, 'retry_get', return_value=resp):
            row, = devpost.crawl_devpost()
        self.assertEqual(row['timeline']['submissionDeadline'], '2027-01-25')
        self.assertIsNone(row['timeline']['registrationDeadline'])

    def test_labeled_deadlines(self):
        self.assertEqual(jingsai52.deadlines("报名时间：2026年12月15日-2027年3月15日"),
                         {"registrationDeadline": "2027-03-15"})
        self.assertEqual(jingsai52.deadlines("征集截止日期：2027年2月28日"),
                         {"submissionDeadline": "2027-02-28"})
        for value in ["报名时间：即日起至12月31日", "报名截止日期：2027年1月",
                      "报名时间：2026年2月28日-3月10日", "报名截止：2027年2月29日"]:
            self.assertEqual(jingsai52.deadlines(value), {})

    def test_gbk(self):
        resp = requests.Response()
        resp._content = '<div class="xld"><dl class="bbda"><dt class="xs2_tit"><a href="article-1-1.html">测试比赛</a></dt></dl></div>'.encode('gbk')
        resp.encoding = 'gbk'
        with patch.object(jingsai52, 'retry_get', return_value=resp), patch('time.sleep'):
            row, = jingsai52.crawl_52jingsai()
        self.assertEqual(row['name'], '测试比赛')
        self.assertEqual(row['officialUrl'], 'https://www.52jingsai.com/article-1-1.html')

    def test_date(self):
        self.assertEqual(saikr.parse_date('2027-01-01 至 2027-01-11'), '2027-01-01')
        self.assertIsNone(saikr.parse_date('2027年2月29日'))

    def test_no_retry_404(self):
        resp = requests.Response()
        resp.status_code = 404
        with patch.object(requests, 'get', return_value=resp) as get:
            with self.assertRaises(requests.HTTPError):
                retry.retry_get('https://example.org/')
            get.assert_called_once()

    def test_failed_write_preserves_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'data.json'
            target.write_bytes(b'{}')
            with patch.object(Path, 'replace', side_effect=PermissionError), self.assertRaises(PermissionError):
                main.write_snapshot(target, {'new': True})
            self.assertEqual(target.read_bytes(), b'{}')
            self.assertEqual(list(Path(tmp).iterdir()), [target])
