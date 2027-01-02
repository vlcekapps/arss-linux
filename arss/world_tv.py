"""International television stations and on-demand Open-EPG XMLTV schedules."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
import gzip
from io import BytesIO
import json
from pathlib import Path
import threading
from typing import NamedTuple
import xml.etree.ElementTree as ET
import zlib

from .guide import (
    GuideDataSource, GuideHttpClient, GuideMedium, GuideNetworkException,
    GuideParseException, GuideProgramEntry, GuideStation,
)
from .search import normalize_search_text
from .storage import StorageWriteError, atomic_write

# CZ uses the existing shared catalogue and providers, including legacy IDs.
COUNTRIES = json.loads(
    (Path(__file__).parent / "data" / "world_tv.json").read_text(encoding="utf-8")
)
MAX_DOWNLOAD = 64 * 1024 * 1024
MAX_XML = 384 * 1024 * 1024  # The US feed alone exceeds 270 MiB uncompressed.
MAX_CACHE = 8 * 1024 * 1024
MAX_PROGRAMMES = 10_000
# Match the guide's year range, leaving room for local UTC offsets.
EARLIEST = int(datetime(1900, 1, 1, tzinfo=timezone.utc).timestamp())
LATEST = int(datetime(2201, 1, 1, tzinfo=timezone.utc).timestamp())


def country_choices(language: str) -> list[tuple[str, str]]:
    def sort_key(item: tuple[str, str]) -> str:
        name = item[1].casefold()
        if language == "cs":
            # In Czech, Ch sorts after H and Š after S.
            name = name.replace("ch", "hzz").replace("š", "szz")
        return normalize_search_text(name)

    return sorted(((code, data[language]) for code, data in COUNTRIES.items()), key=sort_key)


def selected_country(saved: object, language: str) -> str:
    if isinstance(saved, str) and saved in COUNTRIES:
        return saved
    return "CZ" if language == "cs" else "GB"


def world_stations(country: str) -> list[GuideStation]:
    stations = []
    for channel, name in COUNTRIES[country]["channels"].items():
        aliases = [channel.rsplit(".", 1)[0]]
        if name.startswith(("BBC One", "BBC Two")):
            number = "1" if name.startswith("BBC One") else "2"
            aliases.extend((f"BBC {number}", f"BBC{number}"))
        stations.append(GuideStation(
            f"open-epg:{country}:{channel}", name, GuideMedium.TELEVISION,
            aliases=tuple(aliases),
        ))
    return stations


class _Programme(NamedTuple):
    start: int
    end: int
    title: str
    description: str

    def overlaps(self, day: date) -> bool:
        # Use the same computer-local clock as both UI views, including DST.
        return (
            datetime.fromtimestamp(self.start).date() <= day
            <= datetime.fromtimestamp(self.end - 1).date()
        )


_Schedule = dict[str, list[_Programme]]


class _XmltvTarget:
    """Streaming XML target. Never build a tree for the thousands of other channels."""

    def __init__(self, channels: set[str]) -> None:
        self.schedule: _Schedule = {key: [] for key in channels}
        self.depth = 0
        self.programme: dict[str, str] | None = None
        self.text = ""
        self.count = 0
        self.size = 0

    def doctype(self, *_args: str) -> None:
        raise GuideParseException("XMLTV must not contain a DTD or entities.")

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        self.depth += 1
        if self.depth > 32 or (self.depth == 1 and tag != "tv"):
            raise GuideParseException("Invalid XMLTV structure.")
        if self.depth == 2 and tag == "programme" and attrs.get("channel") in self.schedule:
            self.programme = {key: attrs.get(key, "") for key in ("channel", "start", "stop")}
        if self.depth == 3 and self.programme is not None:
            self.text = ""

    def data(self, text: str) -> None:
        if self.programme is not None and self.depth == 3 and len(self.text) < 8192:
            self.text += text[:8192 - len(self.text)]

    def end(self, tag: str) -> None:
        if self.programme is not None:
            if self.depth == 3 and tag in {"title", "desc"}:
                self.programme.setdefault(tag, " ".join(self.text.split()))
            if self.depth == 2:
                self._add(self.programme)
                self.programme = None
        self.depth -= 1

    def _add(self, values: dict[str, str]) -> None:
        title = values.get("title", "")[:512]
        try:
            start, end = (
                int(datetime.strptime(values[field], "%Y%m%d%H%M%S %z").timestamp())
                for field in ("start", "stop")
            )
        except (KeyError, ValueError, OverflowError, OSError):
            return
        if not title or not EARLIEST <= start < end <= LATEST:
            return
        description = values.get("desc", "")
        self.count += 1
        self.size += len(title) + len(description)
        if self.count > MAX_PROGRAMMES or self.size > MAX_CACHE:
            raise GuideParseException("Too much selected XMLTV data.")
        self.schedule[values["channel"]].append(_Programme(start, end, title, description))

    def close(self) -> _Schedule:
        if not self.count:
            raise GuideParseException("No matching XMLTV programmes.")
        return {key: sorted(set(rows)) for key, rows in self.schedule.items()}


def parse_xmltv(
    payload: bytes, channels: set[str], cancelled: Callable[[], bool] = lambda: False,
) -> _Schedule:
    parser = ET.XMLParser(target=_XmltvTarget(channels))
    total = 0
    try:
        with gzip.GzipFile(fileobj=BytesIO(payload)) as stream:
            while chunk := stream.read(65536):
                if cancelled():
                    raise GuideNetworkException("The guide request was cancelled.")
                total += len(chunk)
                if total > MAX_XML:
                    raise GuideParseException("XMLTV file is too large.")
                parser.feed(chunk)
        return parser.close()
    except (gzip.BadGzipFile, EOFError, zlib.error, ET.ParseError, LookupError, ValueError) as error:
        raise GuideParseException("Invalid compressed XMLTV guide.") from error


def _read_cache(path: Path, channels: set[str]) -> tuple[date, _Schedule] | None:
    try:
        with path.open("rb") as stream:
            payload = stream.read(MAX_CACHE + 1)
        if len(payload) > MAX_CACHE:
            return None
        saved = json.loads(payload)
        if saved["version"] != 1 or set(saved["channels"]) != channels:
            return None
        schedule: _Schedule = {}
        count = 0
        for key in channels:
            rows: list[_Programme] = []
            for start, end, title, description in saved["channels"][key]:
                count += 1
                if (
                    count > MAX_PROGRAMMES
                    or type(start) is not int or type(end) is not int
                    or not EARLIEST <= start < end <= LATEST
                    or not isinstance(title, str) or not title.strip() or len(title) > 512
                    or not isinstance(description, str) or len(description) > 8192
                ):
                    return None
                rows.append(_Programme(start, end, title, description))
            schedule[key] = rows
        if count:
            return date.fromisoformat(saved["day"]), schedule
    except (OSError, KeyError, TypeError, ValueError, RecursionError):
        pass
    return None


class WorldGuide:
    """Download only the selected country, once per day across station changes."""

    def __init__(self, cache_dir: Path, client: GuideDataSource | None = None) -> None:
        self.cache_dir = cache_dir
        self.client = client or GuideHttpClient(maximum_response_bytes=MAX_DOWNLOAD)
        self._closed = threading.Event()
        self._locks = {code: threading.Lock() for code in COUNTRIES}
        self._memory: dict[str, tuple[date, _Schedule]] = {}

    def close(self) -> None:
        self._closed.set()
        if isinstance(self.client, GuideHttpClient):
            self.client.close()

    def load_program(self, station: GuideStation, day: date) -> list[GuideProgramEntry]:
        # Only the bundled catalogue determines paths, hosts and channel IDs.
        prefix, country, channel = station.id.split(":", 2)
        data = COUNTRIES.get(country, {})
        if prefix != "open-epg" or channel not in data.get("channels", {}):
            raise ValueError("Unknown international TV station.")
        with self._locks[country]:
            if self._closed.is_set():
                raise GuideNetworkException("The guide request was cancelled.")
            rows = self._load(country, channel, day)
        return [
            GuideProgramEntry(
                f"{station.id}:{row.start}", row.start * 1000, row.end * 1000,
                row.title, row.description, local_time=True,
            )
            for row in rows if row.overlaps(day)
        ]

    def _load(self, country: str, channel: str, day: date) -> list[_Programme]:
        today = date.today()
        path = self.cache_dir / f"{country}.json"
        data = COUNTRIES[country]
        channels = set(data["channels"])
        cached = self._memory.get(country) or _read_cache(path, channels)
        if cached and cached[0] == today:
            self._memory[country] = cached
            return cached[1][channel]
        try:
            url = f"https://www.open-epg.com/files/{data['file']}.xml.gz"
            payload = self.client.get(url, "application/gzip, application/octet-stream")
            schedule = parse_xmltv(payload, channels, self._closed.is_set)
        except OSError:
            if not self._closed.is_set() and cached and any(
                row.overlaps(day) for row in cached[1][channel]
            ):
                return cached[1][channel]
            raise
        # A partial daily feed should not erase a station still covered by
        # yesterday's download. Do not mix old and new times for the same show.
        if cached and cached[0] == today - timedelta(days=1):
            for key, previous in cached[1].items():
                if not schedule[key] and any(row.overlaps(today) for row in previous):
                    schedule[key] = previous
        self._memory[country] = today, schedule
        encoded = json.dumps(
            {"version": 1, "day": today.isoformat(), "channels": schedule},
            ensure_ascii=False, separators=(",", ":"),
        ).encode("utf-8")
        if len(encoded) <= MAX_CACHE:
            try:
                atomic_write(path, encoded)
            except StorageWriteError:
                pass  # The in-memory copy still prevents repeat downloads.
        return schedule[channel]
