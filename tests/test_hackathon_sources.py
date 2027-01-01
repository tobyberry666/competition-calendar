import json
import unittest
from datetime import date
from unittest.mock import Mock, patch

from crawlers import dorahacks, hackalist


TODAY = date(2027, 1, 1)
CALENDAR = "https://www.mlh.com/seasons/2027/events/"
EVENT = {
    "name": "Hack & Learn", "websiteUrl": "https://hack.example.org/",
    "startsAt": "2027-01-08T21:30:00Z", "endsAt": "2027-01-09T23:30:00Z",
    "location": "Montreal, Quebec", "status": "pending",
}


def mlh_page(events):
    data = {"props": {"upcomingEvents": events, "pastEvents": [EVENT]}}
    return '<script type="application/json" data-page="app">' + json.dumps(data) + '</script>'


def card(name="Cannes 2027", slug="cannes2027", dates="April 14 16", kind="IRL Hackathon"):
    return (f'<a href="/events/{slug}"><div>{dates}</div><h2>{name}</h2>'
            f'<span>{kind}</span></a>')


class HackathonSources(unittest.TestCase):
    def test_mlh_filters_broken_rows_and_uses_current_season(self):
        events = [None, {}, dict(EVENT, startsAt="invalid"),
                  dict(EVENT, status="cancelled"), dict(EVENT, name=""),
                  dict(EVENT, endsAt="2026-01-01T21:30:00Z"),
                  dict(EVENT, startsAt="2026-01-08", endsAt="2026-02-01"),
                  EVENT, EVENT]
        row, = hackalist.parse_mlh(mlh_page(events), CALENDAR, TODAY)
        self.assertEqual(row["name"], EVENT["name"])
        self.assertEqual(row["source"], "MLH")
        self.assertEqual(row["timeline"]["competitionDate"], "2027-01-08")
        self.assertIsNone(row["timeline"]["resultDate"])
        self.assertIsNone(row["timeline"]["registrationDeadline"])
        self.assertEqual(row["fallbackUrl"], CALENDAR + "#:~:text=Hack%20%26%20Learn")

    def test_mlh_rejects_invalid_website_urls(self):
        urls = ["javascript:alert(1)", "https://127.0.0.1/", "https://[", None,
                "https://user@example.org", "https://test.example.org:bad", "https://a.local"]
        events = [dict(EVENT, websiteUrl=url) for url in urls]
        self.assertEqual(hackalist.parse_mlh(mlh_page(events), CALENDAR, TODAY), [])

    def test_mlh_missing_data_and_unexpected_redirect(self):
        with self.assertRaises(ValueError):
            hackalist.parse_mlh("<html></html>", CALENDAR, TODAY)
        with self.assertRaises(ValueError):
            hackalist.parse_mlh(mlh_page({}), CALENDAR, TODAY)
        with patch.object(hackalist, "retry_get", return_value=Mock(url="https://example.org/events")):
            with self.assertRaises(ValueError):
                hackalist.crawl_mlh()

    def test_ethglobal_filters_conferences_past_and_invalid_events(self):
        html = "".join([card(kind="Conference"), card(name="Old 2026"),
                        card(slug="../escape"), card(dates="Feb 30 31"),
                        card(dates="Apr 18 16"), card(name="Unknown date"),
                        card(), card()])
        row, = dorahacks.parse_ethglobal(html, TODAY)
        self.assertEqual(row["officialUrl"], "https://ethglobal.com/events/cannes2027")
        self.assertEqual(row["source"], "ETHGlobal")
        self.assertEqual(row["fallbackUrl"], "https://ethglobal.com/events#:~:text=Cannes%202027")
        self.assertEqual(row["timeline"]["competitionDate"], "2027-04-14")
        self.assertIsNone(row["timeline"]["registrationDeadline"])

    def test_ongoing_event_remains_until_last_day(self):
        row, = dorahacks.parse_ethglobal(card(), date(2027, 4, 16))
        self.assertEqual(row["status"], "进行中")
        self.assertEqual(dorahacks.parse_ethglobal(card(), date(2027, 4, 17)), [])
