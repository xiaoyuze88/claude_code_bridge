from __future__ import annotations

from pathlib import Path


def _make_session(tmp_path: Path, filename: str) -> Path:
    root = tmp_path / "proj"
    cfg = root / ".ccb"
    cfg.mkdir(parents=True)
    session = cfg / filename
    session.write_text("{}", encoding="utf-8")
    return session


def test_codex_comm_find_session_file_prefers_ccb_session_file(tmp_path: Path, monkeypatch) -> None:
    from codex_comm import CodexCommunicator

    session = _make_session(tmp_path, ".codex-session")
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setenv("CCB_SESSION_FILE", str(session))

    comm = object.__new__(CodexCommunicator)
    assert comm._find_session_file() == session


def test_codex_comm_find_session_file_ignores_wrong_filename(tmp_path: Path, monkeypatch) -> None:
    from codex_comm import CodexCommunicator

    session = _make_session(tmp_path, ".gemini-session")
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setenv("CCB_SESSION_FILE", str(session))

    comm = object.__new__(CodexCommunicator)
    assert comm._find_session_file() is None


def test_gemini_comm_find_session_file_prefers_ccb_session_file(tmp_path: Path, monkeypatch) -> None:
    from gemini_comm import GeminiCommunicator

    session = _make_session(tmp_path, ".gemini-session")
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setenv("CCB_SESSION_FILE", str(session))

    comm = object.__new__(GeminiCommunicator)
    assert comm._find_session_file() == session


def test_opencode_comm_find_session_file_prefers_ccb_session_file(tmp_path: Path, monkeypatch) -> None:
    from opencode_comm import OpenCodeCommunicator

    session = _make_session(tmp_path, ".opencode-session")
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setenv("CCB_SESSION_FILE", str(session))

    comm = object.__new__(OpenCodeCommunicator)
    assert comm._find_session_file() == session


def test_codebuddy_comm_find_session_file_prefers_ccb_session_file(tmp_path: Path, monkeypatch) -> None:
    from codebuddy_comm import CodebuddyCommunicator

    session = _make_session(tmp_path, ".codebuddy-session")
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setenv("CCB_SESSION_FILE", str(session))

    comm = object.__new__(CodebuddyCommunicator)
    assert comm._find_session_file() == session


def test_copilot_comm_find_session_file_prefers_ccb_session_file(tmp_path: Path, monkeypatch) -> None:
    from copilot_comm import CopilotCommunicator

    session = _make_session(tmp_path, ".copilot-session")
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setenv("CCB_SESSION_FILE", str(session))

    comm = object.__new__(CopilotCommunicator)
    assert comm._find_session_file() == session


def test_qwen_comm_find_session_file_prefers_ccb_session_file(tmp_path: Path, monkeypatch) -> None:
    from qwen_comm import QwenCommunicator

    session = _make_session(tmp_path, ".qwen-session")
    other = tmp_path / "elsewhere"
    other.mkdir()
    monkeypatch.chdir(other)
    monkeypatch.setenv("CCB_SESSION_FILE", str(session))

    comm = object.__new__(QwenCommunicator)
    assert comm._find_session_file() == session

