"""YouTubeDLFetcherのテスト."""
from __future__ import annotations

import pytest

from youtube_obs.domain import LiveStreamNotFoundError
from youtube_obs.infrastructure import YouTubeDLFetcher


class DummyDownloader:
    def __init__(self, info) -> None:
        self.info = info
        self.called_with: list[str] = []

    def extract_info(self, url: str, download: bool) -> dict:
        self.called_with.append(url)
        return self.info


class DummyFactory:
    def __init__(self, info) -> None:
        self.info = info

    def __call__(self, options):
        del options
        return DummyDownloader(self.info)


def test_fetch_returns_stream_with_best_hls() -> None:
    info = {
        "title": "ライブ配信",
        "is_live": True,
        "formats": [
            {"url": "https://example.com/mpd", "protocol": "http_dash_segments", "tbr": 1000},
            {"url": "https://example.com/hls_low", "protocol": "m3u8_native", "tbr": 500},
            {"url": "https://example.com/hls_high", "protocol": "m3u8_native", "tbr": 1500},
        ],
    }
    fetcher = YouTubeDLFetcher(downloader_factory=DummyFactory(info))

    stream = fetcher.fetch("abcdefghijk")

    assert stream.stream_url == "https://example.com/hls_high"
    assert stream.title == "ライブ配信"
    assert stream.is_live is True


def test_fetch_raises_when_formats_missing() -> None:
    info = {"title": "ライブ配信", "is_live": True, "formats": []}
    fetcher = YouTubeDLFetcher(downloader_factory=DummyFactory(info))

    with pytest.raises(LiveStreamNotFoundError):
        fetcher.fetch("abcdefghijk")
