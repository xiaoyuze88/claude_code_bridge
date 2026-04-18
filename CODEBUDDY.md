# CODEBUDDY.md

This file provides guidance to CodeBuddy Code when working with code in this repository.

## Project Overview

CCB (Claude Code Bridge) is a multi-AI collaboration tool that orchestrates multiple AI coding assistants (Claude, Codex, Gemini, OpenCode, Droid, Copilot, CodeBuddy, Qwen) in split-pane terminals using WezTerm or tmux. Version tracked in `ccb` script's `VERSION` variable.

**Language:** Python 3.10+ (no build system, no package manager, no requirements.txt)
**License:** AGPL-3.0

## Development Commands

```bash
# Run all tests
pytest test/ -v --tb=short

# Run a single test file
pytest test/test_ccb_protocol.py -v

# Run a single test function
pytest test/test_ccb_protocol.py::test_function_name -v

# Syntax check (what CI does)
python -m compileall -q lib bin ccb

# Install locally
./install.sh install

# Windows: skip tmux tests
pytest test/ -v --tb=short -k "not tmux"
```

No linting, formatting, or type-checking is configured. CI only runs `compileall` + `pytest`.

## Architecture

### Entry Points

- **`ccb`** — Unified launcher (~197KB). Parses CLI args, detects terminal backend (WezTerm/tmux), creates sessions, launches AI CLIs in split panes. Also handles `update`, `uninstall`, `reinstall`.
- **`bin/ask`** — Unified ask command. Routes messages to provider-specific daemons (cask/gask/oask/dask/lask/hask/bask/qask). Supports async (default), foreground, and notify modes.
- **`bin/askd`** — Daemon launcher. Starts TCP socket server for background request processing.
- **`bin/ccb-ping`** / **`bin/pend`** — Provider connectivity check and reply fetching.
- **`bin/maild`** — Email-to-AI gateway daemon.

### lib/ Module Layers

**Terminal Layer** — `terminal.py` is the backbone: abstract `TerminalBackend` with `TmuxBackend` and `WeztermBackend` implementations. All pane management goes through here.

**Communication Layer** — Per-provider modules that read AI session data and inject prompts:
- `claude_comm.py` — reads `~/.claude/projects/<key>/<session>.jsonl`
- `codex_comm.py` — reads `~/.codex/sessions/` JSONL logs, FIFO-based sending
- `gemini_comm.py` — reads `~/.gemini/tmp/` session JSON files
- `opencode_comm.py` — reads SQLite session DB
- `droid_comm.py`, `copilot_comm.py`, `codebuddy_comm.py`, `qwen_comm.py`

**Protocol Layer** — `ccb_protocol.py` defines `CCB_REQ_ID`, `CCB_BEGIN`, `CCB_DONE` markers used for request/response wrapping and reply extraction. Each provider has its own `*_protocol.py` (prompt wrapping, completion markers) and `*_session.py` (pane finding, sending, reply reading).

**Daemon Infrastructure** — `askd_server.py` (TCP socket server), `askd_client.py`, `askd_rpc.py`, `askd_runtime.py`, and `askd/` subdirectory with daemon entry point, adapter registry, and per-provider adapters.

**Configuration** — `ccb_config.py` (WSL/Windows/native detection), `ccb_start_config.py` (parses `ccb.config`), `providers.py` (provider specs: daemon keys, protocol prefixes, session filenames, env vars, multi-instance support like `codex:auth`).

**Session Management** — `session_utils.py`, `session_file_watcher.py` (watchdog or polling), `claude_session_resolver.py`, `pane_registry.py` (maps pane IDs to project/session metadata in `~/.ccb/run/`), `project_id.py` (SHA-256 hash of normalized working directory path).

**Infrastructure** — `process_lock.py` (per-provider locking), `worker_pool.py` (thread pool), `completion_hook.py`, `format_guardrails.py` (code fence enforcement), `compat.py` (Windows encoding), `i18n.py` (English/Chinese), `env_utils.py`, `cli_output.py`.

**Submodules:**
- `lib/askd/` — Daemon framework with adapter dispatch
- `lib/mail/` — IMAP/SMTP email integration with TUI
- `lib/memory/` — Context transfer and session parsing (deduper, formatter, parser, transfer, types)
- `lib/web/` — Simple web UI (auth, routes, templates)

**MCP:** `mcp/ccb-delegation/server.py` — Model Context Protocol server for Droid delegation.

### Data Flow

1. `ccb` reads `ccb.config`, detects terminal, creates layout, launches AI CLIs in panes, registers panes in `~/.ccb/run/`
2. `ask <provider> <msg>` connects to provider's askd daemon (TCP localhost). Daemon wraps prompt with `CCB_REQ_ID`/`CCB_DONE` markers, injects into terminal pane, monitors session file for completion marker
3. `pend <provider>` reads session data, extracts reply between `CCB_BEGIN`/`CCB_DONE`, strips protocol noise

### Provider Naming Convention

Each provider has a short prefix used throughout:
- **c** = Codex (cask, caskd, caskd_protocol, caskd_session)
- **g** = Gemini (gask, gaskd, ...)
- **o** = OpenCode (oask, oaskd, ...)
- **l** = Claude (lask, laskd, ...)
- **d** = Droid (dask, daskd, ...)
- **h** = Copilot (hask, haskd, ...)
- **b** = CodeBuddy (bask, baskd, ...)
- **q** = Qwen (qask, qaskd, ...)

### Skills System

Skill definitions live in `claude_skills/`, `codex_skills/`, `droid_skills/`. Skills use role names (designer, inspiration, reviewer, executor) which resolve to providers via the role assignment table.

### Role Assignments (config/claude-md-ccb.md)

| Role | Provider | Description |
|------|----------|-------------|
| `designer` | `claude` | Planner and architect |
| `inspiration` | `gemini` | Creative brainstorming (unreliable — never blindly follow) |
| `reviewer` | `codex` | Scored quality gate using rubrics in config/agents-md-ccb.md |
| `executor` | `claude` | Code implementation |

### Key Runtime Paths

- `~/.ccb/run/` — Pane registry and runtime state
- `~/.claude/projects/<key>/` — Claude session JSONL files
- `~/.codex/sessions/` — Codex session JSONL logs
- `~/.gemini/tmp/` — Gemini session JSON files

## Testing Conventions

- Test framework: pytest
- `test/conftest.py` adds `lib/` to `sys.path`
- System-level tests are shell scripts in `test/` (e.g., `system_ccb_daemon.sh`)
- CI matrix: Ubuntu/Windows/macOS x Python 3.10/3.11/3.12

## CodeBuddy CLI Provider

CCB supports launching and managing CodeBuddy CLI as a provider, similar to Droid and Copilot. CodeBuddy uses pane-log based communication (no structured JSONL session logs).

### Usage

```bash
# Launch codebuddy as anchor provider (current pane)
ccb -a codebuddy

# Launch codebuddy in current pane (single provider)
ccb codebuddy

# Launch codebuddy in split pane with another provider
ccb codex codebuddy
ccb claude codebuddy

# Resume an existing codebuddy session (from .codebuddy-session file)
ccb -r codebuddy

# Check connectivity
ccb-ping codebuddy

# Send a message (async, returns immediately)
ask codebuddy "your prompt here"

# Send a message (foreground, waits for response)
ask codebuddy "your prompt here" --foreground

# Fetch pending reply
pend codebuddy
```

### Session File

`.codebuddy-session` is written to the project's `.ccb/` directory with:
- `pane_id`: tmux pane ID (e.g., `%4`)
- `pane_title_marker`: Title marker for pane discovery (e.g., `CCB-Codebuddy-<project_id>`)
- `pane_log_path`: Path to tmux pipe-pane log (e.g., `~/.cache/ccb/projects/<id>/pane-logs/tmux/pane-N.log`)
- `runtime_dir`: Temporary runtime directory
- `start_cmd`: Full command used to start codebuddy

### Architecture

- **Launcher** (`ccb`): Manages tmux/WezTerm panes, sets up `pipe-pane` logging, writes session file
- **Daemon** (`baskd`): TCP server routing messages via `CodebuddyAdapter`
- **Comm** (`codebuddy_comm.py`): `CodebuddyLogReader` reads pane log, `CodebuddyCommunicator` handles session health
- **Protocol** (`baskd_protocol.py`): Wraps prompts with `CCB_REQ_ID`, extracts replies via `CCB_DONE` markers
- **Session** (`baskd_session.py`): `CodebuddyProjectSession` manages pane lifecycle

### CodeBuddy-Specific Files

| File | Purpose |
|------|---------|
| `lib/codebuddy_comm.py` | Log reader and communicator |
| `lib/baskd_protocol.py` | Prompt wrapping and reply extraction |
| `lib/baskd_session.py` | Session management and pane lifecycle |
| `lib/askd/adapters/codebuddy.py` | Daemon adapter |
| `bin/bask` | Daemon entry (linked as `baskd`) |

### Known Limitations

- **`ask codebuddy` response capture**: The `tmux pipe-pane` mechanism captures raw PTY bytes, but CCB protocol markers (`CCB_REQ_ID`, `CCB_DONE`) are rendered inside CodeBuddy's TUI as ANSI-colored text. The ANSI stripping in `CodebuddyLogReader._strip_ansi()` removes these markers along with all other ANSI sequences, making response capture unreliable. This is a fundamental limitation of the TTY pipe approach with full-screen TUI applications.
- **WezTerm mode**: WezTerm does not expose a stream capture API equivalent to `pipe-pane`. The log path is still written to session files but no actual capture occurs.

## Async Guardrail (CRITICAL)

When running `ask` and the output contains `[CCB_ASYNC_SUBMITTED`:
1. Reply with exactly: `<Provider> processing...`
2. End turn immediately — do not poll, sleep, call `pend`, or add follow-up text
3. Wait for completion hook or user to deliver results

Violating this causes duplicate requests and wasted resources.
