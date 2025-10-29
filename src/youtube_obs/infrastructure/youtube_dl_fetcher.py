"""YouTubeライブ配信情報をyt-dlpから取得する実装."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional

from ..domain import LiveStreamFetcher, LiveStreamNotFoundError, YouTubeLiveStream


@dataclass
class _FormatCandidate:
    url: str
    tbr: float
    is_hls: bool


class YouTubeDLFetcher(LiveStreamFetcher):
    """yt-dlpを利用してライブ配信の情報を取得する実装."""

    def __init__(
        self,
        downloader_factory: Optional[Callable[[Dict[str, Any]], Any]] = None,
        downloader_options: Optional[Dict[str, Any]] = None,
    ) -> None:
        self._downloader_factory = downloader_factory
        self._downloader_options = downloader_options or {
            "quiet": True,
            "skip_download": True,
            "extract_flat": False,
        }

    def fetch(self, video_id: str) -> YouTubeLiveStream:
        downloader = self._create_downloader()
        info = downloader.extract_info(f"https://www.youtube.com/watch?v={video_id}", download=False)
        if not info:
            raise LiveStreamNotFoundError("動画情報を取得できませんでした。")
        stream_url = self._pick_stream_url(info)
        is_live = bool(info.get("is_live"))
        return YouTubeLiveStream(
            video_id=video_id,
            title=info.get("title", ""),
            stream_url=stream_url,
            is_live=is_live,
        )

    def _create_downloader(self) -> Any:
        if self._downloader_factory:
            return self._downloader_factory(self._downloader_options)
        try:
            import yt_dlp  # type: ignore
        except ModuleNotFoundError as exc:  # pragma: no cover - 実環境でのみ発生
            raise RuntimeError("yt-dlpがインストールされていません。") from exc
        return yt_dlp.YoutubeDL(self._downloader_options)

    def _pick_stream_url(self, info_dict: Dict[str, Any]) -> str:
        formats = info_dict.get("formats") or []
        candidates = []
        for fmt in formats:
            url = fmt.get("url")
            if not url:
                continue
            protocol = fmt.get("protocol") or ""
            is_hls = "m3u8" in protocol or fmt.get("ext") == "mp4"
            tbr = float(fmt.get("tbr") or 0.0)
            candidates.append(_FormatCandidate(url=url, tbr=tbr, is_hls=is_hls))
        if not candidates:
            raise LiveStreamNotFoundError("適切なストリームフォーマットが見つかりませんでした。")
        # HLSを優先しつつビットレートが高いものを選択
        candidates.sort(key=lambda c: (not c.is_hls, -c.tbr))
        return candidates[0].url
