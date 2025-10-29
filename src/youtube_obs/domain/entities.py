"""ドメインエンティティ定義."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class YouTubeLiveStream:
    """YouTubeライブ配信を表現するドメインエンティティ.

    Attributes:
        video_id: 動画ID（11文字固定）.
        title: 配信タイトル.
        stream_url: OBSが参照するHLS/MPDなどのストリームURL.
        is_live: 現在ライブ配信中かどうか.
    """

    video_id: str
    title: str
    stream_url: str
    is_live: bool
