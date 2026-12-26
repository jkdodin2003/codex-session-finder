# CodeX Project Finder · CodeX 项目查找器

[中文](#中文) | [English](#english)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11%20x64-0A66C2.svg)](https://github.com/jkdodin2003/codex-session-finder/releases/latest)
[![Supported Agents](https://img.shields.io/badge/Supports-OpenAI%20Codex%20%7C%20Google%20Antigravity%20(Gemini)-success.svg)](#中文)
[![Local First](https://img.shields.io/badge/Privacy-100%25%20Local%20Read--Only%20SQLite%20FTS5-orange.svg)](#数据与隐私)

> **Windows 本地双引擎历史会话秒搜神器**：同时检索 **OpenAI Codex** 与 **Google Antigravity（Gemini）** 的全部历史对话正文（支持单字/短词 FTS5 全文搜索），一键跳回原桌面会话或在 Windows Terminal 里直接 `codex resume` / `agy` 接续！
> **Local full-text history search & session resume for OpenAI Codex and Google Antigravity (Gemini) on Windows — SQLite FTS5 trigram search down to a single character, read-only & 100% local.**

## 中文

CodeX 项目查找器是一款 Windows 本地工具，帮你同时找回保存在本机的 **Codex** 与 **Google Antigravity（Gemini 反重力）** 对话。项目多、聊天多时，有些较早的对话可能不容易在原界面里找到：可以在这里按来源、项目目录、标题或对话正文搜索，再打开原对话或原项目目录继续工作。

全文搜索支持短关键词，包括单个字符或字母。它查找的是已索引的本地对话内容，而不是推测未同步的记录；输入越短，结果通常越多。最近对话视图只搜索标题，查正文请切换到全文搜索。

### 功能

- **双源统一查找**：支持一键切换「全部来源」「Codex」「Gemini 反重力」，并联动筛选各自的项目目录。
- **最近对话与全文搜索**：查看最近对话、项目和最后已知聊天时间，支持中英文、数字、单个字符/单字及长段原话检索、预览和本地收藏。
- **Codex 打开方式**：在 Codex 桌面端（`codex://threads/<id>`）打开原对话；也可双击对话，在 Windows Terminal 中用 Codex CLI（`codex resume`）接续。
- **Gemini（Antigravity）打开方式**：单击预览正文；双击或点击「打开 Antigravity」通过 `antigravity://open?project=<project_id>` 唤起桌面端并切到对应项目，同时自动复制对话标题，方便在左侧栏快速粘贴定位（因 Antigravity 2.0 桌面端暂未提供按单个对话 ID 直达的深链）。同时提供「打开项目目录」「复制标题」「复制对话 ID」，若本机已安装官方 `agy` CLI 也会显示「在 agy CLI 打开」。
- **只读与无损迁移**：以 SQLite 只读模式（`mode=ro`、`query_only=ON`）读取本机记录，创建独立搜索索引；已有旧版 `search.sqlite` 升级后自动保留原 Codex 记录与收藏，不会发送消息或自动执行对话里的命令。
- 仅在本机回环地址提供界面，并为本地 API 设置随机会话令牌。

### 使用

在 [Releases](https://github.com/jkdodin2003/codex-session-finder/releases/latest) 下载 Windows x64 ZIP，把整个文件夹解压到可写位置，双击 `CodeXProjectFinder.exe`。无需另装 Python，不要单独移动 EXE。程序需要本机 Codex 或 Antigravity 记录才有内容可搜；CLI 接续还需要 Windows Terminal 和对应的 CLI（`codex` / `agy`）。

从源码启动需要 Python 3.10 或更新版本，以及支持 FTS5 trigram 分词器的 SQLite。在项目目录打开 PowerShell，运行：

```powershell
python -X utf8 app.py --open
```

首次建立索引可能需要一些时间。选择“全文搜索”输入关键词、按 Enter，点击结果预览；双击或使用界面按钮可尝试打开原对话。原项目路径不可用、会话被其他程序占用或本机缺少 CLI 时，需要先处理对应问题。

### 数据与隐私

- **Codex**：默认读取当前用户的 `~/.codex`（支持 `CODEX_HOME` 环境变量），跳过内部子代理会话，只索引用户与助手文本。
- **Google Antigravity（Gemini）**：默认读取当前用户的 `~/.gemini/antigravity`（支持 `ANTIGRAVITY_HOME` 环境变量）及其同级 `config/projects/*.json`，跳过内部子代理与思考/工具输出，只索引清洗后的用户提问与助手正文回复。
- 索引、收藏、日志和运行时令牌保存在本工具的 `outputs/`，可能包含敏感对话，**不要上传或分享这个目录**。Git 忽略规则不等于安全保证，分享代码前仍请检查提交内容。

只处理本机可读取的记录；云端或其他机器未同步的对话不会凭空出现。界面会对部分常见密钥格式（含 `sk-...`、`gh..._`、`github_pat_...`、`AIza...`、Bearer 令牌）做显示脱敏，但不保证覆盖所有敏感信息。搜索结果不等于完整备份。Codex 与 Antigravity 数据格式或启动方式未来变化时可能需要适配。

### 测试

```powershell
python -X utf8 selfcheck.py
```

测试完全使用临时合成数据，不写入原聊天数据库。欢迎使用、反馈问题和提出改进建议。

## English

CodeX Project Finder is a local Windows tool for finding conversations stored locally by **Codex** and **Google Antigravity (Gemini)**. When older conversations become difficult to locate in the original UI, filter by source, project, title, or conversation text, preview matched messages, and jump back into the original workspace or session.

Full-text search supports short queries, including a single character or letter. Results are limited to local content that has been indexed; short queries can return many matches. The Recent view searches titles only—switch to full-text search to search message bodies.

### Features

- **Unified dual-source search**: Filter across All Sources, Codex, or Gemini Antigravity with automatic project-list filtering.
- **Recent & Full-text views**: Browse recent conversations and last known chat timestamps; search Chinese/English keywords, single characters, or long excerpts; bookmark favorites locally.
- **Open Codex sessions**: Open in Codex Desktop (`codex://threads/<id>`) or double-click to resume in Codex CLI (`codex resume`) via Windows Terminal.
- **Open Antigravity (Gemini) sessions**: Click to preview; double-click or click **打开 Antigravity** to launch Antigravity Desktop to the associated project (`antigravity://open?project=<project_id>`) and copy the conversation title for quick filtering in the sidebar (Antigravity 2.0 does not currently expose a per-conversation deep link). Includes buttons to open the project folder, copy the title/ID, and optionally resume via `agy --conversation <id>` if `agy` CLI is installed.
- **Read-only & non-destructive migration**: Opens original SQLite databases in read-only mode (`mode=ro`, `query_only=ON`) and maintains a separate local index. Existing `search.sqlite` files upgrade seamlessly without losing prior Codex entries or bookmarks.
- Serves the UI only on loopback (`127.0.0.1`) with a random session token for the local API.

### Getting started

Download the Windows x64 ZIP from [Releases](https://github.com/jkdodin2003/codex-session-finder/releases/latest), extract the entire folder to a writable location, and double-click `CodeXProjectFinder.exe`. Python is bundled; keep the EXE with the extracted files. You need local Codex and/or Antigravity records to search, and Windows Terminal plus the corresponding CLI (`codex` / `agy`) to resume sessions in a terminal.

To run from source, use Python 3.10 or newer with SQLite FTS5 trigram support. From the project directory, run:

```powershell
python -X utf8 app.py --open
```

Initial indexing may take time. Select full-text search for message contents. Missing project paths, conversations open elsewhere, or unavailable CLI installations may prevent resuming a session.

### Privacy

- **Codex**: Reads `~/.codex` by default (supports `CODEX_HOME`), skipping internal subagent threads.
- **Google Antigravity (Gemini)**: Reads `~/.gemini/antigravity` (supports `ANTIGRAVITY_HOME`) and sibling `config/projects/*.json`, skipping internal subagents, thinking traces, and tool outputs.
- Its own index, bookmarks, logs, and runtime token are stored in `outputs/` and may contain private conversation data. **Never publish or share that directory.** The ignore file is not a substitute for reviewing commits.

Only locally available records can be searched. Common key patterns (`sk-...`, `gh..._`, `github_pat_...`, `AIza...`, Bearer tokens) are masked in the UI on a best-effort basis, not as a comprehensive secret scanner. The index is not a full backup. Future Codex or Antigravity data format changes may require updates.

Run `python -X utf8 selfcheck.py` for isolated checks using synthetic data. Contributions and feedback are welcome.

## More Open-Source Developer Tools (`jkdodin2003`)

- **[`win-mac-lan-desk`](https://github.com/jkdodin2003/win-mac-lan-desk)** — Windows + macOS 纯局域网键鼠共享 & 微信图片/截图/文件跨机剪贴板一键套件（Deskflow + SyncClipboard）
- **[`ai-ics-guide`](https://github.com/jkdodin2003/ai-ics-guide)** — AI 工控实战向导桌面软件（Tauri v2），覆盖 PLC / HMI / EPLAN / AutoCAD AI 工作流

**Keywords**: `OpenAI Codex Session Search`, `Codex History Browser`, `Codex CLI Resume`, `Google Antigravity Search`, `Gemini Chat History`, `SQLite FTS5`, `CodeX 历史对话搜索`, `Antigravity 对话查找`.

## License

MIT. See [LICENSE](LICENSE). This independent project is not affiliated with or endorsed by OpenAI or Google.
