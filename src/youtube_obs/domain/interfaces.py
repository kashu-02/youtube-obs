"""ドメイン層の抽象インターフェース定義."""
from __future__ import annotations

import abc
from typing import Protocol

from .entities import YouTubeLiveStream


class LiveStreamFetcher(Protocol):
    """YouTubeライブ配信情報を取得するための抽象インターフェース."""

    def fetch(self, video_id: str) -> YouTubeLiveStream:
        """動画IDからライブ配信情報を取得する."""
        ...


class DomainError(Exception, metaclass=abc.ABCMeta):
    """ドメイン層の基底例外."""


class InvalidVideoIdError(DomainError):
    """動画IDがYouTubeの形式を満たさない場合の例外."""


class LiveStreamNotFoundError(DomainError):
    """ライブ配信が存在しない、もしくは非公開の場合の例外."""


class LiveStreamOfflineError(DomainError):
    """ライブ配信が終了している、またはライブでない場合の例外."""
