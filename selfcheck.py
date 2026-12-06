"""最小可运行回归检查。所有测试文件在本项目 outputs 内，原聊天数据库不参与写入。"""
import json
from pathlib import Path
import tempfile
import sqlite3
import threading
import urllib.error
import urllib.request
from types import SimpleNamespace
from unittest.mock import patch
import app


def run():
    app.OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="selfcheck-", dir=app.OUTPUT) as directory:
        root = Path(directory).resolve()
        assert root.is_relative_to(app.OUTPUT.resolve())
        database = root / "search.sqlite"
        app.initialize(database)
        a = "11111111-1111-4111-8111-111111111111"
        b = "22222222-2222-4222-8222-222222222222"
        quote = "示例文字\n\n测试 8500 元 压力参数设置"
        with app.connect(database) as db:
            for id_, title in ((a, "示例项目甲"), (b, "示例项目乙")):
                db.execute(
                    "INSERT INTO threads(id,title,cwd,project,updated,archived,rollout) VALUES(?,?,?,?,?,?,?)",
                    (id_, title, str(root), "测试项目", 1, int(id_ == b), ""),
                )
                app.put_entry(db, id_, "metadata", "meta", title)
            app.put_entry(db, a, "reply", "assistant", quote, 2, "final_answer")
            app.put_entry(db, a, "user", "user", "USB / RS485 通讯 50% 参数_表", 1)
            app.put_entry(db, b, "reply", "assistant", "8500 只是历史参考", 3)
            app.put_entry(db, b, "tool", "assistant", "安全显示 sk-123456789012345678901234 AIzaSyDummyKeyValue1234567890123456789", 4)
        assert app.search_threads(database, "8500 压力")["results"][0]["id"] == a
        assert app.search_threads(database, "示例项目乙")["results"][0]["id"] == b
        assert not app.search_threads(database, "示例项目乙", archived=False)["results"]
        assert app.search_threads(database, "USB 8500")["total"] == 1  # 关键词可以分别命中不同消息。
        assert app.search_threads(database, "U")["total"] >= 1
        assert app.search_threads(database, "压")["total"] >= 1
        assert app.search_threads(database, "50%")["total"] == 1
        assert app.search_threads(database, "参数_表")["total"] == 1
        assert not app.search_threads(database, "' OR 1=1 --")["results"]
        assert app.detail(database, a, "压力")["messages"][0]["text"] == quote
        assert app.search_threads(database, "SK-123456789012345678901234")["total"] == 0
        assert app.search_threads(database, "AIzaSyDummyKeyValue1234567890123456789")["total"] == 0
        with app.connect(database) as db:
            db.execute("UPDATE threads SET favorite=1 WHERE id=?", (a,))
            app.put_entry(db, a, "reply", "assistant", quote + " 支持回放", 3, "final_answer")
        assert app.search_threads(database, favorites=True)["total"] == 1
        assert app.search_threads(database, "回放")["total"] == 1
        assert app.normalize("25\n ms") == "25 ms"
        assert app.display_title("# Files mentioned by the user:\n\n## 控制器需求.docx: D:/x.docx", "") == "控制器需求.docx"
        long_quote = "完整原话 " * 40
        assert app.query_terms(long_quote) == [app.normalize(long_quote)]

        # 旧版 search.sqlite（无 source/project_id 列）无损迁移检查。
        legacy_db = root / "legacy.sqlite"
        old = sqlite3.connect(legacy_db)
        try:
            old.executescript("""
                CREATE TABLE threads(
                    id TEXT PRIMARY KEY, title TEXT NOT NULL, cwd TEXT NOT NULL,
                    project TEXT NOT NULL, updated REAL NOT NULL, archived INTEGER NOT NULL,
                    favorite INTEGER NOT NULL DEFAULT 0, rollout TEXT NOT NULL,
                    native_cursor INTEGER NOT NULL DEFAULT -1, file_offset INTEGER NOT NULL DEFAULT 0,
                    file_signature TEXT NOT NULL DEFAULT '', indexed INTEGER NOT NULL DEFAULT 0);
            """)
            old.execute(
                "INSERT INTO threads(id,title,cwd,project,updated,archived,favorite,rollout) VALUES(?,?,?,?,?,?,?,?)",
                (a, "旧版收藏", str(root), "旧项目", 10, 0, 1, ""),
            )
            old.commit()
        finally:
            old.close()
        app.initialize(legacy_db)
        with app.connect(legacy_db, readonly=True) as migrated:
            row = migrated.execute("SELECT favorite, source, project_id FROM threads WHERE id=?", (a,)).fetchone()
            assert row["favorite"] == 1 and row["source"] == "codex" and row["project_id"] == ""

        # 反重力路径、pbtxt 解码、时间戳和用户输入清洗检查。
        assert app.file_uri_to_path("file:///d%3A/sample_workspace") == str(Path("D:/sample_workspace"))
        assert app.file_uri_to_path("file:///d%3A/%E7%A4%BA%E4%BE%8B%E9%A1%B9%E7%9B%AE") == str(Path("D:/示例项目"))
        assert app.file_uri_to_path("file://remote-host/share/proj") == ""
        assert app.decode_pbtxt_string(r'\344\270\255\346\226\207 \"标题\"') == '中文 "标题"'
        assert app.timestamp("2026-11-14 03:03:54.0719842+00:00") > 1700000000
        assert app.timestamp("0001-01-01 00:00:00+00:00") == 0
        assert app.timestamp(1794920700152761900) > 1700000000
        assert app.clean_antigravity_user_text("<USER_REQUEST>\n帮我看一下示例图纸\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\nThe current local time is: 2026\n</ADDITIONAL_METADATA>") == "帮我看一下示例图纸"
        assert app.clean_antigravity_user_text("<USER_REQUEST>\n\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\nThe user has uploaded 2 image(s)\n</ADDITIONAL_METADATA>") == ""

        logfile = root / "rollout.jsonl"
        objects = [
            {"timestamp": "2026-10-05T10:00:00Z", "type": "response_item", "payload": {"type": "function_call_output", "output": "不要索引工具输出8500"}},
            {"timestamp": "2026-10-05T10:00:01Z", "type": "response_item", "payload": {"type": "message", "id": "real", "role": "assistant", "content": [{"type": "output_text", "text": "真实回复 压力8500"}]}},
        ]
        logfile.write_bytes(b"".join(json.dumps(obj, ensure_ascii=False).encode() + b"\n" for obj in objects) + b'{"type":"response_item"')
        items = list(app.legacy_messages(logfile))
        assert len([message for _, message in items if message]) == 1
        offset = items[-1][0]
        assert offset < logfile.stat().st_size
        assert not list(app.legacy_messages(logfile, offset))  # 不完整末行不误吞。
        readonly = app.connect(database, readonly=True)
        try:
            readonly.execute("DELETE FROM threads")
            raise AssertionError("只读连接不应允许删除")
        except sqlite3.OperationalError:
            pass
        finally:
            readonly.close()

        # 最小双源验证：Codex + 谷歌反重力（首次同步、最新改名、子代理过滤、增量消息、收藏保留）。
        source = root / "home"
        source.mkdir()
        state = sqlite3.connect(source / "state_5.sqlite")
        state.executescript("""CREATE TABLE projects(id TEXT,name TEXT);
            CREATE TABLE threads(id TEXT,title TEXT,cwd TEXT,rollout_path TEXT,updated_at INTEGER,
            archived INTEGER,first_user_message TEXT,project_id TEXT,preview TEXT,source TEXT,agent_path TEXT);""")
        state.execute("INSERT INTO threads VALUES(?,?,?,?,?,?,?,?,?,?,?)", (a, "旧名称", str(root), str(logfile), 1, 0, "测试首条", None, "", "vscode", None))
        state.commit()
        (source / "session_index.jsonl").write_text(json.dumps({"id": a, "thread_name": "示例项目甲"}, ensure_ascii=False) + "\n", "utf-8")
        native = sqlite3.connect(source / "thread_history_1.sqlite")
        native.executescript("""CREATE TABLE thread_history_projection_state(thread_id TEXT,next_rollout_byte_offset INTEGER);
            CREATE TABLE thread_items(thread_id TEXT,item_id TEXT,item_type TEXT,item_json TEXT,created_at_ms INTEGER,updated_at_ordinal INTEGER);""")
        native.execute("INSERT INTO thread_history_projection_state VALUES(?,0)", (a,))
        native.execute("INSERT INTO thread_items VALUES(?,?,?,?,?,?)", (a, "real", "agentMessage", json.dumps({"text": "真实回复 压力8500", "phase": "final_answer"}, ensure_ascii=False), 1791194401000, 10))
        native.commit()

        # 反重力隔离源库。
        gemini_root = root / ".gemini"
        ag_home = gemini_root / "antigravity"
        ag_home.mkdir(parents=True)
        ag_proj_dir = gemini_root / "config" / "projects"
        ag_proj_dir.mkdir(parents=True)
        ag_proj_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        ag_folder = root / "反重力示例项目"
        ag_folder.mkdir()
        (ag_proj_dir / f"{ag_proj_id}.json").write_text(
            json.dumps({"id": ag_proj_id, "name": "反重力工程", "projectResources": {"resources": [{"folderUri": ag_folder.as_uri()}]}}, ensure_ascii=False),
            "utf-8",
        )
        ag_id = "44444444-4444-4444-8444-444444444444"
        ag_arch_id = "55555555-5555-4555-8555-555555555555"
        ag_sub_id = "66666666-6666-4666-8666-666666666666"
        ag_db = sqlite3.connect(ag_home / "conversation_summaries.db")
        ag_db.executescript("""
            CREATE TABLE conversation_summaries(
                conversation_id TEXT PRIMARY KEY, title TEXT, preview TEXT, step_count INTEGER,
                last_modified_time TEXT, workspace_uris TEXT, project_id TEXT,
                parent_conversation_id TEXT, nesting_depth INTEGER, last_user_input_time TEXT);
            CREATE TABLE conversations_fts(
                conversation_id TEXT, chunk_index INTEGER, title TEXT, project TEXT, archived INTEGER);
        """)
        ag_db.execute(
            "INSERT INTO conversation_summaries VALUES(?,?,?,?,?,?,?,?,?,?)",
            (ag_id, "旧反重力标题", "示例模块", 10, "2026-12-05 12:30:00.1234567+00:00", json.dumps([ag_folder.as_uri()]), ag_proj_id, "", 0, "2026-12-05 12:25:00.0000000+00:00"),
        )
        ag_db.execute(
            "INSERT INTO conversation_summaries VALUES(?,?,?,?,?,?,?,?,?,?)",
            (ag_arch_id, "已归档反重力对话", "归档摘要", 2, "2026-11-15 08:00:00+00:00", "", "outside-of-project", "", 0, "2026-11-15 07:55:00+00:00"),
        )
        ag_db.execute(
            "INSERT INTO conversation_summaries VALUES(?,?,?,?,?,?,?,?,?,?)",
            (ag_sub_id, "内部子代理不应出现", "子代理", 5, "2026-12-05 12:35:00+00:00", json.dumps([ag_folder.as_uri()]), ag_proj_id, ag_id, 1, "2026-12-05 12:35:00+00:00"),
        )
        ag_db.execute("INSERT INTO conversations_fts VALUES(?,?,?,?,?)", (ag_id, -1, "旧反重力标题", "反重力工程", 0))
        ag_db.execute("INSERT INTO conversations_fts VALUES(?,?,?,?,?)", (ag_arch_id, -1, "已归档反重力对话", "", 1))
        ag_db.commit()

        ann_dir = ag_home / "annotations"
        ann_dir.mkdir()
        (ann_dir / f"{ag_id}.pbtxt").write_text('title:"示例反重力仿真项目"  pinned:true\n', "utf-8")
        (ann_dir / f"{ag_arch_id}.pbtxt").write_text('title:"已归档反重力对话"  archived:true\n', "utf-8")

        ag_logs = ag_home / "brain" / ag_id / ".system_generated" / "logs"
        ag_logs.mkdir(parents=True)
        ag_transcript = ag_logs / "transcript_full.jsonl"
        ag_records = [
            {"step_index": 0, "source": "USER_EXPLICIT", "type": "USER_INPUT", "created_at": "2026-12-05T12:20:00Z", "content": "<USER_REQUEST>\n300W 示例电源控制器 参数配置\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\n不应被误索引的本地时间\n</ADDITIONAL_METADATA>"},
            {"step_index": 1, "source": "USER_EXPLICIT", "type": "USER_INPUT", "created_at": "2026-12-05T12:21:00Z", "content": "<USER_REQUEST>\n\n</USER_REQUEST>\n<ADDITIONAL_METADATA>\nThe user has uploaded 3 image(s)\n</ADDITIONAL_METADATA>"},
            {"step_index": 2, "source": "MODEL", "type": "GENERIC", "created_at": "2026-12-05T12:22:00Z", "content": "工具输出不应被索引_TOOL_NOISE_999"},
            {"step_index": 3, "source": "MODEL", "type": "PLANNER_RESPONSE", "created_at": "2026-12-05T12:23:00Z", "thinking": "内部思考不应被索引_THINK_NOISE_888", "tool_calls": [{"name": "run_command"}]},
            {"step_index": 4, "source": "MODEL", "type": "PLANNER_RESPONSE", "created_at": "2026-12-05T12:25:00Z", "thinking": "思考不入库", "content": "已完成 DEMO-300W-CTRL 参数校验，采样周期 2.5ms。"},
        ]
        ag_transcript.write_bytes(b"".join(json.dumps(obj, ensure_ascii=False).encode() + b"\n" for obj in ag_records) + b'{"step_index":5,"type":"USER_INPUT"')
        ag_arch_logs = ag_home / "brain" / ag_arch_id / ".system_generated" / "logs"
        ag_arch_logs.mkdir(parents=True)
        (ag_arch_logs / "transcript_full.jsonl").write_bytes(
            json.dumps({"step_index": 0, "type": "USER_INPUT", "created_at": "2026-11-15T07:55:00Z", "content": "<USER_REQUEST>\n归档测试关键字_AG_ARCH\n</USER_REQUEST>"}, ensure_ascii=False).encode() + b"\n"
        )

        isolated = root / "indexed.sqlite"
        indexer = app.Indexer(source, isolated, antigravity_home=ag_home)
        indexer.lock.acquire()
        indexer.run()
        assert not indexer.status["errors"], indexer.status["errors"]
        assert app.search_threads(isolated, "示例项目甲 压力")["total"] == 1
        assert app.search_threads(isolated, "300W 采样周期", source="antigravity")["total"] == 1
        assert app.search_threads(isolated, "300W 采样周期", source="codex")["total"] == 0
        assert app.search_threads(isolated, "TOOL_NOISE_999")["total"] == 0
        assert app.search_threads(isolated, "THINK_NOISE_888")["total"] == 0
        assert app.search_threads(isolated, "不应被误索引的本地时间")["total"] == 0
        assert app.search_threads(isolated, "内部子代理不应出现")["total"] == 0
        assert app.search_threads(isolated, "AG_ARCH", archived=True, source="antigravity")["total"] == 1
        assert app.search_threads(isolated, "AG_ARCH", archived=False, source="antigravity")["total"] == 0
        ag_detail = app.detail(isolated, ag_id, "采样周期", home=source, antigravity_home=ag_home)
        assert ag_detail["thread"]["title"] == "示例反重力仿真项目"
        assert ag_detail["thread"]["source"] == "antigravity"
        assert ag_detail["thread"]["project_id"] == ag_proj_id
        assert len(ag_detail["messages"]) == 1 and "DEMO-300W-CTRL" in ag_detail["messages"][0]["text"]

        with app.connect(isolated) as db:
            db.execute("UPDATE threads SET favorite=1 WHERE id IN (?,?)", (a, ag_id))
            assert db.execute("SELECT count(*) FROM entries WHERE thread_id=? AND role='assistant'", (a,)).fetchone()[0] == 1
        state.execute("UPDATE threads SET updated_at=2")
        state.commit()
        native.execute("UPDATE thread_items SET updated_at_ordinal=20,item_json=?", (json.dumps({"text": "真实回复 压力8500 增量PID", "phase": "final_answer"}, ensure_ascii=False),))
        native.commit()
        # 补全上一轮末行后，Codex 与反重力增量解析都不能丢新消息，且收藏保留。
        logfile.write_bytes(logfile.read_bytes() + b',"payload":{"type":"message","id":"new","role":"user","content":[{"text":"NEW-INCREMENTAL"}]}}\n')
        ag_transcript.write_bytes(ag_transcript.read_bytes() + b',"created_at":"2026-12-05T12:28:00Z","content":"<USER_REQUEST>AG-INCREMENTAL-OK</USER_REQUEST>"}\n')
        indexer.lock.acquire()
        indexer.run()
        assert app.search_threads(isolated, "new-incremental", favorites=True, source="codex")["total"] == 1
        assert app.search_threads(isolated, "增量PID")["total"] == 1
        assert app.search_threads(isolated, "AG-INCREMENTAL-OK", favorites=True, source="antigravity")["total"] == 1

        # 实时最近对话：新开 Codex 与新开反重力对话在未跑全文索引前都应立刻出现。
        fresh = "33333333-3333-4333-8333-333333333333"
        fresh_ag = "77777777-7777-4777-8777-777777777777"
        folder = root / "中文项目 With Spaces"
        folder.mkdir()
        state.execute("INSERT INTO threads VALUES(?,?,?,?,?,?,?,?,?,?,?)", (fresh, "刚刚新开的会话", "\\\\?\\" + str(folder), str(logfile), 1791194500, 0, "", None, "", "vscode", None))
        state.commit()
        native.execute("ALTER TABLE thread_items ADD rollout_ordinal INTEGER DEFAULT 0")
        native.execute("ALTER TABLE thread_items ADD completed_at_ms INTEGER")
        native.execute("INSERT INTO thread_items VALUES(?,?,?,?,?,?,?,?)", (fresh, "latest", "agentMessage", "{}", 1791194499000, 10, 10, 1791194500123))
        native.commit()
        ag_db.execute(
            "INSERT INTO conversation_summaries VALUES(?,?,?,?,?,?,?,?,?,?)",
            (fresh_ag, "刚刚新开的反重力对话", "新反重力", 1, "2026-12-06 00:00:00+00:00", json.dumps([ag_folder.as_uri()]), ag_proj_id, "", 0, "2026-12-05 23:59:00+00:00"),
        )
        ag_db.commit()

        result = app.recent_threads(source, isolated, "新开的会话")["results"]
        assert len(result) == 1 and result[0]["id"] == fresh and result[0]["source"] == "codex"
        assert result[0]["last_chat"] == 1791194500.123 and result[0]["indexed"] == 0
        ag_recent = app.recent_threads(source, isolated, "新开的反重力", source="antigravity", antigravity_home=ag_home)["results"]
        assert len(ag_recent) == 1 and ag_recent[0]["id"] == fresh_ag and ag_recent[0]["source"] == "antigravity"
        assert ag_recent[0]["last_chat"] > 1700000000 and ag_recent[0]["indexed"] == 0
        all_recent = app.recent_threads(source, isolated, source="all", antigravity_home=ag_home)["results"]
        assert all_recent[0]["id"] == fresh_ag
        assert app.detail(isolated, fresh, home=source, antigravity_home=ag_home)["thread"]["title"] == "刚刚新开的会话"
        assert app.detail(isolated, fresh_ag, home=source, antigravity_home=ag_home)["thread"]["title"] == "刚刚新开的反重力对话"

        # 打开链接与 CLI 命令构造验证。
        assert app.antigravity_open_url(ag_proj_id) == "antigravity://open?project=" + ag_proj_id
        assert app.antigravity_open_url("outside-of-project") == "antigravity://open"
        assert app.antigravity_open_url("") == "antigravity://open"
        terminal = root / "mock-wt.exe"
        cli = root / "mock-codex.exe"
        agy = root / "mock-agy.exe"
        terminal.touch()
        cli.touch()
        agy.touch()
        argv = app.cli_command(source, fresh, terminal, cli)
        assert argv == [str(terminal), "-w", "CodexChats", "new-tab", "-d", str(folder), "--title", "Codex CLI", str(cli), "resume", "-C", str(folder), fresh]
        ag_argv = app.antigravity_cli_command(ag_home, ag_id, terminal, agy)
        assert ag_argv == [str(terminal), "-w", "AntigravityChats", "new-tab", "-d", str(ag_folder), "--title", "Antigravity CLI", str(agy), "--conversation", ag_id]

        # HTTP API 鉴权、来源筛选与双源打开检查。
        with app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler) as server:
            server.token = "fixture-local-token"
            server.indexer = SimpleNamespace(home=source, antigravity_home=ag_home, database=isolated, status=indexer.status)
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()

            def post_req(path, payload_obj, token=None, origin=None):
                headers = {"Content-Type": "application/json"}
                if token:
                    headers["X-Project-Finder-Token"] = token
                if origin:
                    headers["Origin"] = origin
                payload = json.dumps(payload_obj).encode()
                url = f"http://127.0.0.1:{server.server_port}{path}"
                try:
                    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(url, payload, headers), timeout=3) as r:
                        return r.status, json.loads(r.read().decode("utf-8"))
                except urllib.error.HTTPError as e:
                    return e.code, {}

            def get_req(path, token=None):
                headers = {"X-Project-Finder-Token": token} if token else {}
                url = f"http://127.0.0.1:{server.server_port}{path}"
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(url, headers=headers), timeout=3) as r:
                    return r.status, json.loads(r.read().decode("utf-8"))

            try:
                with patch.object(app, "open_cli_chat") as launch, patch.object(app, "open_antigravity_chat") as ag_open:
                    assert post_req("/api/open-cli", {"id": fresh, "cwd": "IGNORED"})[0] == 403
                    assert post_req("/api/open-cli", {"id": fresh}, server.token, "https://example.invalid")[0] == 403
                    launch.assert_not_called()
                    assert post_req("/api/open-cli", {"id": fresh}, server.token)[0] == 200
                    launch.assert_called_once_with(source, fresh)

                    code, body = post_req("/api/open", {"id": ag_id}, server.token)
                    assert code == 200 and body["source"] == "antigravity" and body["direct"] is False
                    ag_open.assert_called_once_with(ag_id, ag_proj_id)

                    code, st = get_req("/api/status?source=all", server.token)
                    assert code == 200 and st["codex_chats"] == 1 and st["antigravity_chats"] == 2
                    code, fav = post_req("/api/favorite", {"id": fresh_ag, "value": True}, server.token)
                    assert code == 200 and fav["ok"] is True
            finally:
                server.shutdown()
                worker.join(3)

        for bad in ("not-a-uuid", b):
            try:
                app.cli_command(source, bad, terminal, cli)
            except ValueError:
                pass
            else:
                raise AssertionError("不应为未知或错误 ID 打开 CLI")
        try:
            app.antigravity_cli_command(ag_home, ag_id, terminal, None)
        except ValueError:
            pass
        else:
            raise AssertionError("缺少 agy 时应明确报错")
        state.execute("UPDATE threads SET cwd=? WHERE id=?", (str(root / "not-found"), fresh))
        state.commit()
        try:
            app.cli_command(source, fresh, terminal, cli)
        except ValueError:
            pass
        else:
            raise AssertionError("不应为缺失项目目录打开 CLI")
        ag_db.close()
        native.close()
        state.close()
    print("PASS: Codex 与谷歌反重力双源搜索/收藏/增量索引/迁移；实时标题及最后聊天时间；CLI/桌面端打开与错误输入拒绝")


if __name__ == "__main__":
    run()
