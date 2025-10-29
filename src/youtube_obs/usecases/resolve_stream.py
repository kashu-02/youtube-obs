"""ライブ配信URLの解決ユースケース."""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..domain import (
    InvalidVideoIdError,
    LiveStreamFetcher,
    LiveStreamNotFoundError,
    LiveStreamOfflineError,
    YouTubeLiveStream,
)

_VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")
_URL_PATTERN = re.compile(
    r"(?:https?://)?(?:www\.)?(?:youtube\.com/(?:watch\?v=|live/)|youtu\.be/)(?P<id>[A-Za-z0-9_-]{11})"
)


@dataclass(frozen=True)
class ResolveStreamResult:
    """ユースケースの戻り値."""

    stream: YouTubeLiveStream


class ResolveStreamUrlUseCase:
    """動画URL/IDを受け取りOBSで利用可能なストリームURLを返すユースケース."""

    def __init__(self, fetcher: LiveStreamFetcher) -> None:
        self._fetcher = fetcher

    def execute(self, video_identifier: str) -> ResolveStreamResult:
        """ユースケースを実行する."""
        video_id = self._normalize_video_identifier(video_identifier)
        stream = self._fetcher.fetch(video_id)
        if not stream.stream_url:
            raise LiveStreamNotFoundError("ストリームURLが取得できませんでした。")
        if not stream.is_live:
            raise LiveStreamOfflineError("配信は現在ライブではありません。")
        return ResolveStreamResult(stream=stream)

    def _normalize_video_identifier(self, identifier: str) -> str:
        identifier = identifier.strip()
        if _VIDEO_ID_PATTERN.fullmatch(identifier):
            return identifier
        match = _URL_PATTERN.search(identifier)
        if match:
            return match.group("id")
        raise InvalidVideoIdError("YouTubeの動画IDもしくはURLを指定してください。")
