"""Tests for CodeBuddy provider launcher integration.

Validates that CodeBuddy is properly registered in the CCB launcher
(configuration, specs, protocol, session) so `ccb codebuddy` works.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

# Add lib/ to sys.path (same as conftest.py)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))


# ---------------------------------------------------------------------------
# 1. Configuration registration
# ---------------------------------------------------------------------------


def test_codebuddy_in_allowed_providers():
    """CodeBuddy should be in _ALLOWED_PROVIDERS so ccb.config accepts it."""
    from ccb_start_config import _ALLOWED_PROVIDERS

    assert "codebuddy" in _ALLOWED_PROVIDERS


# ---------------------------------------------------------------------------
# 2. Provider specs
# ---------------------------------------------------------------------------


def test_baskd_spec_exists():
    from providers import BASKD_SPEC

    assert BASKD_SPEC.daemon_key == "baskd"
    assert BASKD_SPEC.protocol_prefix == "bask"
    assert BASKD_SPEC.state_file_name == "baskd.json"
    assert BASKD_SPEC.log_file_name == "baskd.log"
    assert BASKD_SPEC.lock_name == "baskd"


def test_bask_client_spec_exists():
    from providers import BASK_CLIENT_SPEC

    assert BASK_CLIENT_SPEC.protocol_prefix == "bask"
    assert BASK_CLIENT_SPEC.session_filename == ".codebuddy-session"
    assert BASK_CLIENT_SPEC.daemon_bin_name == "askd"
    assert BASK_CLIENT_SPEC.daemon_module == "askd.daemon"


# ---------------------------------------------------------------------------
# 3. Protocol wrapping / extraction
# ---------------------------------------------------------------------------


def test_wrap_codebuddy_prompt_contains_markers():
    from baskd_protocol import wrap_codebuddy_prompt

    result = wrap_codebuddy_prompt("hello world", "test-req-123")
    assert "CCB_REQ_ID: test-req-123" in result
    assert "hello world" in result
    assert "CCB_DONE: test-req-123" in result


def test_extract_reply_for_req_simple():
    from baskd_protocol import extract_reply_for_req

    text = "CCB_REQ_ID: req-1\n\nThis is the reply.\n\nCCB_DONE: req-1"
    reply = extract_reply_for_req(text, "req-1")
    assert "This is the reply." in reply


def test_extract_reply_for_req_no_done_marker():
    from baskd_protocol import extract_reply_for_req

    text = "Some text without any CCB markers"
    reply = extract_reply_for_req(text, "req-1")
    # Should still return something via strip_done_text fallback
    assert isinstance(reply, str)


def test_extract_reply_for_req_wrong_req_id():
    from baskd_protocol import extract_reply_for_req
    from ccb_protocol import make_req_id

    # Use real-format req_ids so ANY_DONE_LINE_RE matches
    real_req = make_req_id()
    other_req = make_req_id()
    text = f"CCB_REQ_ID: {real_req}\n\nReply for {real_req}\n\nCCB_DONE: {real_req}"
    reply = extract_reply_for_req(text, other_req)
    # Different req_id with existing done markers — should return empty
    assert reply == ""


# ---------------------------------------------------------------------------
# 4. Session module
# ---------------------------------------------------------------------------


# The following tests require Python 3.10+ (due to str | None syntax in lib modules).
# They are skipped on Python < 3.10 — same constraint as the project itself.

import sys

_py310 = pytest.mark.skipif(sys.version_info < (3, 10), reason="requires Python 3.10+")


@_py310
def test_find_project_session_file_returns_none_for_nonexistent():
    from baskd_session import find_project_session_file

    result = find_project_session_file(Path("/tmp/__ccb_test_nonexistent_dir__"))
    assert result is None


@_py310
def test_compute_session_key_with_mock_session():
    from baskd_session import CodebuddyProjectSession, compute_session_key

    session = CodebuddyProjectSession(
        session_file=Path("/tmp/test"),
        data={"work_dir": "/tmp/test", "ccb_project_id": "abc123"},
    )
    key = compute_session_key(session)
    assert key.startswith("codebuddy:")
    assert "abc123" in key


@_py310
def test_compute_session_key_with_instance():
    from baskd_session import CodebuddyProjectSession, compute_session_key

    session = CodebuddyProjectSession(
        session_file=Path("/tmp/test"),
        data={"work_dir": "/tmp/test", "ccb_project_id": "abc123"},
    )
    key = compute_session_key(session, instance="auth")
    assert key.startswith("codebuddy:auth:")


@_py310
def test_load_project_session_returns_none_for_empty():
    from baskd_session import load_project_session

    result = load_project_session(Path("/tmp/__ccb_test_nonexistent_dir__"))
    assert result is None


@_py310
def test_load_project_session_with_inactive_session(tmp_path: Path):
    from baskd_session import load_project_session

    cfg = tmp_path / ".ccb"
    cfg.mkdir()
    session_file = cfg / ".codebuddy-session"
    session_file.write_text('{"active": false}', encoding="utf-8")

    result = load_project_session(tmp_path)
    assert result is None


@_py310
def test_load_project_session_with_active_session(tmp_path: Path):
    from baskd_session import load_project_session

    cfg = tmp_path / ".ccb"
    cfg.mkdir()
    session_file = cfg / ".codebuddy-session"
    session_file.write_text(
        '{"active": true, "work_dir": "/tmp", "pane_id": "%5"}',
        encoding="utf-8",
    )

    result = load_project_session(tmp_path)
    assert result is not None
    assert result.pane_id == "%5"


# ---------------------------------------------------------------------------
# 5. Log reader (requires Python 3.10+)
# ---------------------------------------------------------------------------


@_py310
def test_log_reader_init_default():
    from codebuddy_comm import CodebuddyLogReader

    reader = CodebuddyLogReader(work_dir=Path.cwd())
    state = reader.capture_state()
    assert "offset" in state


@_py310
def test_log_reader_no_log():
    from codebuddy_comm import CodebuddyLogReader

    reader = CodebuddyLogReader(work_dir=Path("/tmp/__nonexistent__"), pane_log_path=None)
    state = reader.capture_state()
    assert state["offset"] == 0


# ---------------------------------------------------------------------------
# 6. Adapter registration (requires Python 3.10+)
# ---------------------------------------------------------------------------


@_py310
def test_codebuddy_adapter_in_registry():
    from askd.adapters.codebuddy import CodebuddyAdapter

    adapter = CodebuddyAdapter()
    assert adapter.key == "codebuddy"
    assert adapter.session_filename == ".codebuddy-session"


@_py310
def test_codebuddy_adapter_spec():
    from askd.adapters.codebuddy import CodebuddyAdapter
    from providers import BASKD_SPEC

    adapter = CodebuddyAdapter()
    assert adapter.spec == BASKD_SPEC


@_py310
def test_codebuddy_adapter_load_session_returns_none():
    from askd.adapters.codebuddy import CodebuddyAdapter

    adapter = CodebuddyAdapter()
    result = adapter.load_session(Path("/tmp/__ccb_test_nonexistent_dir__"))
    assert result is None


@_py310
def test_codebuddy_adapter_compute_session_key_fallback():
    from askd.adapters.codebuddy import CodebuddyAdapter

    adapter = CodebuddyAdapter()
    key = adapter.compute_session_key(None)
    assert key == "codebuddy:unknown"
