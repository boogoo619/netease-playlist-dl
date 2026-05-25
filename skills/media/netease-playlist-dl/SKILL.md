---
name: netease-playlist-dl
description: "Use when the user asks to download songs from a NetEase Music (网易云音乐) playlist link. Automatically fetches track list from the public API, resolves short-links, and downloads all songs to MP3 with 'Artist - Title' naming."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [macos, linux]
prerequisites:
  tools: [terminal]
  packages:
    - yt-dlp
    - ffmpeg
  files:
    - skills/media/netease-playlist-dl/scripts/netease_playlist_dl.py
metadata:
  hermes:
    tags: [netease, music, playlist, download, china]
    related_skills: [spotify, songsee]
---

# 网易云音乐歌单下载器

从网易云音乐歌单链接下载全部歌曲为 MP3 文件，按「歌手 - 歌名」命名。

## 工作原理

1. **解析链接** — 支持短链接（如 `163cn.tv/xxx`）和标准链接，自动跟随重定向提取真实歌单 ID
2. **获取曲列表** — 调用 `https://music.163.com/api/v6/playlist/detail` 公开接口（**无需登录**，适用于公开歌单）
3. **下载歌曲** — 用 yt-dlp 的网易云音乐 extractor 下载每首歌，优先 bestaudio，最终转码为 MP3

> ⚠️ **私密歌单**（如"我喜欢"）和部分付费内容需要 `MUSIC_U` cookie 才能获取曲列表。遇到 0 首歌时再要求用户提供 cookie。

## 触发条件

- "下载歌单"
- "把这个歌单的歌都下载下来"
- "帮我下载网易云音乐歌单"
- 分享歌单链接（任意格式：标准链接、`163cn.tv` 短链接）

## 使用方法

### 方式一：直接告诉 Hermes（推荐）

只需发送歌单链接，Hermes 自动执行：
```
分享 https://163cn.tv/7JX42bp
```
或者：
```
下载这个歌单：https://music.163.com/playlist?id=17898586984
```

### 方式二：手动运行脚本

```bash
python3 ~/.hermes/hermes-agent/skills/media/netease-playlist-dl/scripts/netease_playlist_dl.py <歌单链接或ID> [输出目录]
```

示例：
```bash
python3 ~/.hermes/hermes-agent/skills/media/netease-playlist-dl/scripts/netease_playlist_dl.py "https://163cn.tv/7JX42bp"
python3 ~/.hermes/hermes-agent/skills/media/netease-playlist-dl/scripts/netease_playlist_dl.py "17898586984" ~/Music
```

## 输出

- 格式：`MP3`（128kbps，由 yt-dlp 经 ffmpeg 转码）
- 命名：`歌手 - 歌名.mp3`（如 `Bon Jovi - You Give Love a Bad Name.mp3`）
- 保存位置：`~/Music/NeteaseDownloads/<歌单名>/`
- 已存在文件自动跳过（断点续传）

## 依赖项

| 依赖 | 版本 | 安装命令 |
|------|------|----------|
| yt-dlp | ≥ 2026.03 | `brew install yt-dlp` |
| ffmpeg | 任意 | `brew install ffmpeg` |
| Python | ≥ 3.9 | 系统自带 |

```bash
# 一次性安装所有依赖
brew install yt-dlp ffmpeg
```

## 私密歌单的 Cookie 方案（可选）

如果下载时遇到"歌单返回 0 首歌"，需要提供 `MUSIC_U` cookie：

1. 浏览器打开 [music.163.com](https://music.163.com)，确保已登录
2. F12 → Network → 随便播放一首歌
3. 找任意 `music.163.com` 请求，查看 **Cookie** 请求头
4. 把 `MUSIC_U=xxx; ...` 这段 cookie 发给 Hermes

> 获取 cookie 后可写入 `~/.netrc` 或在调用时提供，脚本会自动用于后续 API 请求。

## 支持的歌单类型

| 类型 | 需要登录 | 说明 |
|------|----------|------|
| 公开歌单 | ❌ | 分享链接可直接下载 |
| "我喜欢"等私密歌单 | ✅ | 需要 MUSIC_U cookie |
| 付费歌曲 | ⚠️ | 需要账号已购买 |
| 他人私有歌单 | ❌ | 需对方设为"公开" |

## 已知限制

1. **音质** — 默认 128kbps MP3，如需更高音质可修改脚本中的 `-f bestaudio/best` 为指定格式
2. **部分新歌** — 网易对新歌有 DRM，下载可能失败，换链接重试
3. **短链接失效** — 163cn.tv 短链接有时效性，永久链接推荐使用 `music.163.com/playlist?id=xxx` 格式

## 文件结构

```
skills/media/netease-playlist-dl/
├── SKILL.md                          ← 本文件
└── scripts/
    └── netease_playlist_dl.py       ← 主下载脚本
```