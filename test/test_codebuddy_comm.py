from __future__ import annotations

from pathlib import Path

from ccb_protocol import is_done_text, make_req_id
from codebuddy_comm import CodebuddyLogReader


def _write_pane_log(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_capture_state_returns_offset(tmp_path: Path) -> None:
    log_path = tmp_path / "pane.log"
    _write_pane_log(log_path, "hello world\n")

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    state = reader.capture_state()

    assert state["pane_log_path"] == log_path
    assert state["offset"] > 0


def test_capture_state_no_log(tmp_path: Path) -> None:
    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=tmp_path / "nonexistent.log")
    state = reader.capture_state()

    assert state["offset"] == 0


def test_latest_message_extracts_assistant_block(tmp_path: Path) -> None:
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    content = (
        f"CCB_REQ_ID: {req_id}\n"
        f"This is the reply\n"
        f"CCB_DONE: {req_id}\n"
    )
    _write_pane_log(log_path, content)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    message = reader.latest_message()

    assert message is not None
    assert "This is the reply" in message


def test_latest_message_strips_ansi(tmp_path: Path) -> None:
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    content = (
        f"CCB_REQ_ID: {req_id}\n"
        f"\x1b[32mcolored text\x1b[0m\n"
        f"CCB_DONE: {req_id}\n"
    )
    _write_pane_log(log_path, content)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    message = reader.latest_message()

    assert message is not None
    assert "colored text" in message
    assert "\x1b" not in message


def test_latest_message_returns_none_when_no_log(tmp_path: Path) -> None:
    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=tmp_path / "nonexistent.log")
    assert reader.latest_message() is None


def test_wait_for_message_detects_new_content(tmp_path: Path) -> None:
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    _write_pane_log(log_path, "initial content\n")

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    state = reader.capture_state()

    # Append new content with CCB markers
    with log_path.open("a", encoding="utf-8") as f:
        f.write(f"CCB_REQ_ID: {req_id}\nreply text\nCCB_DONE: {req_id}\n")

    message, new_state = reader.wait_for_message(state, timeout=0.5)
    assert message is not None
    assert "reply text" in message
    assert new_state["offset"] > state["offset"]


def test_try_get_message_nonblocking(tmp_path: Path) -> None:
    log_path = tmp_path / "pane.log"
    _write_pane_log(log_path, "content\n")

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    state = reader.capture_state()

    # No new content - should return None immediately
    message, new_state = reader.try_get_message(state)
    assert message is None


def test_latest_conversations_extracts_pairs(tmp_path: Path) -> None:
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    content = (
        f"user prompt here\n"
        f"CCB_REQ_ID: {req_id}\n"
        f"assistant reply here\n"
        f"CCB_DONE: {req_id}\n"
    )
    _write_pane_log(log_path, content)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    pairs = reader.latest_conversations(n=1)

    assert len(pairs) >= 1
    user_msg, assistant_msg = pairs[-1]
    assert "assistant reply here" in assistant_msg


def test_wait_for_events_returns_events(tmp_path: Path) -> None:
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    _write_pane_log(log_path, "")

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    state = reader.capture_state()

    with log_path.open("a", encoding="utf-8") as f:
        f.write(f"prompt\nCCB_REQ_ID: {req_id}\nreply\nCCB_DONE: {req_id}\n")

    events, new_state = reader.wait_for_events(state, timeout=0.5)
    assert len(events) > 0
    roles = [role for role, _ in events]
    assert "assistant" in roles


def test_set_pane_log_path(tmp_path: Path) -> None:
    reader = CodebuddyLogReader(work_dir=tmp_path)
    log_path = tmp_path / "custom.log"
    _write_pane_log(log_path, "test\n")

    reader.set_pane_log_path(log_path)
    assert reader._pane_log_path == log_path


def test_log_truncation_resets_offset(tmp_path: Path) -> None:
    """When log is truncated (smaller than offset), offset should reset."""
    log_path = tmp_path / "pane.log"
    _write_pane_log(log_path, "a" * 1000 + "\n")

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    state = reader.capture_state()
    assert state["offset"] > 500

    # Truncate the log
    _write_pane_log(log_path, "short\n")

    # Should handle truncation gracefully
    message, new_state = reader.try_get_message(state)
    # After truncation, offset resets
    assert new_state["offset"] < state["offset"]


def test_session_file_override_prefers_env(tmp_path: Path, monkeypatch) -> None:
    """CCB_SESSION_FILE env var should be used to find session."""
    from codebuddy_comm import CodebuddyCommunicator

    root = tmp_path / "proj"
    cfg = root / ".ccb"
    cfg.mkdir(parents=True)
    session = cfg / ".codebuddy-session"
    session.write_text("{}", encoding="utf-8")

    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setenv("CCB_SESSION_FILE", str(session))

    comm = object.__new__(CodebuddyCommunicator)
    assert comm._find_session_file() == session


def test_session_file_override_ignores_wrong_filename(tmp_path: Path, monkeypatch) -> None:
    """CCB_SESSION_FILE with wrong filename should be ignored."""
    from codebuddy_comm import CodebuddyCommunicator

    root = tmp_path / "proj"
    cfg = root / ".ccb"
    cfg.mkdir(parents=True)
    session = cfg / ".copilot-session"  # Wrong filename
    session.write_text("{}", encoding="utf-8")

    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setenv("CCB_SESSION_FILE", str(session))

    comm = object.__new__(CodebuddyCommunicator)
    assert comm._find_session_file() is None


# ---------------------------------------------------------------------------
# A1 bug: CodeBuddy TUI bullet prefix + ANSI wrapping
# ---------------------------------------------------------------------------


def test_extract_marker_with_ansi_wrapped_marker(tmp_path: Path) -> None:
    """ANSI color wrapping on CCB_DONE is handled cleanly by _strip_ansi."""
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    ansi_wrapped_done = f"\x1b[1m\x1b[32mCCB_DONE: {req_id}\x1b[0m"
    content = (
        f"CCB_REQ_ID: {req_id}\n"
        f"Here is my answer.\n"
        f"{ansi_wrapped_done}\n"
    )
    _write_pane_log(log_path, content)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    message = reader.latest_message()

    assert message is not None
    assert "Here is my answer." in message


def test_extract_marker_with_ansi_wrapped_req_id(tmp_path: Path) -> None:
    """Both REQ_ID and DONE wrapped in ANSI color — still works after _strip_ansi."""
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    ansi_req = f"\x1b[33mCCB_REQ_ID: {req_id}\x1b[0m"
    ansi_done = f"\x1b[32mCCB_DONE: {req_id}\x1b[0m"
    content = (
        f"{ansi_req}\n"
        f"Here is my answer.\n"
        f"{ansi_done}\n"
    )
    _write_pane_log(log_path, content)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    message = reader.latest_message()

    assert message is not None
    assert "Here is my answer." in message


def test_extract_marker_with_bullet_prefix(tmp_path: Path) -> None:
    """
    A1 bug fix: CodeBuddy TUI renders CCB_DONE as a Markdown list item,
    prepending a bullet (\u25cf U+25CF). The regex must accept this prefix.
    """
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    content = (
        f"CCB_REQ_ID: {req_id}\n"
        f"Here is my answer.\n"
        f"\u25cf CCB_DONE: {req_id}\n"
    )
    _write_pane_log(log_path, content)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    message = reader.latest_message()

    assert message is not None, "reply must be extracted even with bullet-prefixed CCB_DONE"
    assert "Here is my answer." in message


def test_extract_marker_with_bullet_on_both(tmp_path: Path) -> None:
    """Both REQ_ID and DONE have bullet prefix."""
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    content = (
        f"\u25cf CCB_REQ_ID: {req_id}\n"
        f"Here is my answer.\n"
        f"\u25cf CCB_DONE: {req_id}\n"
    )
    _write_pane_log(log_path, content)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    message = reader.latest_message()

    assert message is not None
    assert "Here is my answer." in message


# ---------------------------------------------------------------------------
# B3 回归测试: CodebuddyLogReader 边界情况
# ---------------------------------------------------------------------------


def test_large_log_extracts_last_block(tmp_path: Path) -> None:
    """Large log (many exchanges) — latest_message returns the last block."""
    from ccb_protocol import make_req_id as _make

    log_path = tmp_path / "pane.log"
    # Write 50 request/reply pairs
    lines = []
    last_reply = ""
    for i in range(50):
        rid = _make()
        reply = f"reply number {i}"
        last_reply = reply
        lines.append(f"CCB_REQ_ID: {rid}\n{reply}\nCCB_DONE: {rid}\n")
    _write_pane_log(log_path, "".join(lines))

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    message = reader.latest_message()

    assert message is not None
    assert last_reply in message


def test_partial_reply_no_done_marker(tmp_path: Path) -> None:
    """Log ends mid-reply (no CCB_DONE yet) — latest_message returns partial content."""
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    content = f"CCB_REQ_ID: {req_id}\nPartial answer so far..."
    _write_pane_log(log_path, content)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    message = reader.latest_message()

    assert message is not None
    assert "Partial answer so far..." in message


def test_non_utf8_bytes_handled_gracefully(tmp_path: Path) -> None:
    """Log file with non-UTF-8 bytes — reader must not raise, uses replacement chars."""
    req_id = make_req_id()
    log_path = tmp_path / "pane.log"
    # Write binary content: valid UTF-8 markers + invalid byte sequence in body
    good_prefix = f"CCB_REQ_ID: {req_id}\n".encode("utf-8")
    bad_bytes = b"answer with bad bytes \xff\xfe\x80\n"
    good_suffix = f"CCB_DONE: {req_id}\n".encode("utf-8")
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_bytes(good_prefix + bad_bytes + good_suffix)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    # Should not raise; content with replacement chars returned
    message = reader.latest_message()

    assert message is not None
    assert "answer with bad bytes" in message


def test_empty_log_returns_none(tmp_path: Path) -> None:
    """Empty log file — latest_message returns None (no content)."""
    log_path = tmp_path / "pane.log"
    _write_pane_log(log_path, "")

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    # Empty file has no markers and no content — should return None
    message = reader.latest_message()

    assert message is None


def test_log_with_only_noise_no_markers(tmp_path: Path) -> None:
    """Log with random terminal noise but no CCB markers — returns the stripped text."""
    log_path = tmp_path / "pane.log"
    # No CCB markers — _extract_assistant_blocks falls back to returning entire stripped text
    noise = "\x1b[2J\x1b[H\x1b[?25l some terminal output here \x1b[?25h"
    _write_pane_log(log_path, noise)

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    message = reader.latest_message()

    # Without markers, fall-through returns the non-empty stripped text
    assert message is not None
    assert "some terminal output here" in message


def test_read_new_content_incremental(tmp_path: Path) -> None:
    """try_get_message only reads content added after the captured state."""
    req_id1 = make_req_id()
    req_id2 = make_req_id()
    log_path = tmp_path / "pane.log"

    # Write first exchange
    _write_pane_log(log_path, f"CCB_REQ_ID: {req_id1}\nfirst reply\nCCB_DONE: {req_id1}\n")

    reader = CodebuddyLogReader(work_dir=tmp_path, pane_log_path=log_path)
    state = reader.capture_state()

    # Append second exchange
    with log_path.open("a", encoding="utf-8") as f:
        f.write(f"CCB_REQ_ID: {req_id2}\nsecond reply\nCCB_DONE: {req_id2}\n")

    message, new_state = reader.try_get_message(state)

    assert message is not None
    assert "second reply" in message
    # First reply must NOT appear — we only read the incremental bytes
    assert "first reply" not in message
    assert new_state["offset"] > state["offset"]
