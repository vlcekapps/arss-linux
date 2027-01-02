from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
import gzip
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from arss.guide import (
    GuideMedium, GuideNetworkException, GuideParseException, station_matches_search,
)
from arss.world_tv import (
    COUNTRIES, WorldGuide, country_choices, parse_xmltv, selected_country, world_stations,
)


def xmltv(*programmes: str) -> bytes:
    return gzip.compress(("<tv>" + "".join(programmes) + "</tv>").encode())


def programme(channel: str, start: str, stop: str, title: str = "News") -> str:
    return (
        f'<programme start="{start}" stop="{stop}" channel="{channel}">'
        f'<title>{title}</title><desc>Arts &amp; culture</desc></programme>'
    )


def stamp(instant: datetime) -> str:
    return instant.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S %z")


class WorldTVTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cache = Path(directory.name)
        self.client = Mock()
        self.guide = WorldGuide(self.cache, self.client)
        self.one, self.two = world_stations("GB")[:2]
        midnight = datetime(2027, 1, 2)
        self.day = midnight.date()
        times = [stamp(midnight + timedelta(hours=h)) for h in (-2, -1, 0, 1, 2, 24, 25)]
        prev, before, start, first, second, end, after = times
        self.client.get.return_value = xmltv(
            programme("BBCOne.uk", first, second, "Evening"),
            programme("BBCTwo.uk", start, first, "Other station"),
            programme("BBCOne.uk", before, first, "Across midnight"),
            programme("BBCOne.uk", prev, start),
            programme("BBCOne.uk", end, after),
            programme("BBCOne.uk", first, second, "Evening"),
            programme("BBCOne.uk", "invalid", "invalid"),
            programme("BBCOne.uk", second, first),
            programme("BBCOne.uk", second, end, "  "),
            programme("Ignored.uk", start, first),
        )

    def test_country_defaults_and_explicit_choice_across_languages(self) -> None:
        self.assertEqual("CZ", selected_country(None, "cs"))
        self.assertEqual("GB", selected_country(None, "en"))
        self.assertEqual("CZ", selected_country("CZ", "en"))
        self.assertEqual("NL", selected_country("NL", "cs"))
        self.assertEqual("CZ", selected_country(["GB"], "cs"))
        self.assertEqual("GB", selected_country("../", "en"))
        for language in ("cs", "en"):
            choices = country_choices(language)
            self.assertEqual(27, len(set(name for _, name in choices)))
            self.assertEqual(set(COUNTRIES), {code for code, _ in choices})

    def test_catalogue_ids_and_search(self) -> None:
        self.assertTrue({"CZ", "GB", "US", "DE", "FR", "TR", "NL"} <= COUNTRIES.keys())
        ids = set()
        for code, data in COUNTRIES.items():
            if code == "CZ":
                continue
            self.assertRegex(code, "^[A-Z]{2}$")
            self.assertRegex(data["file"], "^[a-z]+$")
            stations = world_stations(code)
            self.assertEqual(10, len(set(s.name for s in stations)), code)
            self.assertTrue(all(s.medium is GuideMedium.TELEVISION for s in stations))
            ids.update(s.id for s in stations)
        self.assertEqual(260, len(ids))
        self.assertTrue(station_matches_search("bbc1", self.one))
        self.assertTrue(station_matches_search("bbc 2", self.two))
        self.assertFalse(station_matches_search("bbc 2", self.one))
        self.assertTrue(any(station_matches_search("cnn turk", s) for s in world_stations("TR")))

    def test_concurrent_stations_local_midnight_and_restart_share_one_request(self) -> None:
        with ThreadPoolExecutor(max_workers=2) as pool:
            one, two = pool.map(lambda s: self.guide.load_program(s, self.day), [self.one, self.two])
        self.assertEqual(["Across midnight", "Evening"], [row.title for row in one])
        self.assertEqual(["Other station"], [row.title for row in two])
        self.assertEqual("Arts & culture", one[0].description)
        self.assertTrue(one[0].local_time)
        self.assertEqual(23, datetime.fromtimestamp(one[0].start_millis / 1000).hour)
        self.assertIsNone(one[0].program_url)
        self.assertEqual([], self.guide.load_program(self.one, self.day + timedelta(days=4)))
        restarted = WorldGuide(self.cache, self.client)
        self.assertEqual(one, restarted.load_program(self.one, self.day))
        self.client.get.assert_called_once_with(
            "https://www.open-epg.com/files/unitedkingdom.xml.gz",
            "application/gzip, application/octet-stream",
        )
        self.assertNotIn("Ignored.uk", (self.cache / "GB.json").read_text())

    def test_cache_damage_and_expiry_with_offline_fallback_only_for_covered_days(self) -> None:
        path = self.cache / "GB.json"
        path.write_text("{")
        expected = self.guide.load_program(self.two, self.day)
        data = json.loads(path.read_text())
        data["day"] = (date.today() - timedelta(days=1)).isoformat()
        path.write_text(json.dumps(data))
        self.client.get.side_effect = GuideNetworkException("offline")
        restarted = WorldGuide(self.cache, self.client)
        self.assertEqual(expected, restarted.load_program(self.two, self.day))
        self.assertEqual(2, self.client.get.call_count)
        with self.assertRaises(GuideNetworkException):
            restarted.load_program(self.two, self.day - timedelta(days=7))

    def test_partial_refresh_keeps_a_missing_station_with_valid_programmes(self) -> None:
        self.guide.load_program(self.one, self.day)
        path = self.cache / "GB.json"
        data = json.loads(path.read_text())
        data["day"] = (self.day - timedelta(days=1)).isoformat()
        path.write_text(json.dumps(data))
        self.client.get.return_value = xmltv(
            programme("BBCOne.uk", "20270102120000 +0000", "20270102130000 +0000")
        )
        restarted = WorldGuide(self.cache, self.client)
        with patch("arss.world_tv.date", wraps=date) as clock:
            clock.today.return_value = self.day
            rows = restarted.load_program(self.two, self.day)
        self.assertEqual(["Other station"], [row.title for row in rows])
        self.assertEqual(2, self.client.get.call_count)
        self.assertEqual("News", json.loads(path.read_text())["channels"]["BBCOne.uk"][0][2])

    def test_slow_download_does_not_block_another_country(self) -> None:
        self.guide.load_program(self.one, self.day)
        started = threading.Event()
        finish = threading.Event()

        def wait_for_download(*_args):
            started.set()
            finish.wait(5)
            return xmltv(programme("DasErste.de", "20270102000000 +0000", "20270103000000 +0000"))

        self.client.get.side_effect = wait_for_download
        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self.guide.load_program, world_stations("DE")[0], self.day)
            try:
                self.assertTrue(started.wait(2))
                second = pool.submit(self.guide.load_program, self.two, self.day)
                self.assertEqual("Other station", second.result(timeout=2)[0].title)
            finally:
                finish.set()
            self.assertTrue(first.result())

    def test_cancellation_and_unknown_stations_cannot_trigger_requests(self) -> None:
        for bad in ("open-epg:../file:BBCOne.uk", "open-epg:GB:unknown", "x:GB:BBCOne.uk"):
            with self.assertRaises(ValueError):
                self.guide.load_program(replace(self.one, id=bad), self.day)
        self.guide.close()
        with self.assertRaises(GuideNetworkException):
            self.guide.load_program(self.one, self.day)
        self.client.get.assert_not_called()

    def test_explicit_offset_and_clock_change(self) -> None:
        schedule = parse_xmltv(xmltv(
            programme("id", "20261025023000 +0200", "20261025023000 +0100", "Zprávy"),
        ), {"id"})
        row, = schedule["id"]
        self.assertEqual(3600, row.end - row.start)
        self.assertEqual("Zprávy", row.title)

    def test_rejects_bad_gzip_unsafe_xml_excessive_data_and_cancellation(self) -> None:
        valid = self.client.get.return_value
        for data in (
            b"not gzip", valid[:-4], gzip.compress(b"<tv>"),
            gzip.compress(b"<!DOCTYPE tv>" + gzip.decompress(valid)),
            gzip.compress(b'<!DOCTYPE tv [<!ENTITY x "a">]>' + gzip.decompress(valid)),
            xmltv("<x>" * 40 + "</x>" * 40), xmltv(),
        ):
            with self.assertRaises(GuideParseException):
                parse_xmltv(data, {"BBCOne.uk"})
        with patch("arss.world_tv.MAX_XML", 100), self.assertRaises(GuideParseException):
            parse_xmltv(valid, {"BBCOne.uk"})
        with self.assertRaises(GuideNetworkException):
            parse_xmltv(valid, {"BBCOne.uk"}, lambda: True)


if __name__ == "__main__":
    unittest.main()
