"""Claude Code hooks of moonvoice (Stop and Notification).

Stop: keeps Claude from ending a turn while voice mode is on and nobody is listening. Voice mode on without a
running `converse` and without the wake-up waiter means the user can talk to nobody. Then the hook sends Claude
back to work with a short reason (decision "block"); once Claude has started listening or put voice mode to
sleep, the next Stop passes.

Notification (permission prompt): while voice mode is on or asleep, the voice server says that a prompt waits in
the terminal, so the user does not wait for an answer that cannot come.

Both only act for the Claude Code session that has voice mode ("owner" in voice.state, written by the voice service),
so other sessions are never touched. Registered by the plugin (hooks/hooks.json, started by scripts/run.cmd with
the venv Python).
"""
import json
import os
import sys
from pathlib import Path

# written by the voice service into the plugin data folder: {"pid", "active", "waiter", "owner"}
STATE = Path(os.environ.get("CLAUDE_PLUGIN_DATA") or Path(__file__).parent) / "voice.state"
# exists while the user has spoken and Claude has not answered by voice yet (content: Claude Code pid of the owner)
ANSWER = STATE.with_name("answer.flag")
VOICE_TOOLS = ("mcp__plugin_moonvoice_voice__", "ToolSearch")  # answering (and loading the voice tools) stays free
ANSWER_REASON = ("Der User hat gerade gesprochen und wartet auf deine Antwort. Antworte zuerst per `converse` (bei "
                 "Arbeit: kurze Ansage mit wait_for_response=false, Skill moonvoice Regel 4 und 5b), danach geht "
                 "dieses Werkzeug wieder.")
SAY_PIPE = r"\\.\pipe\moonvoice-say-{}"  # same as core/base.py
REASON = ("Der Sprachmodus ist an, aber niemand hört zu und niemand kann dich aufwecken. Beende den Turn nicht mit Text: "
          "rufe `converse` mit wait_for_response=true auf, oder lege den Sprachmodus mit `voice_mode(active=false)` schlafen "
          "und starte den genannten Wächter im Hintergrund (Skill moonvoice, Regel 8).")


def _claude_of(proc) -> int | None:
    """Pid of the Claude Code process this process runs under: nearest ancestor named claude* (native install) or node* (npm install); same rule in core/engine.py, hook.py, wake.py."""
    for parent in proc.parents():
        if parent.name().lower().startswith(("claude", "node")):
            return parent.pid
    return None


def _own_server(state: dict) -> bool:
    """Voice mode belongs to this Claude Code session: the session that started it ("owner", one voice service
    serves all sessions), or with an older server the session that runs it."""
    import psutil
    try:
        if "owner" in state:
            return bool(state["owner"]) and state["owner"] == _claude_of(psutil.Process())
        return _claude_of(psutil.Process(state["pid"])) == _claude_of(psutil.Process())
    except (psutil.Error, KeyError, TypeError):
        return False  # stale file of a dead server, or a process we may not inspect


def _announce_permission(pid: int) -> None:
    """The server says that a permission prompt waits (fixed word only, never free text)."""
    from multiprocessing.connection import Client
    try:
        with Client(SAY_PIPE.format(pid), "AF_PIPE") as conn:
            conn.send_bytes(b"permission")
    except OSError:
        pass  # older server without the pipe, or just gone


def _answer_first(event: dict) -> None:
    """PreToolUse (scripts/answer.cmd starts Python only while answer.flag exists): the user spoke, so any tool
    other than the voice tools waits until Claude has answered by voice. Only in the session that has voice mode."""
    import psutil
    if str(event.get("tool_name", "")).startswith(VOICE_TOOLS):
        return
    try:
        owner = int(ANSWER.read_text(encoding="utf-8").strip() or 0)
    except (OSError, ValueError):
        return
    if owner and owner == _claude_of(psutil.Process()):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": ANSWER_REASON}}))


def main() -> None:
    try:
        event = json.load(sys.stdin)
        if event.get("hook_event_name") == "PreToolUse":
            return _answer_first(event)
        state = json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return  # no voice server, nothing to do
    name = event.get("hook_event_name")
    if name == "Notification":
        if (state.get("active") or state.get("waiter")) and _own_server(state):
            _announce_permission(state["pid"])
        return
    if name != "Stop" or event.get("stop_hook_active"):
        return  # a block was already answered once: never loop
    if not state.get("active") or state.get("waiter"):
        return
    if _own_server(state):
        print(json.dumps({"decision": "block", "reason": REASON}))


if __name__ == "__main__":
    main()
