"""ユースケースのテスト."""
from __future__ import annotations

import pytest

from youtube_obs.domain import (
    InvalidVideoIdError,
    LiveStreamNotFoundError,
    LiveStreamOfflineError,
    YouTubeLiveStream,
)
from youtube_obs.usecases import ResolveStreamUrlUseCase


class DummyFetcher:
    def __init__(self, stream: YouTubeLiveStream) -> None:
        self._stream = stream
        self.called_with: list[str] = []

    def fetch(self, video_id: str) -> YouTubeLiveStream:
        self.called_with.append(video_id)
        return self._stream


def test_execute_returns_stream_with_normalized_id() -> None:
    stream = YouTubeLiveStream(
        video_id="abcdefghijk",
        title="テスト",
        stream_url="https://example.com/hls.m3u8",
        is_live=True,
    )
    fetcher = DummyFetcher(stream)
    usecase = ResolveStreamUrlUseCase(fetcher)

    result = usecase.execute("https://www.youtube.com/watch?v=abcdefghijk")

    assert result.stream == stream
    assert fetcher.called_with == ["abcdefghijk"]


def test_execute_raises_when_stream_missing_url() -> None:
    stream = YouTubeLiveStream(
        video_id="abcdefghijk",
        title="テスト",
        stream_url="",
        is_live=True,
    )
    fetcher = DummyFetcher(stream)
    usecase = ResolveStreamUrlUseCase(fetcher)

    with pytest.raises(LiveStreamNotFoundError):
        usecase.execute("abcdefghijk")


def test_execute_raises_when_offline() -> None:
    stream = YouTubeLiveStream(
        video_id="abcdefghijk",
        title="テスト",
        stream_url="https://example.com/hls.m3u8",
        is_live=False,
    )
    fetcher = DummyFetcher(stream)
    usecase = ResolveStreamUrlUseCase(fetcher)

    with pytest.raises(LiveStreamOfflineError):
        usecase.execute("abcdefghijk")


def test_execute_raises_for_invalid_identifier() -> None:
    stream = YouTubeLiveStream(
        video_id="abcdefghijk",
        title="テスト",
        stream_url="https://example.com/hls.m3u8",
        is_live=True,
    )
    fetcher = DummyFetcher(stream)
    usecase = ResolveStreamUrlUseCase(fetcher)

    with pytest.raises(InvalidVideoIdError):
        usecase.execute("invalid!!")
