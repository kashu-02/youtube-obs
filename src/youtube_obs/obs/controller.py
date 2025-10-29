"""OBSへの入力制御."""
from __future__ import annotations

from dataclasses import dataclass

from ..domain import YouTubeLiveStream
from ..usecases import ResolveStreamUrlUseCase


class ObsOperationError(RuntimeError):
    """OBS操作で致命的なエラーが発生した場合の例外."""


@dataclass
class ObsInputController:
    """OBSにYouTubeライブの入力ソースを構成するコントローラ."""

    obs: object
    usecase: ResolveStreamUrlUseCase
    source_name: str = "YouTube Live"

    def configure_input(self, video_identifier: str) -> YouTubeLiveStream:
        """動画識別子を受け取りOBSの入力ソースを作成/更新する."""
        result = self.usecase.execute(video_identifier)
        stream = result.stream
        self._apply_stream_to_obs(stream)
        return stream

    # 以下private
    def _apply_stream_to_obs(self, stream: YouTubeLiveStream) -> None:
        obs = self.obs
        settings = obs.obs_data_create()
        try:
            obs.obs_data_set_bool(settings, "is_local_file", False)
            obs.obs_data_set_string(settings, "input", stream.stream_url)
            obs.obs_data_set_bool(settings, "looping", False)
            obs.obs_data_set_string(settings, "input_format", "hls")

            source = obs.obs_get_source_by_name(self.source_name)
            if source is None:
                self._create_source(obs, settings)
            else:
                obs.obs_source_update(source, settings)
                obs.obs_source_release(source)
        finally:
            obs.obs_data_release(settings)

    def _create_source(self, obs: object, settings: object) -> None:
        source = obs.obs_source_create("ffmpeg_source", self.source_name, settings, None)
        if source is None:
            raise ObsOperationError("入力ソースの作成に失敗しました。")
        try:
            current_scene_source = obs.obs_frontend_get_current_scene()
            if current_scene_source is None:
                raise ObsOperationError("現在のシーンを取得できません。")
            try:
                scene = obs.obs_scene_from_source(current_scene_source)
                if scene is None:
                    raise ObsOperationError("シーンの取得に失敗しました。")
                scene_item = obs.obs_scene_add(scene, source)
                if scene_item is None:
                    raise ObsOperationError("シーンアイテムの追加に失敗しました。")
                obs.obs_sceneitem_release(scene_item)
            finally:
                obs.obs_scene_release(scene)
                obs.obs_source_release(current_scene_source)
        finally:
            obs.obs_source_release(source)
