#!/usr/bin/env bash
# test/e2e/codebuddy_smoke.sh
# E2E smoke test for CodeBuddy provider.
#
# Usage:
#   bash test/e2e/codebuddy_smoke.sh
#
# Requires:
#   - tmux session with CodeBuddy already running (`ccb codebuddy`)
#   - .ccb/.codebuddy-session written and active
#   - python3.10 available
#   - Run from repo root: cd /path/to/claude_code_bridge
#
# Exit codes: 0 = all passed, 1 = one or more failed

set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PYTHON="${PYTHON:-python3.10}"
PASS=0
FAIL=0
SKIP=0

# ── helpers ──────────────────────────────────────────────────────────────────

green()  { printf '\033[32m%s\033[0m\n' "$*"; }
red()    { printf '\033[31m%s\033[0m\n' "$*"; }
yellow() { printf '\033[33m%s\033[0m\n' "$*"; }

ok()   { green  "  ✅ PASS  $1"; PASS=$((PASS + 1)); }
fail() { red    "  ❌ FAIL  $1: $2"; FAIL=$((FAIL + 1)); }
skip() { yellow "  ⏭  SKIP  $1: $2"; SKIP=$((SKIP + 1)); }

run_test() {
    local name="$1"; shift
    local expected="$1"; shift
    local actual
    actual="$("$@" 2>&1)" || true
    if echo "$actual" | grep -qF "$expected"; then
        ok "$name"
    else
        fail "$name" "expected '$expected' in output: $(echo "$actual" | head -3)"
    fi
}

run_pytest() {
    local name="$1"; shift
    if "$PYTHON" -m pytest "$@" -q --tb=short 2>&1 | grep -qE "passed|1 passed"; then
        ok "$name"
    else
        fail "$name" "$("$PYTHON" -m pytest "$@" -q --tb=line 2>&1 | tail -5)"
    fi
}

# ── check prerequisites ───────────────────────────────────────────────────────

echo ""
echo "═══════════════════════════════════════════════════════════"
echo "  CodeBuddy E2E Smoke Test"
echo "  Repo: $REPO_ROOT"
echo "  Python: $($PYTHON --version 2>&1)"
echo "═══════════════════════════════════════════════════════════"
echo ""

cd "$REPO_ROOT"

SESSION_FILE=".ccb/.codebuddy-session"
HAS_SESSION=0
if [[ -f "$SESSION_FILE" ]]; then
    active=$("$PYTHON" -c "import json; d=json.load(open('$SESSION_FILE')); print(d.get('active',''))" 2>/dev/null || echo "")
    if [[ "$active" == "True" ]]; then
        HAS_SESSION=1
    fi
fi

# ── Section 1: Unit tests (no live session needed) ───────────────────────────

echo "── 1. Unit Tests ─────────────────────────────────────────"

run_pytest "1.1 providers spec"       test/test_codebuddy_launcher.py::test_baskd_spec_exists
run_pytest "1.2 adapter registered"   test/test_codebuddy_launcher.py::test_codebuddy_adapter_in_registry
run_pytest "1.3 session load active"  test/test_codebuddy_launcher.py::test_load_project_session_with_active_session
run_pytest "1.4 session load inactive" test/test_baskd_session_ensure_pane.py::test_baskd_load_session_returns_none_for_inactive
run_pytest "1.5 ensure_pane alive"    test/test_baskd_session_ensure_pane.py::test_baskd_ensure_pane_already_alive
run_pytest "1.6 ensure_pane respawn"  test/test_baskd_session_ensure_pane.py::test_baskd_ensure_pane_respawns_dead_pane
run_pytest "1.7 ensure_pane marker"   test/test_baskd_session_ensure_pane.py::test_baskd_ensure_pane_marker_rediscover

echo ""
echo "── 2. Protocol Tests ────────────────────────────────────"

run_pytest "2.1 wrap prompt structure"  test/test_baskd_protocol.py::test_wrap_codebuddy_prompt_structure
run_pytest "2.2 extract reply basic"    test/test_baskd_protocol.py::test_extract_reply_for_req_basic
run_pytest "2.3 extract multi-done"     test/test_baskd_protocol.py::test_extract_reply_for_req_multiple_done_markers
run_pytest "2.4 bullet prefix marker"   test/test_codebuddy_comm.py::test_extract_marker_with_bullet_prefix
run_pytest "2.5 bullet on both markers" test/test_codebuddy_comm.py::test_extract_marker_with_bullet_on_both
run_pytest "2.6 ansi wrapped marker"    test/test_codebuddy_comm.py::test_extract_marker_with_ansi_wrapped_marker
run_pytest "2.7 log truncation reset"   test/test_codebuddy_comm.py::test_log_truncation_resets_offset

echo ""
echo "── 3. Adapter Tests ─────────────────────────────────────"

run_pytest "3.1 handle_task completed"  test/test_stability_regressions.py::test_codebuddy_adapter_reports_completed_status
run_pytest "3.2 handle_task cancelled"  test/test_stability_regressions.py::test_codebuddy_adapter_reports_cancelled_status
run_pytest "3.3 live pane_log_path"     test/test_stability_regressions.py::test_codebuddy_adapter_prefers_live_pane_log_path

echo ""
echo "── 4. CLI Tests ──────────────────────────────────────────"

run_pytest "4.1 bask recognizes codebuddy"  test/test_bask_cli.py::test_ask_recognizes_codebuddy_provider
run_pytest "4.2 bask rejects unknown"       test/test_bask_cli.py::test_ask_rejects_unknown_provider
run_pytest "4.3 ask codebuddy daemon miss"  test/test_ask_cli.py::test_async_mode_fails_fast_when_unified_daemon_unavailable_codebuddy
run_pytest "4.4 bask daemon disabled"       test/test_daemon_only_cli.py::test_bask_daemon_disabled_env
run_pytest "4.5 autostart ping codebuddy"   test/test_autostart_on_check.py::test_ccb_ping_autostart_uses_session_file_work_dir_codebuddy
run_pytest "4.6 session file override"      test/test_session_file_override.py::test_codebuddy_comm_find_session_file_prefers_ccb_session_file

echo ""
echo "── 5. Live Session Tests (require active CodeBuddy) ─────"

if [[ $HAS_SESSION -eq 0 ]]; then
    skip "5.1 ccb-ping codebuddy"    "no active .codebuddy-session"
    skip "5.2 ask+pend round-trip"   "no active .codebuddy-session"
else
    CCB_RUN_DIR="/tmp/ccb-smoke-$$"
    mkdir -p "$CCB_RUN_DIR"

    # 5.1 ccb-ping
    run_test "5.1 ccb-ping codebuddy" "CodeBuddy connection OK" \
        "$PYTHON" bin/ccb-ping codebuddy

    # 5.2 ask + pend round-trip (async, check submission)
    REQ_ID_FILE="$CCB_RUN_DIR/req_id.txt"
    ASK_OUT=$("$PYTHON" bin/ask codebuddy "reply with exactly: SMOKE_OK" \
        2>&1) || true
    if echo "$ASK_OUT" | grep -qE "CCB_ASYNC_SUBMITTED|SMOKE_OK"; then
        ok "5.2 ask codebuddy submits"
    else
        fail "5.2 ask codebuddy submits" "output: $(echo "$ASK_OUT" | head -2)"
    fi

    rm -rf "$CCB_RUN_DIR"
fi

# ── Summary ───────────────────────────────────────────────────────────────────

echo ""
echo "═══════════════════════════════════════════════════════════"
TOTAL=$((PASS + FAIL + SKIP))
echo "  Results: $PASS passed, $FAIL failed, $SKIP skipped / $TOTAL total"
echo "═══════════════════════════════════════════════════════════"
echo ""

if [[ $FAIL -gt 0 ]]; then
    exit 1
fi
exit 0
