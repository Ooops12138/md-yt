# Markdown → YouTube → yt-dlp

一个尽量简单的命令行工作流：从 Markdown 专辑清单读取艺人和专辑名，调用 `yt-dlp` 搜索 YouTube 候选视频，按标题关键词选择一个宣传视频，并下载到按专辑分组的文件夹。

A small command-line workflow that reads artist and album names from Markdown, searches YouTube through `yt-dlp`, selects one likely promotional video using simple title scoring, and downloads it into an album-specific folder.

## 中文说明

### 功能

- 解析 `### 艺人` 和后续的 `**专辑名**`。
- 每张专辑搜索多个 YouTube 候选。
- 优先选择标题包含 `Official Music Video`、`Official Video`、`Visualizer` 等关键词的视频。
- 支持 Cookie、Node.js 和 yt-dlp EJS challenge solver。
- 保存候选列表、评分和下载状态 JSON 报告。
- 不依赖第三方 Python 包。

### Markdown 格式

```md
### Artist Name

**Album Title**

Optional description.
```

脚本会读取每个 `###` 标题及其后面的 `**专辑名**`。

### 环境要求

- Python 3.10 或更高版本
- `yt-dlp` 或 `yt-dlp.exe`
- 如果 YouTube 要求 challenge solving，准备 Node.js 20+，推荐较新的版本
- 如果 YouTube 要求登录，准备 Netscape 格式的 Cookie 文件

### 基本用法

Windows PowerShell：

```powershell
python youtube_album_workflow.py `
  .\albums.md `
  --yt-dlp D:\Software\ytdlp\yt-dlp.exe `
  --output .\youtube-albums
```

Linux/macOS：

```bash
python3 youtube_album_workflow.py \
  ./albums.md \
  --yt-dlp yt-dlp \
  --output ./youtube-albums
```

先搜索并检查候选，不下载：

```powershell
python youtube_album_workflow.py .\albums.md `
  --yt-dlp D:\Software\ytdlp\yt-dlp.exe `
  --search-only
```

使用 Cookie 和 Node.js：

```powershell
python youtube_album_workflow.py .\albums.md `
  --yt-dlp D:\Software\ytdlp\yt-dlp.exe `
  --cookies .\youtube_cookies.txt `
  --node C:\path\to\node.exe `
  --remote-components ejs:github
```

Cookie 是敏感凭据。不要将 Cookie 文件提交到 Git；下载完成后应删除本地 Cookie 文件。

### 参数

- `--yt-dlp`：yt-dlp 可执行文件路径，必填。
- `--output`：下载根目录，默认 `youtube-albums`。
- `--cookies`：Netscape 格式 Cookie 文件，可选。
- `--node`：Node.js 可执行文件路径，可选。
- `--remote-components ejs:github`：允许 yt-dlp 获取 EJS challenge solver。
- `--max-results`：每张专辑搜索候选数，默认 `5`。
- `--search-only`：只搜索并保存候选，不下载。
- `--dry-run`：显示下载命令但不执行。

### 输出结构

```text
youtube-albums/
├── 01 - Artist Name - Album Title/
│   └── Video Title [video-id].mp4
└── youtube_album_candidates.json
```

自动选择是简单启发式，不保证每次都是最佳结果。正式批量下载前，建议先使用 `--search-only` 检查 JSON 报告中的候选。

## English

### Features

- Parses `### Artist` headings and following `**Album Title**` lines.
- Searches several YouTube candidates for each album.
- Prefers titles containing `Official Music Video`, `Official Video`, `Visualizer`, and similar markers.
- Supports cookies, Node.js, and the yt-dlp EJS challenge solver.
- Writes a JSON report containing queries, candidates, scores, selections, and download status.
- Uses only the Python standard library.

### Markdown format

```md
### Artist Name

**Album Title**

Optional description.
```

The script reads each `###` heading and the following bold album title.

### Requirements

- Python 3.10+
- `yt-dlp` or `yt-dlp.exe`
- Node.js 20+ when YouTube challenge solving is needed; a recent version is recommended
- A Netscape-format cookies file when YouTube requires sign-in

### Usage

Windows PowerShell:

```powershell
python youtube_album_workflow.py `
  .\albums.md `
  --yt-dlp D:\Software\ytdlp\yt-dlp.exe `
  --output .\youtube-albums
```

Linux/macOS:

```bash
python3 youtube_album_workflow.py \
  ./albums.md \
  --yt-dlp yt-dlp \
  --output ./youtube-albums
```

Search only, without downloading:

```bash
python3 youtube_album_workflow.py ./albums.md \
  --yt-dlp yt-dlp \
  --search-only
```

Use cookies and Node.js:

```bash
python3 youtube_album_workflow.py ./albums.md \
  --yt-dlp yt-dlp \
  --cookies ./youtube_cookies.txt \
  --node /path/to/node \
  --remote-components ejs:github
```

Cookies are sensitive credentials. Never commit them to Git, and delete the local cookies file after downloading when it is no longer needed.

### Options

- `--yt-dlp`: path to the yt-dlp executable; required.
- `--output`: download root directory; defaults to `youtube-albums`.
- `--cookies`: optional Netscape-format cookies file.
- `--node`: optional path to the Node.js executable.
- `--remote-components ejs:github`: allow yt-dlp to fetch the EJS challenge solver.
- `--max-results`: number of candidates per album; defaults to `5`.
- `--search-only`: search and write the report without downloading.
- `--dry-run`: print download commands without executing them.

### Output

```text
youtube-albums/
├── 01 - Artist Name - Album Title/
│   └── Video Title [video-id].mp4
└── youtube_album_candidates.json
```

The automatic selection is intentionally heuristic and may not always choose the best result. Run `--search-only` and review the JSON report before a large batch download.

## Legal and responsible use / 合规使用

This project only orchestrates `yt-dlp` and YouTube. It does not bypass paid content, age restrictions, or access controls. Respect local law, YouTube's terms, and the rights of artists and copyright holders. 本项目不绕过付费内容、年龄限制或访问控制，请遵守当地法律、YouTube 条款以及艺人和版权方的授权范围。
