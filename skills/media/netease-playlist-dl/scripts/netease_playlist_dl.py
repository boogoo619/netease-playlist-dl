#!/usr/bin/env python3
"""
网易云音乐歌单下载器
用法: python3 netease_playlist_dl.py <歌单链接或ID> [输出目录]

依赖: yt-dlp (brew install yt-dlp), ffmpeg (brew install ffmpeg)
"""
import subprocess
import json
import sys
import re
import os
import urllib.request
from pathlib import Path

# yt-dlp 打包的 Python（路径固定，适用于 macOS brew 安装）
YT_DLP_PYTHON = '/opt/homebrew/Cellar/yt-dlp/2026.3.17_2/libexec/bin/python3.14'
USER_AGENT = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'


def get_playlist_tracks(playlist_id_or_url):
    """从公开 API 获取歌单曲目列表（无需登录）"""
    url_str = str(playlist_id_or_url).strip()

    # 提取 ID，先尝试直接匹配
    m = re.search(r'[?&]id=(\d+)', url_str)
    pid = m.group(1) if m else None

    # 短链接（如 163cn.tv）需要跟随重定向获取真实 ID
    if not pid:
        try:
            req = urllib.request.Request(url_str, headers={'User-Agent': USER_AGENT})
            with urllib.request.urlopen(req, timeout=8) as r:
                final_url = r.url
            m2 = re.search(r'[?&]id=(\d+)', final_url)
            pid = m2.group(1) if m2 else None
        except Exception as e:
            raise Exception(f"无法解析歌单链接: {e}")

    if not pid:
        raise Exception(f"无法从链接中提取歌单ID: {url_str}")

    # 公开歌单直接调 API，无需登录
    api_url = f'https://music.163.com/api/v6/playlist/detail?id={pid}&n=5000'
    req = urllib.request.Request(api_url, headers={
        'Referer': 'https://music.163.com',
        'User-Agent': USER_AGENT
    })
    with urllib.request.urlopen(req, timeout=10) as r:
        d = json.loads(r.read())

    playlist = d.get('playlist', d)
    tracks = playlist.get('tracks', [])
    if not tracks:
        raise Exception(
            f"歌单 {pid} 返回 0 首歌，可能是：\n"
            "  1. 私密歌单（需提供 MUSIC_U cookie）\n"
            "  2. 歌单 ID 不正确\n"
            "  3. 网易服务器临时繁忙"
        )
    return playlist.get('name', 'Unknown'), tracks


def download_song(song_id, output_path, ytdlp_python):
    """用 yt-dlp 下载单曲，输出 MP3"""
    result = subprocess.run(
        [ytdlp_python, '-m', 'yt_dlp',
         '-f', 'bestaudio/best',
         '--no-playlist',
         '-o', str(output_path) + '.%(ext)s',
         f'https://music.163.com/song?id={song_id}'],
        capture_output=True, text=True, timeout=120
    )
    return result.returncode == 0, result.stderr[-500:] if result.returncode != 0 else ''


def sanitize_filename(s):
    """清理文件名非法字符"""
    return re.sub(r'[/\\:*?"<>|]', '_', s)[:200]


def main():
    if len(sys.argv) < 2:
        print("用法: python3 netease_playlist_dl.py <歌单链接或ID> [输出目录]")
        print("示例: python3 netease_playlist_dl.py 'https://163cn.tv/7JX42bp' ~/Music")
        sys.exit(1)

    playlist_arg = sys.argv[1]
    output_base = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.home() / 'Music' / 'NeteaseDownloads'
    output_base = output_base.expanduser().resolve()

    print(f"获取歌单: {playlist_arg}")
    playlist_name, tracks = get_playlist_tracks(playlist_arg)
    print(f"歌单「{playlist_name}」共 {len(tracks)} 首歌")

    playlist_dir = output_base / sanitize_filename(playlist_name)
    playlist_dir.mkdir(parents=True, exist_ok=True)
    print(f"保存目录: {playlist_dir}")

    success, fail = 0, []
    for i, t in enumerate(tracks, 1):
        song_id = t.get('id')
        name = t.get('name', 'Unknown')
        artists = ','.join(a.get('name', '') for a in t.get('ar', []))
        fname = sanitize_filename(f"{artists} - {name}")

        out_file = playlist_dir / fname
        # 已有任意音频格式则跳过
        if any(out_file.with_suffix(ext).exists() for ext in ['.mp3', '.m4a', '.flac', '.ogg', '.wav']):
            print(f"  [{i}/{len(tracks)}] 已存在，跳过: {fname}")
            success += 1
            continue

        print(f"  [{i}/{len(tracks)}] 下载中: {artists} - {name} ...", end='', flush=True)
        ok, err = download_song(song_id, out_file, YT_DLP_PYTHON)
        if ok:
            print(" ✅")
            success += 1
        else:
            print(f" ❌ ({err[-100:]})")
            fail.append((name, err[-100:]))

    print(f"\n完成！成功 {success}/{len(tracks)}，失败 {len(fail)}")
    if fail:
        print("失败列表:")
        for name, err in fail:
            print(f"  - {name}: {err}")
    print(f"保存位置: {playlist_dir}")


if __name__ == '__main__':
    main()