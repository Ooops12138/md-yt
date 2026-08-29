#!/usr/bin/env python3
"""Find one YouTube promo video per album in a Markdown list and download it."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


ALBUM_RE = re.compile(r"^\*\*(.+?)\*\*\s*$")
ARTIST_RE = re.compile(r"^###\s+(.+?)\s*$")


def parse_albums(markdown_path: Path) -> list[dict[str, str]]:
    albums: list[dict[str, str]] = []
    lines = markdown_path.read_text(encoding="utf-8").splitlines()
    artist: str | None = None
    for index, line in enumerate(lines):
        artist_match = ARTIST_RE.match(line)
        if artist_match:
            artist = artist_match.group(1).strip()
            continue
        album_match = ALBUM_RE.match(line)
        if not album_match or artist is None:
            continue
        albums.append({"artist": artist, "album": album_match.group(1).strip()})
    if not albums:
        raise ValueError("未找到专辑。需要使用 '### 艺人' 和下一段 '**专辑名**' 格式。")
    return albums


def run_yt_dlp(yt_dlp: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    command = [str(yt_dlp), *args]
    return subprocess.run(command, text=True, encoding="utf-8", errors="replace", capture_output=True)


def search_candidates(yt_dlp: Path, artist: str, album: str, max_results: int) -> list[dict[str, Any]]:
    query = f"{artist} {album} official music video"
    result = run_yt_dlp(
        yt_dlp,
        [
            "--flat-playlist",
            "--dump-single-json",
            "--playlist-end",
            str(max_results),
            f"ytsearch{max_results}:{query}",
        ],
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "YouTube 搜索失败")
    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"无法解析 yt-dlp 搜索结果: {error}") from error
    candidates = []
    for entry in payload.get("entries") or []:
        if not entry or not entry.get("id"):
            continue
        title = entry.get("title") or ""
        candidates.append(
            {
                "title": title,
                "id": entry["id"],
                "url": entry.get("webpage_url") or f"https://www.youtube.com/watch?v={entry['id']}",
                "channel": entry.get("channel") or entry.get("uploader") or "",
                "duration": entry.get("duration"),
                "score": score_candidate(title, artist, album),
            }
        )
    return sorted(candidates, key=lambda item: item["score"], reverse=True)


def score_candidate(title: str, artist: str, album: str) -> int:
    text = title.casefold()
    score = 0
    if "official music video" in text:
        score += 100
    elif "official video" in text:
        score += 80
    elif "music video" in text:
        score += 60
    elif "visualizer" in text:
        score += 40
    elif "lyric video" in text:
        score += 30
    elif "official" in text:
        score += 20
    if artist.casefold() in text:
        score += 20
    if album.casefold() in text:
        score += 10
    for excluded in ("live", "interview", "reaction", "podcast", "trailer"):
        if excluded in text:
            score -= 40
    return score


def safe_name(value: str) -> str:
    return re.sub(r'[<>:"/\\|?*]', "_", value).strip(" .")


def build_common_args(args: argparse.Namespace) -> list[str]:
    common: list[str] = []
    if args.cookies:
        common += ["--cookies", str(args.cookies)]
    if args.node:
        common += ["--js-runtimes", f"node:{args.node}"]
    if args.remote_components:
        common += ["--remote-components", args.remote_components]
    return common


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("markdown", type=Path, help="包含专辑清单的 Markdown 文件")
    parser.add_argument("--yt-dlp", type=Path, required=True, help="yt-dlp 或 yt-dlp.exe 路径")
    parser.add_argument("--output", type=Path, default=Path("youtube-albums"), help="下载根目录")
    parser.add_argument("--cookies", type=Path, help="Netscape 格式 Cookie 文件，可选")
    parser.add_argument("--node", type=Path, help="Node.js 可执行文件，可选")
    parser.add_argument("--remote-components", default=None, help="例如 ejs:github；需要联网获取 EJS 时使用")
    parser.add_argument("--max-results", type=int, default=5, help="每张专辑搜索候选数，默认 5")
    parser.add_argument("--search-only", action="store_true", help="只搜索并保存候选，不下载")
    parser.add_argument("--dry-run", action="store_true", help="显示下载命令但不执行")
    args = parser.parse_args()

    if not args.yt_dlp.is_file():
        parser.error(f"找不到 yt-dlp: {args.yt_dlp}")
    if args.cookies and not args.cookies.is_file():
        parser.error(f"找不到 Cookie 文件: {args.cookies}")
    if args.node and not args.node.is_file():
        parser.error(f"找不到 Node.js: {args.node}")

    albums = parse_albums(args.markdown)
    args.output.mkdir(parents=True, exist_ok=True)
    common_args = build_common_args(args)
    records: list[dict[str, Any]] = []

    for number, album in enumerate(albums, start=1):
        artist, album_name = album["artist"], album["album"]
        print(f"[{number}/{len(albums)}] 搜索: {artist} - {album_name}")
        try:
            candidates = search_candidates(args.yt_dlp, artist, album_name, args.max_results)
            selected = candidates[0] if candidates else None
            record: dict[str, Any] = {**album, "query": f"{artist} {album_name} official music video", "candidates": candidates, "selected": selected}
            records.append(record)
            if not selected:
                print("  未找到候选", file=sys.stderr)
                continue
            print(f"  选择: {selected['title']} ({selected['url']})")
            if args.search_only:
                continue
            folder = args.output / f"{number:02d} - {safe_name(artist)} - {safe_name(album_name)}"
            folder.mkdir(parents=True, exist_ok=True)
            download_args = common_args + [
                "--no-playlist",
                "--no-overwrites",
                "--continue",
                "--format",
                "best[ext=mp4]/best",
                "--output",
                str(folder / "%(title)s [%(id)s].%(ext)s"),
                selected["url"],
            ]
            if args.dry_run:
                print("  dry-run: yt-dlp " + " ".join(download_args))
            else:
                result = run_yt_dlp(args.yt_dlp, download_args)
                if result.returncode:
                    record["download_error"] = result.stderr.strip() or "下载失败"
                    print(f"  下载失败: {record['download_error']}", file=sys.stderr)
                else:
                    record["downloaded_to"] = str(folder)
        except (RuntimeError, OSError) as error:
            records.append({**album, "error": str(error)})
            print(f"  失败: {error}", file=sys.stderr)

    report = args.output / "youtube_album_candidates.json"
    report.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"候选和状态已写入: {report}")
    return 0 if all("error" not in item for item in records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
