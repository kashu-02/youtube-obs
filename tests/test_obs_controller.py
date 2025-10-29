"""OBS入力コントローラのテスト."""
from __future__ import annotations

from dataclasses import dataclass

from youtube_obs.domain import YouTubeLiveStream
from youtube_obs.obs.controller import ObsInputController, ObsOperationError
from youtube_obs.usecases import ResolveStreamResult, ResolveStreamUrlUseCase


@dataclass
class DummySceneItem:
    source: "DummySource"


@dataclass
class DummyScene:
    items: list["DummySource"]


@dataclass
class DummySource:
    name: str
    settings: dict[str, object]
    scene: DummyScene | None = None


class DummyObsModule:
    def __init__(self) -> None:
        self.sources: dict[str, DummySource] = {}
        self.current_scene = DummyScene(items=[])
        self.current_scene_source = DummySource(
            name="CurrentScene",
            settings={},
            scene=self.current_scene,
        )

    # obs_data
    def obs_data_create(self):
        return {}

    def obs_data_set_bool(self, data: dict, key: str, value: bool) -> None:
        data[key] = value

    def obs_data_set_string(self, data: dict, key: str, value: str) -> None:
        data[key] = value

    def obs_data_release(self, data: dict) -> None:  # noqa: ARG002 - 互換性のため
        pass

    # source operations
    def obs_get_source_by_name(self, name: str):
        return self.sources.get(name)

    def obs_source_create(self, kind: str, name: str, settings: dict, context) -> DummySource:
        del kind, context
        source = DummySource(name=name, settings=settings.copy())
        self.sources[name] = source
        return source

    def obs_source_update(self, source: DummySource, settings: dict) -> None:
        source.settings = settings.copy()

    def obs_source_release(self, source: DummySource) -> None:  # noqa: ARG002 - 互換性
        pass

    # scene operations
    def obs_frontend_get_current_scene(self):
        return self.current_scene_source

    def obs_scene_from_source(self, source: DummySource) -> DummyScene:
        return source.scene

    def obs_scene_add(self, scene: DummyScene, source: DummySource) -> DummySceneItem:
        scene.items.append(source)
        return DummySceneItem(source=source)

    def obs_scene_release(self, scene: DummyScene) -> None:  # noqa: ARG002 - 互換性
        pass

    def obs_sceneitem_release(self, item: DummySceneItem) -> None:  # noqa: ARG002
        pass


class DummyUseCase(ResolveStreamUrlUseCase):
    def __init__(self, stream: YouTubeLiveStream) -> None:
        self.stream = stream
        self.received: list[str] = []

    def execute(self, video_identifier: str) -> ResolveStreamResult:  # type: ignore[override]
        self.received.append(video_identifier)
        return ResolveStreamResult(stream=self.stream)


def test_controller_creates_new_source() -> None:
    obs = DummyObsModule()
    stream = YouTubeLiveStream(
        video_id="abcdefghijk",
        title="テスト",
        stream_url="https://example.com/hls.m3u8",
        is_live=True,
    )
    usecase = DummyUseCase(stream)
    controller = ObsInputController(obs=obs, usecase=usecase)

    result = controller.configure_input("https://youtu.be/abcdefghijk")

    assert result == stream
    assert "YouTube Live" in obs.sources
    created_source = obs.sources["YouTube Live"]
    assert created_source.settings["input"] == "https://example.com/hls.m3u8"
    assert created_source in obs.current_scene.items


def test_controller_updates_existing_source() -> None:
    obs = DummyObsModule()
    existing = obs.obs_source_create("ffmpeg_source", "YouTube Live", {"input": "old"}, None)
    obs.current_scene.items.append(existing)
    stream = YouTubeLiveStream(
        video_id="abcdefghijk",
        title="テスト",
        stream_url="https://example.com/new.m3u8",
        is_live=True,
    )
    usecase = DummyUseCase(stream)
    controller = ObsInputController(obs=obs, usecase=usecase)

    controller.configure_input("abcdefghijk")

    assert obs.sources["YouTube Live"].settings["input"] == "https://example.com/new.m3u8"


def test_controller_raises_when_scene_missing() -> None:
    obs = DummyObsModule()
    obs.current_scene_source = None  # type: ignore[assignment]
    stream = YouTubeLiveStream(
        video_id="abcdefghijk",
        title="テスト",
        stream_url="https://example.com/hls.m3u8",
        is_live=True,
    )
    usecase = DummyUseCase(stream)
    controller = ObsInputController(obs=obs, usecase=usecase)

    try:
        controller.configure_input("abcdefghijk")
    except ObsOperationError:
        pass
    else:  # pragma: no cover - 念のため
        raise AssertionError("ObsOperationErrorが発生するはずです")
