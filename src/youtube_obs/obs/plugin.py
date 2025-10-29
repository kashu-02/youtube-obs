"""OBSスクリプトエントリポイント."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

try:  # pragma: no cover - OBS環境でのみ利用
    import obspython as obs
except ModuleNotFoundError:  # pragma: no cover
    obs = None  # type: ignore

from ..infrastructure import YouTubeDLFetcher
from ..usecases import ResolveStreamUrlUseCase
from .controller import ObsInputController, ObsOperationError


@dataclass
class _PluginState:
    controller: ObsInputController
    video_url: str = ""


_state: Optional[_PluginState] = None


def script_description() -> str:  # pragma: no cover - OBS側で参照
    return "YouTubeライブ配信をOBSの入力として利用するプラグイン"


def script_properties():  # pragma: no cover - OBS側で参照
    properties = obs.obs_properties_create()
    obs.obs_properties_add_text(
        properties,
        "video_url",
        "YouTubeライブURL",
        obs.OBS_TEXT_DEFAULT,
    )
    obs.obs_properties_add_button(
        properties,
        "load_button",
        "入力を更新",
        _on_apply_pressed,
    )
    return properties


def script_defaults(settings):  # pragma: no cover - OBS側で参照
    obs.obs_data_set_default_string(settings, "video_url", "")


def script_update(settings):  # pragma: no cover - OBS側で参照
    global _state
    _ensure_initialized()
    _state.video_url = obs.obs_data_get_string(settings, "video_url")


def script_load(settings):  # pragma: no cover - OBS側で参照
    _ensure_initialized()
    script_update(settings)


def script_unload():  # pragma: no cover - OBS側で参照
    global _state
    _state = None


def _ensure_initialized() -> None:
    global _state
    if _state is not None:
        return
    if obs is None:
        raise RuntimeError("OBS以外の環境では初期化できません。")
    fetcher = YouTubeDLFetcher()
    usecase = ResolveStreamUrlUseCase(fetcher)
    controller = ObsInputController(obs=obs, usecase=usecase)
    _state = _PluginState(controller=controller)


def _on_apply_pressed(props, prop):  # pragma: no cover - OBS側で参照
    del props, prop
    if _state is None:
        return
    try:
        _state.controller.configure_input(_state.video_url)
        obs.script_log(obs.LOG_INFO, "YouTubeライブ入力を更新しました。")
    except ObsOperationError as exc:
        obs.script_log(obs.LOG_ERROR, f"OBS操作でエラー: {exc}")
    except Exception as exc:  # noqa: BLE001 - OBSログ用
        obs.script_log(obs.LOG_ERROR, f"予期しないエラー: {exc}")
