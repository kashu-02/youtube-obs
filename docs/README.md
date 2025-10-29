# プロジェクト概要

このリポジトリは、YouTubeライブ配信をOBS Studioの入力ソースとして追加するためのPythonプラグインを提供します。`yt-dlp`で取得したHLSストリームを利用し、OBSの`ffmpeg_source`入力を自動生成・更新します。

## ディレクトリ構成

```
.
├─ src/youtube_obs/domain        # エンティティとドメイン例外
├─ src/youtube_obs/usecases      # アプリケーションユースケース
├─ src/youtube_obs/infrastructure# 外部サービス連携(yt-dlp)
├─ src/youtube_obs/obs           # OBS固有のアダプタ
├─ tests                         # pytestベースのテストコード
└─ docs                          # ドキュメント
```

## 主要コンポーネント

- **ドメイン層**: `YouTubeLiveStream`エンティティおよび例外クラスを定義します。
- **ユースケース層**: `ResolveStreamUrlUseCase`が動画ID/URLからライブ配信のストリームURLを解決します。
- **インフラ層**: `YouTubeDLFetcher`が`yt-dlp`を用いて配信情報を取得します。
- **OBSアダプタ層**: `ObsInputController`と`obs/plugin.py`がOBSの入力ソースを生成します。

## 使い方

1. OBS StudioでPythonスクリプトサポートを有効にし、本リポジトリの`src/youtube_obs/obs/plugin.py`を読み込みます。
2. スクリプトのプロパティでYouTubeライブ配信のURLを入力し、`入力を更新`ボタンを押します。
3. 現在アクティブなシーンに`YouTube Live`という名前の`ffmpeg_source`が作成または更新され、ライブ映像が取り込まれます。

## テストの実行

```bash
pip install -e .[dev]
pytest
```

## 設計ポリシー

- クリーンアーキテクチャに基づき、ユースケース層はOBSやyt-dlpといった外部ライブラリに依存しません。
- 依存性注入を用いてテスト容易性を確保し、ユースケースやOBS操作のテストではスタブ/モックを活用しています。
- OBSとのやり取りは`ObsInputController`に集約し、UIやイベントハンドラは薄いラッパーとして実装しています。
