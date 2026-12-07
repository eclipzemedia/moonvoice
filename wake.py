"""Wake-up waiter of moonvoice. Claude starts it as a background task when voice mode goes to sleep
(voice_mode(false) names the exact command). It blocks on the voice service's named pipe (no CPU, no Claude quota)
and ends with what the user said via push-to-talk; Claude Code starts a turn when a background task ends.
It ends with a notice when the service no longer needs it (voice mode on, wake-up off, tray "moonvoice schließen"). When the
service just goes away (/mcp reconnect, update), it connects to the new voice service (server.py --host) and keeps
waiting there, as long as its own Claude Code runs.
Usage: python wake.py [plugin data folder]
The folder is passed on to a voice service this waiter starts (a background task has no CLAUDE_PLUGIN_DATA of its
own: without it that service would use the shell folder with default settings).
"""
import os
import sys
import time
from multiprocessing.connection import Client

import psutil

PIPE = r"\\.\pipe\moonvoice-wake"  # same as core/base.py WAKE_PIPE (one voice service per PC)
FOLLOW_S = 120  # how long to wait for a new voice service after the old one went away
START_AFTER_S = 5  # start a voice service when none has come after this long
GONE = "(Voice-Server beendet oder neu gestartet: Aufwecken ist aus. Nichts zu tun.)"


def own_claude() -> int:
    """PID of the Claude Code process this waiter runs under: nearest ancestor named claude* (native install) or node* (npm install); same rule in core/engine.py, hook.py, wake.py."""
    for parent in psutil.Process().parents():
        if parent.name().lower().startswith(("claude", "node")):
            return parent.pid
    return 0


def connect():
    """Connection to the wake-up pipe of the voice service, None if there is none (gone or still starting)."""
    try:
        return Client(PIPE, "AF_PIPE")
    except OSError:
        return None


def start_service(claude: int) -> None:
    """Start the voice service like voice_mode(true) does (core/engine.py _spawn_host: same flags)."""
    import subprocess
    from pathlib import Path
    root = Path(__file__).parent
    subprocess.Popen([sys.executable, str(root / "server.py"), "--host", str(claude)], cwd=str(root),
                     creationflags=0x08000000 | 0x00000200, close_fds=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def follow(claude: int):
    """After the voice service went away: the wake-up pipe of the new one, None if none comes. When none has come
    after START_AFTER_S (crash, code update), the waiter starts one itself, so push-to-talk still wakes Claude."""
    begin, started = time.time(), False
    while time.time() - begin < FOLLOW_S and psutil.pid_exists(claude):
        time.sleep(1)
        if conn := connect():
            return conn
        if not started and time.time() - begin > START_AFTER_S:
            started = True
            start_service(claude)
    return None


def main() -> str:
    claude = own_claude()
    conn = connect()
    while conn is not None:
        try:
            with conn:
                return conn.recv_bytes(65536).decode("utf-8")  # plain bytes: a squatted pipe cannot run code here
        except (OSError, EOFError):  # the service went away without a word: reconnect, or its session closed
            conn = follow(claude) if claude else None
    return GONE


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) > 1:
        os.environ["CLAUDE_PLUGIN_DATA"] = sys.argv[1]
    print(main())
