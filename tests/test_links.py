import unittest
from unittest.mock import MagicMock, patch

import requests
from crawlers import merge_and_dedupe, get_whitelist_competitions, url_validator as links
from crawlers.link_catalog import LINKS, CORRECTIONS
from crawlers.official_site_crawler import crawl_official_deadlines
from crawlers.seed_data import make_id


def event(url, name="示例赛事", **other):
    return dict(id=make_id(name), name=name, officialUrl=url, **other)


class LinkChecks(unittest.TestCase):
    def test_reference_only_does_not_supply_a_national_deadline(self):
        medical = next(r for r in get_whitelist_competitions() if r["whitelistRank"] == 70)
        with patch("crawlers.official_site_crawler.retry_get") as fetch:
            crawl_official_deadlines([medical])
            fetch.assert_not_called()
        with patch.object(links, "probe", return_value="ok"):
            links.validate_and_discover_urls([medical])
        self.assertEqual(medical["linkKind"], "reference")
        self.assertIsNone(medical["timeline"]["registrationDeadline"])
        self.assertIn("njucm.edu.cn", medical["officialUrl"])

    def test_unrelated_search_results_cannot_become_an_official_website(self):
        self.assertIsNone(links.search_official_url("某校全国大学生化工设计竞赛选拔"))
        self.assertTrue(all(item.reference or item.official for item in LINKS.values()))

    def test_restricted_link_is_not_assumed_dead_and_has_no_false_success(self):
        original = "https://example.org/contest"
        with patch.object(links, "probe", return_value="http-403"):
            rows, stats = links.validate_and_discover_urls([event(original)])
        self.assertEqual(rows[0]["officialUrl"], original)
        self.assertEqual(rows[0]["linkStatus"], "http-403")
        self.assertEqual(stats["failed"], 1)

    def test_calendar_fallback_checks_shared_page_once(self):
        calendar = "https://example.org/events"
        rows = [event("https://example.org/" + x, name=x,
                      fallbackUrl=calendar + "#:~:text=" + x) for x in ("a", "b")]
        with patch.object(links, "probe", side_effect=lambda u: "ok" if u == calendar else "http-404") as get, \
                patch.object(links.time, "sleep"):
            rows, stats = links.validate_and_discover_urls(rows)
        self.assertEqual(get.call_count, 3)
        self.assertEqual(stats, dict(total=2, fixed=2, ok=0, failed=0))
        self.assertEqual(rows[1]["officialUrl"], calendar + "#:~:text=b")
        self.assertEqual(rows[1]["linkKind"], "calendar")
        self.assertEqual(rows[1]["primaryStatus"], "http-404")

    def test_do_not_switch_to_a_broken_fallback(self):
        row = event("https://example.org/", fallbackUrl="https://fallback.org/")
        with patch.object(links, "probe", return_value="tls"):
            _, stats = links.validate_and_discover_urls([row])
        self.assertEqual(row["officialUrl"], "https://example.org/")
        self.assertEqual(stats["failed"], 1)

    def test_corrected_whitelist_retains_bookmark_ids(self):
        base = get_whitelist_competitions()
        for old, new in CORRECTIONS.items():
            target = next(r for r in base if r["name"] == new)
            duplicate = event("https://example.org/", name=new)
            row, = merge_and_dedupe([[target], [duplicate]])
            self.assertEqual(row["id"], make_id(old))
            self.assertIn(make_id(new), row["alternateIds"])

    def test_bad_responses_and_restricted_redirects(self):
        response = MagicMock(status_code=200, is_redirect=False)
        response.__enter__.return_value = response
        with patch.object(links, "_public", return_value=True), \
                patch.object(links.requests, "get", return_value=response) as get:
            for body, expected in [(b"", "empty"), (b"<title>404 Not Found</title>", "interstitial"),
                                   (b"<title>Competition</title>", "ok")]:
                response.iter_content.return_value = iter([body])
                self.assertEqual(links.probe("https://example.org"), expected)
            get.side_effect = requests.exceptions.SSLError()
            self.assertEqual(links.probe("https://example.org"), "tls")
        response.is_redirect = True
        response.headers = {"Location": "https://127.0.0.1/"}
        with patch.object(links, "_public", side_effect=[True, False]), \
                patch.object(links.requests, "get", return_value=response) as get:
            self.assertEqual(links.probe("https://example.org"), "restricted")
            get.assert_called_once()

    def test_malformed_url_cannot_abort_whole_batch(self):
        with patch.object(links, "probe", return_value="ok"):
            rows, stats = links.validate_and_discover_urls([
                event("https://["), event("https://example.org/", name="正常")])
        self.assertFalse(rows[0]["officialUrl"])
        self.assertEqual(stats["ok"], 1)

    def test_devpost_reference_is_scoped_to_the_same_round(self):
        url = "https://learn-specs.devpost.com/"
        current = event(url, source="Devpost", timeline={"submissionDeadline": "2027-01-25"})
        later = event(url, source="Devpost", timeline={"submissionDeadline": "2027-03-25"})
        with patch.object(links, "probe", side_effect=lambda u: "http-403" if u == url else "ok"):
            links.validate_and_discover_urls([current, later])
        self.assertEqual(current["originalUrl"], url)
        self.assertEqual(current["linkKind"], "reference")
        self.assertEqual(later["officialUrl"], url)
        self.assertEqual(later["linkStatus"], "http-403")

    def test_second_reference_only_requested_when_needed(self):
        name = "全国职业院校技能大赛"
        entry = LINKS[name]
        for index, expected in enumerate([entry.official, entry.reference, entry.alternate]):
            row = event(entry.official, name)
            with patch.object(links, "probe", side_effect=lambda u: "ok" if u == expected else "http-403") as get:
                links.validate_and_discover_urls([row])
            self.assertEqual(row["officialUrl"], expected)
            self.assertEqual(get.call_count, index + 1)

    def test_browser_restricted_site_keeps_original_and_checked_reference(self):
        name = "全国大学生机器人大赛-RoboTac"
        entry = LINKS[name]
        row = event(entry.official, name)
        with patch.object(links, "probe", return_value="ok"):
            _, stats = links.validate_and_discover_urls([row])
        self.assertEqual(row["originalUrl"], entry.official)
        self.assertEqual(row["officialUrl"], entry.reference)
        self.assertEqual(row["linkKind"], "reference")
        self.assertEqual(stats["fixed"], 1)

    def test_restricted_browser_and_unreachable_first_reference(self):
        name = "全国大学生机器人大赛-RoboTac"
        entry = LINKS[name]
        row = event(entry.official, name)
        with patch.object(links, "probe", side_effect=lambda u: "dns" if u == entry.reference else "ok"):
            links.validate_and_discover_urls([row])
        self.assertEqual(row["originalUrl"], entry.official)
        self.assertEqual(row["officialUrl"], entry.alternate)
        self.assertTrue(entry.alternate.startswith("https://"))
