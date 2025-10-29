# YouTube Live OBS Plugin

OBS StudioでYouTubeライブ配信を入力ソースとして使用できるプラグインです。

## 機能

- YouTubeライブ配信のURLを入力して、OBSのソースとして利用
- リアルタイムでのストリーム再生
- FFmpegを使用した高品質なビデオデコード
- yt-dlpによる自動的なストリームURL解決

## 必要要件

### ビルド時

- CMake 3.16以上
- C/C++コンパイラ (GCC, Clang, MSVC等)
- OBS Studio開発ライブラリ
- FFmpeg開発ライブラリ (libavcodec, libavformat, libavutil, libswscale)

### 実行時

- OBS Studio 27.0以上
- yt-dlp (YouTubeのストリームURL解決に使用)

## インストール

### 依存関係のインストール

#### Ubuntu/Debian

```bash
sudo apt-get update
sudo apt-get install -y \
    build-essential \
    cmake \
    git \
    libobs-dev \
    libavcodec-dev \
    libavformat-dev \
    libavutil-dev \
    libswscale-dev \
    python3-pip

# yt-dlpのインストール
sudo pip3 install yt-dlp
```

#### Fedora/RHEL

```bash
sudo dnf install -y \
    gcc \
    gcc-c++ \
    cmake \
    git \
    obs-studio-devel \
    ffmpeg-devel \
    python3-pip

# yt-dlpのインストール
sudo pip3 install yt-dlp
```

#### macOS

```bash
brew install cmake obs ffmpeg yt-dlp
```

#### Windows

1. OBS Studioをインストール
2. FFmpegの開発ライブラリをインストール
3. yt-dlpをインストール: `pip install yt-dlp`

### プラグインのビルドとインストール

```bash
# リポジトリをクローン
git clone https://github.com/yourusername/youtube-obs.git
cd youtube-obs

# ビルドディレクトリを作成
mkdir build
cd build

# CMakeで設定
cmake ..

# ビルド
cmake --build .

# インストール (Linuxの場合)
sudo cmake --install .

# または手動でコピー (Linuxの場合)
mkdir -p ~/.config/obs-studio/plugins/youtube-live-obs/bin/64bit
cp youtube-live-obs.so ~/.config/obs-studio/plugins/youtube-live-obs/bin/64bit/
```

## 使い方

1. OBS Studioを起動
2. ソースリストの「+」ボタンをクリック
3. 「YouTube Live Source」を選択
4. ソース名を入力して「OK」
5. プロパティウィンドウで、YouTubeライブ配信のURLを入力
   - 例: `https://www.youtube.com/watch?v=VIDEO_ID`
   - 例: `https://youtu.be/VIDEO_ID`
6. 「OK」をクリックして設定を保存

プラグインは自動的にyt-dlpを使用してストリームURLを解決し、ビデオをデコードしてOBSに表示します。

## トラブルシューティング

### yt-dlpが見つからない

エラー: `Failed to execute yt-dlp`

解決策:
```bash
# yt-dlpがインストールされているか確認
which yt-dlp

# インストールされていない場合
pip3 install yt-dlp

# またはシステムパッケージマネージャーから
# Ubuntu/Debian
sudo apt install yt-dlp

# macOS
brew install yt-dlp
```

### ストリームが開けない

エラー: `Failed to open stream`

考えられる原因:
1. YouTubeのURLが無効または配信が終了している
2. インターネット接続の問題
3. yt-dlpのバージョンが古い

解決策:
```bash
# yt-dlpを最新版に更新
pip3 install --upgrade yt-dlp
```

### ビデオが表示されない

考えられる原因:
1. FFmpegのコーデックサポートが不足
2. ストリームの形式が非対応

解決策:
- OBSのログファイルを確認: `~/.config/obs-studio/logs/`
- FFmpegが最新版か確認

## 技術的な詳細

### アーキテクチャ

プラグインは以下のコンポーネントで構成されています:

1. **URL解決** (`resolve_youtube_url`): yt-dlpを使用してYouTube URLを直接ストリームURLに変換
2. **FFmpeg統合** (`init_ffmpeg`): ストリームを開き、ビデオコーデックを設定
3. **デコードスレッド** (`youtube_thread`): 別スレッドでストリームを読み取り、フレームをデコード
4. **フレーム変換**: FFmpegのswscaleを使用してフレームをBGRA形式に変換
5. **OBS統合**: `obs_source_output_video`を使用してOBSにフレームを送信

### ファイル構成

```
youtube-obs/
├── CMakeLists.txt          # ビルド設定
├── README.md               # このファイル
├── include/
│   └── youtube-source.h    # ヘッダーファイル
├── src/
│   ├── plugin-main.c       # プラグインエントリーポイント
│   └── youtube-source.c    # メイン実装
└── data/
    └── locale/             # 言語ファイル
        ├── en-US.ini
        └── ja-JP.ini
```

## ライセンス

MIT License

## 貢献

バグ報告や機能リクエストは、GitHubのIssuesで受け付けています。
プルリクエストも歓迎します。

## 既知の問題

- 音声のサポートは現在未実装です (将来のバージョンで追加予定)
- 一部の高解像度ストリーム (4K等) ではパフォーマンスの問題が発生する可能性があります
- YouTube以外のストリーミングサービスには対応していません

## 将来の計画

- [ ] 音声サポートの追加
- [ ] 複数の品質オプション (解像度選択)
- [ ] キャッシング/バッファリングの改善
- [ ] その他のストリーミングプラットフォームのサポート (Twitch等)
