from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import unittest
from urllib.parse import quote_plus

from arss.guide import (
    GuideDate,
    GuideHttpClient,
    GuideMedium,
    GuideNetworkException,
    GuideParseException,
    GuideRepository,
    GuideStation,
    GuideTime,
    canonical_station_id,
    guide_contract,
    order_guide_stations,
    parse_centrum_program,
    parse_centrum_stations,
    parse_ct_program,
    parse_ct_web_program,
    parse_rozhlas_program,
    parse_rozhlas_stations,
    parse_sms_program,
    station_has_provider,
    station_matches_search,
)


FIXTURES = Path(__file__).parent / "fixtures" / "guide"


def fixture(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


def instant(value: str) -> int:
    return int(datetime.fromisoformat(value).timestamp() * 1000)


# Linux station IDs, names and request keys to preserve when switching to the shared catalog.
EXPECTED_TELEVISION_STATIONS = (
    ('centrum:1', 'ČT1'),
    ('centrum:2', 'ČT2'),
    ('centrum:24', 'ČT24'),
    ('centrum:18', 'ČT sport'),
    ('centrum:357', 'ČT :D'),
    ('centrum:358', 'ČT art'),
    ('centrum:3', 'Nova'),
    ('centrum:78', 'Nova Cinema'),
    ('centrum:558', 'Nova Action'),
    ('centrum:560', 'Nova Fun'),
    ('centrum:559', 'Nova Krimi'),
    ('sms:Nova Lady', 'Nova Lady'),
    ('centrum:17', 'Nova Sport 1'),
    ('centrum:465', 'Nova Sport 2'),
    ('sms:Nova Sport 3', 'Nova Sport 3'),
    ('sms:Nova Sport 4', 'Nova Sport 4'),
    ('sms:Nova Sport 5', 'Nova Sport 5'),
    ('sms:Nova Sport 6', 'Nova Sport 6'),
    ('centrum:4', 'Prima'),
    ('centrum:92', 'Prima Cool'),
    ('centrum:474', 'Prima MAX'),
    ('centrum:608', 'Prima Krimi'),
    ('centrum:226', 'Prima Love'),
    ('centrum:556', 'Prima PLUS'),
    ('sms:Prima Show', 'Prima Show'),
    ('sms:Prima sport', 'Prima Sport'),
    ('sms:Prima Star', 'Prima Star'),
    ('centrum:333', 'Prima ZOOM'),
    ('centrum:818', 'CNN Prima News'),
    ('centrum:89', 'Barrandov'),
    ('sms:Barrandov Krimi', 'Barrandov Krimi'),
    ('sms:Barrandov Kino', 'Kino Barrandov'),
    ('centrum:5', 'HBO'),
    ('centrum:6', 'HBO 2'),
    ('sms:HBO3', 'HBO 3'),
    ('centrum:7', 'Cinemax'),
    ('centrum:112', 'Cinemax 2'),
    ('centrum:11', 'Animal Planet'),
    ('centrum:12', 'Discovery Channel'),
    ('centrum:16', 'Eurosport'),
    ('centrum:25', 'Eurosport 2'),
    ('sms:Oneplay Sport 1', 'Oneplay Sport 1'),
    ('sms:Oneplay Sport 2', 'Oneplay Sport 2'),
    ('sms:Oneplay Sport 3', 'Oneplay Sport 3'),
    ('sms:Oneplay Sport 4', 'Oneplay Sport 4'),
    ('sms:Oneplay Sport MD1', 'Oneplay Sport MD1'),
    ('sms:Oneplay Sport MD2', 'Oneplay Sport MD2'),
    ('sms:Oneplay Sport MD3', 'Oneplay Sport MD3'),
    ('sms:Oneplay Sport MD4', 'Oneplay Sport MD4'),
    ('sms:Oneplay Sport MD5', 'Oneplay Sport MD5'),
    ('sms:Oneplay Sport MD6', 'Oneplay Sport MD6'),
    ('sms:Oneplay Sport MD7', 'Oneplay Sport MD7'),
    ('sms:Oneplay Sport MD8', 'Oneplay Sport MD8'),
    ('sms:Oneplay Sport MD9', 'Oneplay Sport MD9'),
    ('sms:Oneplay Sport MD10', 'Oneplay Sport MD10'),
    ('centrum:181', 'Jednotka'),
    ('centrum:180', 'Dvojka'),
    ('centrum:183', 'Markíza'),
    ('sms:Markíza International', 'Markíza International'),
    ('centrum:182', 'TV Doma'),
    ('centrum:185', 'JOJ'),
    ('centrum:184', 'JOJ+'),
    ('sms:JOJ Cinema', 'JOJ Cinema'),
    ('sms:JOJ Family', 'JOJ Family'),
    ('sms:Jojko', 'Jojko'),
    ('centrum:68', 'TA3'),
    ('centrum:394', 'AMC'),
    ('centrum:9', 'AXN'),
    ('centrum:369', 'AXN Black'),
    ('centrum:370', 'AXN White'),
    ('centrum:108', 'Baby TV'),
    ('centrum:97', 'BBC World News'),
    ('centrum:73', 'Boomerang'),
    ('centrum:110', 'C Music TV'),
    ('sms:Canal+ Sport', 'Canal+ Sport'),
    ('sms:Canal+ Sport 2', 'Canal+ Sport 2'),
    ('sms:Canal+ Sport 3', 'Canal+ Sport 3'),
    ('sms:Canal+ Sport 4', 'Canal+ Sport 4'),
    ('sms:Canal+ Sport 5', 'Canal+ Sport 5'),
    ('sms:Canal+ Sport 6', 'Canal+ Sport 6'),
    ('sms:Canal+ Sport 7', 'Canal+ Sport 7'),
    ('sms:Canal+ Sport 8', 'Canal+ Sport 8'),
    ('centrum:55', 'Cartoon+TCM'),
    ('centrum:152', 'CNBC Europe'),
    ('centrum:23', 'CNN'),
    ('centrum:15', 'CS Film'),
    ('sms:CS History', 'CS History'),
    ('sms:CS Horror', 'CS Horror'),
    ('centrum:31', 'Disney Channel'),
    ('centrum:117', 'Euronews'),
    ('centrum:85', 'Extreme Sports'),
    ('centrum:63', 'Film+'),
    ('centrum:64', 'Filmbox'),
    ('centrum:65', 'Filmbox Stars'),
    ('sms:France24', 'France 24'),
    ('centrum:125', 'History Channel'),
    ('centrum:72', 'Hustler'),
    ('centrum:77', 'JimJam'),
    ('centrum:127', 'Leo TV'),
    ('centrum:67', 'Mezzo'),
    ('centrum:20', 'MTV'),
    ('centrum:132', 'Music Box'),
    ('centrum:21', 'National Geographic'),
    ('centrum:82', 'National Geographic Wild'),
    ('centrum:19', 'Óčko'),
    ('sms:Seznam.cz TV', 'Seznam TV'),
    ('centrum:10', 'Spektrum'),
    ('centrum:30', 'Spektrum Home'),
    ('centrum:61', 'Sport1'),
    ('centrum:93', 'Sport2'),
    ('sms:TLC', 'TLC'),
    ('centrum:105', 'Travel Channel'),
    ('centrum:75', 'TV Noe'),
    ('centrum:29', 'TV Paprika'),
    ('centrum:141', 'TV5 Monde'),
    ('centrum:13', 'Viasat Explorer'),
    ('centrum:14', 'Viasat History'),
)

EXPECTED_RADIO_STATIONS = (
    ('rozhlas:radiozurnal', 'Radiožurnál'),
    ('rozhlas:dvojka', 'Dvojka'),
    ('rozhlas:vltava', 'Vltava'),
    ('rozhlas:plus', 'Plus'),
    ('rozhlas:radiozurnal-sport', 'Radiožurnál Sport'),
    ('rozhlas:radiowave', 'Radio Wave'),
    ('rozhlas:radiojunior', 'Rádio Junior'),
    ('rozhlas:d-dur', 'D-dur'),
    ('rozhlas:jazz', 'Jazz'),
    ('rozhlas:pohoda', 'Český rozhlas Pohoda'),
    ('rozhlas:cro7', 'Radio Prague International'),
    ('rozhlas:brno', 'Brno'),
    ('rozhlas:cb', 'České Budějovice'),
    ('rozhlas:hradec', 'Hradec Králové'),
    ('rozhlas:kv', 'Karlovy Vary'),
    ('rozhlas:liberec', 'Liberec'),
    ('rozhlas:olomouc', 'Olomouc'),
    ('rozhlas:ostrava', 'Ostrava'),
    ('rozhlas:pardubice', 'Pardubice'),
    ('rozhlas:plzen', 'Plzeň'),
    ('rozhlas:regina', 'Rádio Praha'),
    ('rozhlas:strednicechy', 'Střední Čechy'),
    ('rozhlas:sever', 'Sever'),
    ('rozhlas:vysocina', 'Vysočina'),
    ('rozhlas:zlin', 'Zlín'),
    ('sms:SRO1 - Slovensko', 'SRO1 - Slovensko'),
    ('sms:SRO2 - Regina Stred', 'SRO2 - Regina Stred'),
    ('sms:SRO2 - Regina Východ', 'SRO2 - Regina Východ'),
    ('sms:SRO2 - Regina Západ', 'SRO2 - Regina Západ'),
    ('sms:SRO3 - Devín', 'SRO3 - Devín'),
    ('sms:SRO4 - Radio FM', 'SRO4 - Radio FM'),
    ('sms:SRO5 - Patria', 'SRO5 - Patria'),
    ('sms:SRO6 - Slovakia International', 'SRO6 - Slovakia International'),
    ('sms:SRO8 - Litera', 'SRO8 - Litera'),
    ('sms:BBC Czech', 'BBC Czech'),
    ('sms:BBC Radio', 'BBC Radio'),
    ('sms:Classic FM', 'Classic FM'),
    ('sms:Country Radio', 'Country Radio'),
    ('sms:Dance Radio', 'Dance Radio'),
    ('sms:Evropa 2', 'Evropa 2'),
    ('sms:Fajn radio', 'Fajn radio'),
    ('sms:Frekvence 1', 'Frekvence 1'),
    ('sms:Impuls', 'Impuls'),
    ('sms:Kiss 98', 'Kiss 98'),
    ('sms:Kiss Morava', 'Kiss Morava'),
    ('sms:Radio 1', 'Radio 1'),
    ('sms:Radio7', 'Radio7'),
    ('sms:Radio Beat', 'Radio Beat'),
    ('sms:Rádio Blaník', 'Rádio Blaník'),
    ('sms:Radio Čas', 'Radio Čas'),
    ('sms:Radio Proglas', 'Radio Proglas'),
    ('sms:Europa 2', 'Europa 2'),
    ('sms:Fun rádio', 'Fun rádio'),
    ('sms:Rádio Melody', 'Rádio Melody'),
    ('sms:Lumen', 'Lumen'),
    ('sms:Rádio ROCK', 'Rádio ROCK'),
    ('sms:Radio Expres', 'Radio Expres'),
    ('sms:Radio Junior (sk)', 'Radio Junior (sk)'),
    ('sms:Rádio Liptov', 'Rádio Liptov'),
    ('sms:Rádio SiTy', 'Rádio SiTy'),
    ('sms:Rádio VIVA', 'Rádio VIVA'),
    ('sms:Rádio Vlna', 'Rádio Vlna'),
    ('sms:Radio WOW', 'Radio WOW'),
)
EXPECTED_TELEVISION_SMS_NAMES = {
    station_id.removeprefix("centrum:"): name
    for station_id, name in EXPECTED_TELEVISION_STATIONS
    if station_id.startswith("centrum:")
    and station_id.removeprefix("centrum:") not in {"12", "55", "73"}
} | {
    "6": "HBO2",
    "13": "Viasat Explore",
    "16": "Eurosport 1",
    "21": "National Geographic HD",
    "23": "CNN International",
    "29": "Paprika",
    "64": "Filmbox+ one",
    "65": "Filmbox+ hits",
    "72": "Hustler TV",
    "75": "Noe",
    "77": "Jim Jam",
    "127": "Leo",
    "141": "TV5MONDE",
    "182": "Doma",
    "184": "JOJ Plus",
    "226": "Prima LOVE",
    "556": "Prima SK",
}

EXPECTED_RADIO_SMS_NAMES = {
    "radiozurnal": "ČRo Radiožurnál",
    "dvojka": "ČRo Dvojka",
    "vltava": "ČRo Vltava",
    "plus": "ČRo Plus",
    "radiozurnal-sport": "Radiožurnál Sport",
    "radiowave": "ČRo Radio Wave",
    "radiojunior": "ČRo Rádio Junior",
    "d-dur": "ČRo D-dur",
    "jazz": "ČRo Jazz",
    "pohoda": "ČRo Pohoda",
    "cro7": "ČRo Radio Praha",
    "brno": "ČRo Brno",
    "cb": "ČRo České Budějovice",
    "hradec": "ČRo Hradec Králové",
    "kv": "ČRo Karlovy Vary",
    "liberec": "ČRo Liberec",
    "olomouc": "ČRo Olomouc",
    "ostrava": "ČRo Ostrava",
    "pardubice": "ČRo Pardubice",
    "plzen": "ČRo Plzeň",
    "regina": "ČRo Regina DAB Praha",
    "strednicechy": "ČRo Region",
    "sever": "ČRo Sever",
    "vysocina": "ČRo Vysočina",
    "zlin": "ČRo Zlín",
}


class GuideParserTests(unittest.TestCase):
    def test_models_and_prague_time_are_strict_and_host_independent(self) -> None:
        with self.assertRaises(ValueError):
            GuideDate(2026, 2, 29)
        self.assertEqual(GuideDate(2024, 2, 29), GuideDate(2024, 2, 29))
        self.assertEqual(
            GuideDate(2026, 1, 2),
            GuideTime.date_at(instant("2026-01-01T23:30:00+00:00")),
        )
        self.assertEqual(
            "2026-07-02 00:30 +0200",
            GuideTime.format_instant(
                instant("2026-07-01T22:30:00+00:00"), "%Y-%m-%d %H:%M %z"
            ),
        )

    def test_centrum_catalog_and_program(self) -> None:
        stations = parse_centrum_stations(fixture("centrum_channels.json"))
        self.assertEqual(["centrum:1", "centrum:3"], [station.id for station in stations])
        entries = parse_centrum_program(fixture("centrum_program.json"), "3")
        self.assertEqual(2, len(entries))
        self.assertEqual("centrum:3:9001", entries[0].id)
        self.assertEqual(instant("2026-07-22T18:00:00+00:00"), entries[0].start_millis)
        self.assertEqual(instant("2026-07-22T18:30:00+00:00"), entries[0].end_millis)
        self.assertEqual("Film & zábava", entries[1].title)
        self.assertFalse(entries[0].audio_description_known)

    def test_rozhlas_catalog_program_links_and_offsets(self) -> None:
        stations = parse_rozhlas_stations(fixture("rozhlas_stations.json"))
        self.assertEqual(
            ["rozhlas:radiozurnal", "rozhlas:dvojka"],
            [station.id for station in stations],
        )
        entries = parse_rozhlas_program(fixture("rozhlas_program.json"), "radiozurnal")
        self.assertEqual(2, len(entries))
        self.assertEqual(instant("2026-07-21T22:00:00+00:00"), entries[0].start_millis)
        self.assertEqual("https://radiozurnal.rozhlas.cz/zpravy", entries[0].program_url)
        self.assertIsNone(entries[0].archive_url)
        self.assertEqual(
            "https://api.mujrozhlas.cz/show-redirect/5997743",
            entries[1].archive_url,
        )

    def test_sms_windows_1250_and_midnight_rollover(self) -> None:
        entries = parse_sms_program(
            fixture("sms_program.html"), GuideDate(2026, 7, 22), "Test"
        )
        self.assertEqual(2, len(entries))
        self.assertEqual("Noční pořad", entries[0].title)
        self.assertEqual("První & zajímavý popis", entries[0].description)
        self.assertEqual("sms:2140925363", entries[0].id)
        self.assertEqual(instant("2026-07-22T21:50:00+00:00"), entries[0].start_millis)
        self.assertEqual(instant("2026-07-22T22:15:00+00:00"), entries[1].start_millis)
        self.assertEqual(entries[1].start_millis, entries[0].end_millis)

    def test_ct_xml_dates_durations_links_audio_description_and_security(self) -> None:
        entries = parse_ct_program(
            fixture("ct_program.xml"), GuideDate(2026, 7, 22), "ct1"
        )
        self.assertEqual(2, len(entries))
        self.assertEqual("Noční dokument (2/4) – První část", entries[0].title)
        self.assertEqual(instant("2026-07-22T21:50:00+00:00"), entries[0].start_millis)
        self.assertEqual(entries[0].start_millis + 25 * 60_000 + 30_000, entries[0].end_millis)
        self.assertTrue(entries[0].audio_description)
        self.assertTrue(entries[0].audio_description_known)
        self.assertFalse(entries[1].audio_description)
        self.assertTrue(entries[1].audio_description_known)
        self.assertEqual(
            "https://www.ceskatelevize.cz/porady/100/prvni/",
            entries[0].program_url,
        )
        with self.assertRaises(GuideParseException):
            parse_ct_program(
                b'<!DOCTYPE x [<!ENTITY e SYSTEM "file:///secret">]><program>&e;</program>',
                GuideDate(2026, 7, 22),
                "ct1",
            )

    def test_ct_web_all_channels_rollover_durations_and_ad(self) -> None:
        schedules = parse_ct_web_program(
            fixture("ct_web_program.html"), GuideDate(2026, 7, 22)
        )
        self.assertEqual(["ct1", "ct2", "ct24", "ct4", "ct5", "ct6"], list(schedules))
        self.assertEqual(3, len(schedules["ct1"]))
        first = schedules["ct1"][0]
        self.assertEqual("Noční dokument (2/4) – První část", first.title)
        self.assertEqual("První & zajímavý popis pořadu.", first.description)
        self.assertTrue(first.audio_description)
        self.assertTrue(all(entry.audio_description_known for values in schedules.values() for entry in values))
        self.assertEqual(first.start_millis + 25 * 60_000, first.end_millis)
        self.assertEqual(instant("2026-07-22T23:00:00+00:00"), schedules["ct1"][2].start_millis)
        self.assertEqual("Večerníček", schedules["ct5"][0].title)

    def test_ct_web_current_programmes_stay_on_their_own_channels(self) -> None:
        schedules = parse_ct_web_program(
            fixture("ct_web_current.html"), GuideDate(2027, 1, 1)
        )
        self.assertEqual(
            [
                "O štěstí a kráse",
                "Princezna ze mlejna 2",
                "O zakletém králi a odvážném Martinovi",
            ],
            [entry.title for entry in schedules["ct1"]],
        )
        before, film, after = schedules["ct1"]
        self.assertEqual("Pohádka před filmem.", before.description)
        self.assertEqual(instant("2027-01-01T14:15:00+01:00"), film.start_millis)
        self.assertEqual(instant("2027-01-01T16:07:00+01:00"), film.end_millis)
        self.assertEqual(instant("2027-01-01T16:10:00+01:00"), after.start_millis)
        self.assertEqual("Česká filmová pohádka.", film.description)
        self.assertTrue(film.audio_description)
        previous, current = schedules["ct2"]
        self.assertEqual("Dokument", current.title)
        self.assertEqual(instant("2027-01-01T14:45:00+01:00"), current.start_millis)
        self.assertEqual(instant("2027-01-01T15:12:00+01:00"), current.end_millis)
        # The previous programme's advertised duration runs two minutes over.
        self.assertEqual(current.start_millis, previous.end_millis)

    def test_ct_web_current_time_range_crosses_midnight(self) -> None:
        html = b"""
        <ul class="programmeBlock programmeBlockChannel24">
          <li class="programme">
            <span class="currentlyRunningTime">23:55 &ndash; 00:20</span>
            <a class="progTitle">News</a>
          </li>
        </ul>
        """
        entries = parse_ct_web_program(html, GuideDate(2026, 12, 31))["ct24"]
        self.assertEqual(1, len(entries))
        self.assertEqual(instant("2027-01-01T00:20:00+01:00"), entries[0].end_millis)


class GuideRepositoryTests(unittest.TestCase):
    def setUp(self) -> None:
        GuideRepository.clear_process_cache_for_tests()

    def tearDown(self) -> None:
        GuideRepository.clear_process_cache_for_tests()

    def test_stable_catalog_and_live_merge(self) -> None:
        repository = GuideRepository(_FakeSource(lambda _url, _accept: b""))
        television = repository.fallback_stations(GuideMedium.TELEVISION)
        radio = repository.fallback_stations(GuideMedium.RADIO)
        expected_ids = [
            station.id
            for station in guide_contract().stations
            if station.medium == "television"
        ]
        self.assertEqual(expected_ids, [station.id for station in television])
        self.assertEqual(
            [
                (f"tv.nova-sport-{number}", f"Nova Sport {number}")
                for number in range(3, 7)
            ],
            [
                (station.id, station.name)
                for station in television
                if station.id in {f"tv.nova-sport-{number}" for number in range(3, 7)}
            ],
        )
        self.assertTrue(
            any(station.id == "radio.radiozurnal" for station in radio)
        )
        self.assertEqual(
            guide_contract().station_by_id["tv.ct-sport"].aliases,
            next(
                station.aliases
                for station in television
                if station.id == "tv.ct-sport"
            ),
        )
        self.assertEqual(
            "radio.frekvence-1",
            canonical_station_id("sms:Frekvence 1"),
        )
        self.assertTrue(
            station_has_provider(
                GuideStation("tv.ct1", "ČT1", GuideMedium.TELEVISION),
                "ct",
            )
        )
        self.assertTrue(
            station_has_provider(
                GuideStation("centrum:1", "ČT1", GuideMedium.TELEVISION),
                "ct",
            )
        )

        merged = GuideRepository(
            _FakeSource(lambda _url, _accept: fixture("centrum_channels.json"))
        ).refresh_stations(GuideMedium.TELEVISION)
        self.assertEqual(expected_ids, [station.id for station in merged])

    def test_radio_sort_uses_contract_order_and_places_unknowns_last(self) -> None:
        known = {
            station.id: station
            for station in GuideRepository(
                _FakeSource(lambda _url, _accept: b"")
            ).fallback_stations(GuideMedium.RADIO)
        }
        unknown_z = GuideStation("future:z", "Žurnál Z", GuideMedium.RADIO)
        unknown_a = GuideStation("future:a", "Alpha", GuideMedium.RADIO)
        scrambled = [
            unknown_z,
            known["radio.dvojka"],
            GuideStation("tv.ct1", "ČT1", GuideMedium.TELEVISION),
            unknown_a,
            known["radio.radiozurnal"],
        ]

        self.assertEqual(
            [
                known["radio.radiozurnal"],
                known["radio.dvojka"],
                unknown_a,
                unknown_z,
            ],
            order_guide_stations(scrambled, GuideMedium.RADIO),
        )
        live = GuideRepository(
            _FakeSource(
                lambda _url, _accept: json.dumps(
                    {
                        "data": [
                            {"id": "dvojka", "name": "Provider Dvojka"},
                            {"id": "radiozurnal", "name": "Provider Radiožurnál"},
                        ]
                    }
                ).encode("utf-8")
            )
        ).refresh_stations(GuideMedium.RADIO)
        self.assertEqual(
            ["radio.radiozurnal", "radio.dvojka"],
            [station.id for station in live[:2]],
        )

    def test_station_search_uses_contract_aliases_and_exact_term_semantics(self) -> None:
        station = next(
            station
            for station in GuideRepository(
                _FakeSource(lambda _url, _accept: b"")
            ).fallback_stations(GuideMedium.TELEVISION)
            if station.id == "tv.ct-sport"
        )
        self.assertTrue(station_matches_search("ct4 spo", station))
        self.assertTrue(station_matches_search("T SPORT", station))
        self.assertFalse(station_matches_search("por xyz", station))

    def test_television_sort_keeps_station_names_attached_to_ids(self) -> None:
        ct = GuideStation("centrum:1", "Živé ČT1", GuideMedium.TELEVISION)
        nova_sport = GuideStation(
            "centrum:465",
            "Živá Nova Sport 2",
            GuideMedium.TELEVISION,
        )
        nova_sport_6 = GuideStation(
            "sms:Nova Sport 6",
            "Živá Nova Sport 6",
            GuideMedium.TELEVISION,
        )
        nova_2 = GuideStation(
            "future:nova-2",
            "Nova 2",
            GuideMedium.TELEVISION,
        )
        nova_10 = GuideStation(
            "future:nova-10",
            "Nova 10",
            GuideMedium.TELEVISION,
        )
        prima = GuideStation(
            "centrum:4",
            "Živá Prima",
            GuideMedium.TELEVISION,
        )
        prima_show = GuideStation(
            "future:prima-show",
            "Prima Show",
            GuideMedium.TELEVISION,
        )
        unknown = GuideStation(
            "future:alpha",
            "Alpha",
            GuideMedium.TELEVISION,
        )
        scrambled = [
            unknown,
            nova_10,
            prima_show,
            nova_sport,
            nova_sport_6,
            nova_2,
            prima,
            ct,
        ]

        ordered = order_guide_stations(
            scrambled,
            GuideMedium.TELEVISION,
        )

        expected = [
            ct,
            nova_sport,
            nova_sport_6,
            nova_2,
            nova_10,
            prima,
            prima_show,
            unknown,
        ]
        self.assertEqual(expected, ordered)
        for expected_station, actual_station in zip(
            expected,
            ordered,
            strict=True,
        ):
            self.assertIs(expected_station, actual_station)

    def test_public_ct_page_is_secondary_and_cached_across_instances(self) -> None:
        def response(url: str, _accept: str) -> bytes:
            if "/services-old/" in url:
                return b"<errors><error>rate limit</error></errors>"
            if "/tv-program/" in url:
                return fixture("ct_web_program.html")
            raise AssertionError(f"Unexpected request: {url}")

        source = _FakeSource(response)
        guide_date = GuideDate(2026, 7, 22)
        ct1 = GuideRepository(source).load_program(
            GuideStation("tv.ct1", "ČT1", GuideMedium.TELEVISION), guide_date
        )
        ct2 = GuideRepository(source).load_program(
            GuideStation("tv.ct2", "ČT2", GuideMedium.TELEVISION), guide_date
        )
        self.assertTrue(ct1 and ct2)
        self.assertEqual(1, sum("/tv-program/" in url for url in source.urls))
        self.assertEqual(1, sum("services-old" in url for url in source.urls))
        self.assertIn("services-old", source.urls[0])

    def test_official_ct_xml_is_preferred_before_the_web_fallback(self) -> None:
        def response(url: str, _accept: str) -> bytes:
            if "/services-old/" in url:
                return fixture("ct_program.xml")
            raise AssertionError(f"Unexpected fallback request: {url}")

        source = _FakeSource(response)
        entries = GuideRepository(source).load_program(
            GuideStation("tv.ct1", "ČT1", GuideMedium.TELEVISION),
            GuideDate(2026, 7, 22),
        )

        self.assertEqual(2, len(entries))
        self.assertTrue(entries[0].audio_description)
        self.assertEqual(1, sum("services-old" in url for url in source.urls))
        self.assertFalse(any("/tv-program/" in url for url in source.urls))

    def test_total_ct_fallback_throttles_xml_and_marks_ad_unknown(self) -> None:
        centrum = fixture("centrum_program.json").replace(b'"3":', b'"1":', 1)

        def response(url: str, _accept: str) -> bytes:
            if "/tv-program/" in url:
                return b"<html><body></body></html>"
            if "/services-old/" in url:
                return b"<errors><error>rate limit</error></errors>"
            if "tvprogram.centrum.cz/api/broadcasting" in url:
                return centrum
            raise AssertionError(url)

        source = _FakeSource(response)
        repository = GuideRepository(source)
        station = GuideStation("tv.ct1", "ČT1", GuideMedium.TELEVISION)
        first = repository.load_program(station, GuideDate(2026, 7, 22))
        second = repository.load_program(station, GuideDate(2026, 7, 22))
        self.assertTrue(first and second)
        self.assertTrue(all(not entry.audio_description_known for entry in first + second))
        self.assertEqual(1, sum("/services-old/" in url for url in source.urls))
        self.assertEqual(2, sum("api/broadcasting" in url for url in source.urls))

    def test_nova_sport_4_loads_the_requested_prague_day_without_sms(self) -> None:
        source = _FakeSource(lambda _url, _accept: fixture("seznam_schedule.json"))
        station = GuideStation("sms:Nova Sport 4", "Nova Sport 4", GuideMedium.TELEVISION)
        entries = GuideRepository(source).load_program(station, GuideDate(2027, 1, 1))
        self.assertEqual(
            ["https://tv.seznam.cz/api/schedule/631?timestamp_from=1798758000&timestamp_to=1798844400"],
            source.urls,
        )
        self.assertEqual(
            ["Overnight", "Burnley FC - Sheffield United", "Late match"],
            [entry.title for entry in entries],
        )
        match = entries[1]
        self.assertEqual(instant("2027-01-01T18:25:00+01:00"), match.start_millis)
        self.assertEqual(instant("2027-01-01T20:45:00+01:00"), match.end_millis)
        self.assertEqual("Přímý přenos z Anglie.", match.description)
        self.assertEqual(
            "https://tv.seznam.cz/clanek/tv-program-nova-sport-4-burnley-fc-sheffield-united-167670072",
            match.program_url,
        )
        self.assertEqual(instant("2027-01-02T01:00:00+01:00"), entries[-1].end_millis)

    def test_stable_sports_ids_and_old_sms_selections_use_the_same_schedule(self) -> None:
        channels = {
            "tv.nova-sport-3": 625,
            "tv.nova-sport-4": 631,
            "tv.nova-sport-5": 774,
            "tv.nova-sport-6": 780,
            "tv.oneplay-sport-1": 888,
            "tv.oneplay-sport-2": 894,
            "tv.oneplay-sport-3": 900,
            "tv.oneplay-sport-4": 906,
        }
        schedule = json.loads(fixture("seznam_schedule.json"))

        def response(url: str, _accept: str) -> bytes:
            self.assertIn("tv.seznam.cz", url)
            return json.dumps(schedule).encode()

        source = _FakeSource(response)
        repository = GuideRepository(source)
        stations = {
            station.id: station
            for station in repository.fallback_stations(GuideMedium.TELEVISION)
        }
        for station_id, channel in channels.items():
            station = stations[station_id]
            legacy = GuideStation(
                f"sms:{station.name}", station.name, GuideMedium.TELEVISION
            )
            self.assertEqual(station_id, canonical_station_id(legacy.id))
            schedule["_links"]["tv:channel"]["href"] = f"/channel/{channel}"
            for selection in (station, legacy):
                with self.subTest(station=selection.id):
                    source.urls.clear()
                    entries = repository.load_program(selection, GuideDate(2027, 1, 1))
                    self.assertEqual(f"seznam:{channel}:2", entries[0].id)
                    self.assertEqual(
                        [
                            f"https://tv.seznam.cz/api/schedule/{channel}"
                            "?timestamp_from=1798758000&timestamp_to=1798844400"
                        ],
                        source.urls,
                    )

    def test_sports_guide_respects_clock_changes_and_falls_back_on_failure(self) -> None:
        def response(url: str, _accept: str) -> bytes:
            if "tv.seznam.cz" in url:
                raise GuideNetworkException("offline")
            return fixture("sms_program.html")

        station = GuideStation("sms:Oneplay Sport 2", "Oneplay Sport 2", GuideMedium.TELEVISION)
        for date, start, end in (
            (GuideDate(2027, 3, 28), 1806188400, 1806271200),
            (GuideDate(2027, 10, 31), 1824933600, 1825023600),
        ):
            with self.subTest(date=date):
                source = _FakeSource(response)
                self.assertEqual(2, len(GuideRepository(source).load_program(station, date)))
                self.assertEqual(
                    [
                        f"https://tv.seznam.cz/api/schedule/894?timestamp_from={start}&timestamp_to={end}",
                        f"https://m.tv.sms.cz/?cas=0&den={date.iso()}&stanice=Oneplay+Sport+2",
                    ],
                    source.urls,
                )

    def test_sports_guide_does_not_show_another_channel(self) -> None:
        station = GuideStation("sms:Nova Sport 3", "Nova Sport 3", GuideMedium.TELEVISION)
        for data in (b"not json", b"{}", fixture("seznam_schedule.json")):
            source = _FakeSource(
                lambda url, _accept: data if "tv.seznam.cz" in url else fixture("sms_program.html")
            )
            result = GuideRepository(source).load_program(station, GuideDate(2027, 1, 1))
            self.assertEqual(2, len(source.urls))
            self.assertEqual("sms:2140925363", result[0].id)

    def test_non_ct_uses_centrum_and_radio_falls_back_to_encoded_sms(self) -> None:
        centrum_source = _FakeSource(
            lambda url, _accept: fixture("centrum_program.json")
            if "channels%5B%5D=3" in url
            else (_ for _ in ()).throw(AssertionError(url))
        )
        entries = GuideRepository(centrum_source).load_program(
            GuideStation("tv.nova", "Nova", GuideMedium.TELEVISION),
            GuideDate(2026, 7, 22),
        )
        self.assertEqual(2, len(entries))
        self.assertFalse(any("ceskatelevize" in url for url in centrum_source.urls))

        television_source = _FakeSource(
            lambda url, _accept: fixture("sms_program.html")
            if "m.tv.sms.cz" in url
            else (_ for _ in ()).throw(AssertionError(url))
        )
        television_entries = GuideRepository(television_source).load_program(
            GuideStation(
                "tv.oneplay-sport-md4",
                "Oneplay Sport MD4",
                GuideMedium.TELEVISION,
            ),
            GuideDate(2026, 7, 22),
        )
        self.assertEqual(2, len(television_entries))
        self.assertEqual(
            [
                "https://m.tv.sms.cz/?cas=0&den=2026-07-22"
                "&stanice=Oneplay+Sport+MD4"
            ],
            television_source.urls,
        )

        def radio_response(url: str, _accept: str) -> bytes:
            if "api.rozhlas.cz" in url:
                raise GuideNetworkException("offline")
            if "m.tv.sms.cz" in url:
                return fixture("sms_program.html")
            raise AssertionError(url)

        radio_source = _FakeSource(radio_response)
        radio_entries = GuideRepository(radio_source).load_program(
            GuideStation("radio.radiozurnal", "Radiožurnál", GuideMedium.RADIO),
            GuideDate(2026, 7, 22),
        )
        self.assertEqual(2, len(radio_entries))
        self.assertIn("stanice=%C8Ro+Radio%9Eurn%E1l", radio_source.urls[1])

    def test_linux_catalog_survives_migration_in_shared_order(self) -> None:
        repository = GuideRepository(_FakeSource(lambda _url, _accept: b""))
        for medium, catalog in (
            (GuideMedium.TELEVISION, EXPECTED_TELEVISION_STATIONS),
            (GuideMedium.RADIO, EXPECTED_RADIO_STATIONS),
        ):
            stations = repository.fallback_stations(medium)
            by_id = {station.id: station for station in stations}
            self.assertEqual(
                [s.id for s in guide_contract().stations if s.medium == medium.value],
                list(by_id),
            )
            self.assertEqual(len(by_id), len(stations))
            for station in stations:
                if sms := station.providers.get("sms"):
                    self.assertTrue(quote_plus(sms["name"], encoding="cp1250"))
            for legacy_id, display_name in catalog:
                with self.subTest(station=legacy_id):
                    station = by_id[canonical_station_id(legacy_id)]
                    self.assertIn(display_name, (station.name, *station.aliases))

    def test_renamed_radios_keep_saved_ids_and_searchable_names(self) -> None:
        for old, current, expected in (
            ("Jemne Melodie", "Rádio Melody", "radio.jemne-melodie"),
            ("Rádio Anténa Rock", "Rádio ROCK", "radio.radio-antena-rock"),
        ):
            with self.subTest(name=current):
                source = _FakeSource(lambda _url, _accept: fixture("sms_program.html"))
                repository = GuideRepository(source)
                station = next(
                    s for s in repository.fallback_stations(GuideMedium.RADIO)
                    if s.id == expected
                )
                self.assertEqual(expected, canonical_station_id(f"sms:{old}"))
                self.assertEqual(expected, canonical_station_id(f"sms:{current}"))
                self.assertEqual(current, station.name)
                self.assertTrue(station_matches_search(old, station))
                self.assertTrue(station_matches_search(current, station))
                repository.load_program(station, GuideDate(2026, 7, 22))
                self.assertEqual(
                    "https://m.tv.sms.cz/?cas=0&den=2026-07-22"
                    f"&stanice={quote_plus(current, encoding='cp1250')}",
                    source.urls[-1],
                )

    def test_every_television_sms_fallback_uses_exact_provider_key(self) -> None:
        guide_date = GuideDate(2026, 7, 22)
        television_names = {
            station_id.removeprefix("centrum:"): name
            for station_id, name in EXPECTED_TELEVISION_STATIONS
            if station_id.startswith("centrum:")
        }

        for channel, sms_name in EXPECTED_TELEVISION_SMS_NAMES.items():
            with self.subTest(channel=channel, sms_name=sms_name):
                GuideRepository.clear_process_cache_for_tests()

                def response(url: str, _accept: str) -> bytes:
                    if "/tv-program/" in url or "/services-old/" in url:
                        raise GuideNetworkException("offline")
                    if "api/broadcasting" in url:
                        return f'{{"{channel}":[]}}'.encode("ascii")
                    if "m.tv.sms.cz" in url:
                        return fixture("sms_program.html")
                    raise AssertionError(url)

                source = _FakeSource(response)
                entries = GuideRepository(source).load_program(
                    GuideStation(
                        f"centrum:{channel}",
                        television_names[channel],
                        GuideMedium.TELEVISION,
                    ),
                    guide_date,
                )
                expected_centrum_url = (
                    "https://tvprogram.centrum.cz/api/broadcasting/"
                    f"2026-07-22?channels%5B%5D={channel}"
                )
                expected_sms_url = (
                    "https://m.tv.sms.cz/?cas=0&den=2026-07-22"
                    f"&stanice={quote_plus(sms_name, encoding='cp1250')}"
                )
                self.assertEqual(2, len(entries))
                self.assertIn(expected_centrum_url, source.urls)
                self.assertEqual(expected_sms_url, source.urls[-1])

    def test_every_direct_sms_station_routes_its_persisted_key(self) -> None:
        guide_date = GuideDate(2026, 7, 22)
        sport_ids = {
            "Nova Sport 3": 625, "Nova Sport 4": 631,
            "Nova Sport 5": 774, "Nova Sport 6": 780,
            "Oneplay Sport 1": 888, "Oneplay Sport 2": 894,
            "Oneplay Sport 3": 900, "Oneplay Sport 4": 906,
        }

        def response(url: str, _accept: str) -> bytes:
            if "tv.seznam.cz" in url:
                raise GuideNetworkException("offline")
            if "m.tv.sms.cz" in url:
                return fixture("sms_program.html")
            raise AssertionError(url)

        catalogs = (
            (GuideMedium.TELEVISION, EXPECTED_TELEVISION_STATIONS),
            (GuideMedium.RADIO, EXPECTED_RADIO_STATIONS),
        )
        for medium, catalog in catalogs:
            for station_id, name in catalog:
                if not station_id.startswith("sms:"):
                    continue
                provider_key = station_id.removeprefix("sms:")
                with self.subTest(medium=medium, provider_key=provider_key):
                    source = _FakeSource(response)
                    entries = GuideRepository(source).load_program(
                        GuideStation(station_id, name, medium),
                        guide_date,
                    )
                    expected_url = (
                        "https://m.tv.sms.cz/?cas=0&den=2026-07-22"
                        f"&stanice={quote_plus(provider_key, encoding='cp1250')}"
                    )
                    self.assertEqual(2, len(entries))
                    expected = [expected_url]
                    if medium == GuideMedium.TELEVISION and provider_key in sport_ids:
                        expected.insert(
                            0,
                            f"https://tv.seznam.cz/api/schedule/{sport_ids[provider_key]}"
                            "?timestamp_from=1784671200&timestamp_to=1784757600",
                        )
                    self.assertEqual(expected, source.urls)

    def test_every_official_radio_station_uses_exact_sms_fallback(self) -> None:
        guide_date = GuideDate(2026, 7, 22)
        radio_names = {
            station_id.removeprefix("rozhlas:"): name
            for station_id, name in EXPECTED_RADIO_STATIONS
            if station_id.startswith("rozhlas:")
        }
        for station_id, sms_name in EXPECTED_RADIO_SMS_NAMES.items():
            with self.subTest(station_id=station_id, sms_name=sms_name):
                def response(url: str, _accept: str) -> bytes:
                    if "api.rozhlas.cz" in url:
                        raise GuideNetworkException("offline")
                    if "m.tv.sms.cz" in url:
                        return fixture("sms_program.html")
                    raise AssertionError(url)

                source = _FakeSource(response)
                entries = GuideRepository(source).load_program(
                    GuideStation(
                        f"rozhlas:{station_id}",
                        radio_names[station_id],
                        GuideMedium.RADIO,
                    ),
                    guide_date,
                )
                expected_urls = [
                    "https://api.rozhlas.cz/data/v2/schedule/day/"
                    f"2026/07/22/{station_id}.json",
                    "https://m.tv.sms.cz/?cas=0&den=2026-07-22"
                    f"&stanice={quote_plus(sms_name, encoding='cp1250')}",
                ]
                self.assertEqual(2, len(entries))
                self.assertEqual(expected_urls, source.urls)


    def test_empty_secondary_source_preserves_primary_failure(self) -> None:
        guide_date = GuideDate(2026, 7, 22)
        stations = (
            GuideStation(
                "centrum:3",
                "Nova",
                GuideMedium.TELEVISION,
            ),
            GuideStation(
                "rozhlas:radiozurnal",
                "Radiožurnál",
                GuideMedium.RADIO,
            ),
        )
        for station in stations:
            with self.subTest(station=station.id):
                def response(url: str, _accept: str) -> bytes:
                    if "m.tv.sms.cz" in url:
                        return b"<html><body></body></html>"
                    raise GuideNetworkException("primary offline")

                source = _FakeSource(response)
                with self.assertRaisesRegex(
                    GuideNetworkException,
                    "primary offline",
                ):
                    GuideRepository(source).load_program(station, guide_date)
                self.assertEqual(2, len(source.urls))
                self.assertIn("m.tv.sms.cz", source.urls[-1])

    def test_unsupported_provider_is_rejected_before_network(self) -> None:
        source = _FakeSource(lambda _url, _accept: b"")
        with self.assertRaises(ValueError):
            GuideRepository(source).load_program(
                GuideStation("other:1", "Other", GuideMedium.TELEVISION),
                GuideDate(2026, 7, 22),
            )
        self.assertEqual([], source.urls)


class GuideHttpClientTests(unittest.TestCase):
    def test_https_redirect_and_size_limit(self) -> None:
        first = _FakeResponse(302, b"", {"Location": "/final"})
        second = _FakeResponse(200, b"guide-data")
        session = _FakeSession([first, second])
        client = GuideHttpClient(session, maximum_response_bytes=20)
        self.assertEqual(b"guide-data", client.get("https://example.test/start", "text/plain"))
        self.assertEqual(
            ["https://example.test/start", "https://example.test/final"], session.urls
        )
        self.assertTrue(first.closed and second.closed)

        with self.assertRaises(GuideNetworkException):
            GuideHttpClient(_FakeSession([])).get("http://example.test/plain", "text/plain")
        with self.assertRaises(GuideNetworkException):
            GuideHttpClient(
                _FakeSession([_FakeResponse(302, b"", {"Location": "http://bad.test/"})])
            ).get("https://example.test/start", "text/plain")
        with self.assertRaises(GuideNetworkException):
            GuideHttpClient(
                _FakeSession([_FakeResponse(200, b"123456")]),
                maximum_response_bytes=5,
            ).get("https://example.test/data", "text/plain")

    def test_cancelled_client_rejects_new_requests(self) -> None:
        session = _FakeSession([])
        client = GuideHttpClient(session)
        client.cancel()
        with self.assertRaises(GuideNetworkException):
            client.get("https://example.test/data", "text/plain")
        self.assertEqual([], session.urls)


class _FakeSource:
    def __init__(self, response):
        self.response = response
        self.urls: list[str] = []

    def get(self, url: str, accept: str) -> bytes:
        self.urls.append(url)
        return self.response(url, accept)


class _FakeResponse:
    def __init__(self, status_code: int, body: bytes, headers=None) -> None:
        self.status_code = status_code
        self.body = body
        self.headers = headers or {}
        self.reason = "Test response"
        self.closed = False

    def iter_content(self, chunk_size: int = 8192):
        for start in range(0, len(self.body), chunk_size):
            yield self.body[start : start + chunk_size]

    def close(self) -> None:
        self.closed = True


class _FakeSession:
    def __init__(self, responses: list[_FakeResponse]) -> None:
        self.responses = list(responses)
        self.urls: list[str] = []

    def get(self, url: str, **_kwargs: object) -> _FakeResponse:
        self.urls.append(url)
        return self.responses.pop(0)


if __name__ == "__main__":
    unittest.main()
