"""moonvoice: local voice mode for Claude Code. The shell (MCP server of the plugin).

Kept thin on purpose: it sets up the process, loads the core (loader.py: from source in development, else
licensed, encrypted and compiled) and forwards the tools to it. Everything of value lives in the core
(docs/strategie.md, separation rules).

Tools: `converse` (speak, then listen), `voice_mode` (on/off), `settings` (tray choices by voice),
`license` (activate with the code from the purchase).
How the engine works (push-to-talk, wake-up, tray): docs/entwicklung.md and core/engine.py.
"""
import os
import sys
from pathlib import Path

# Models are in the Hugging Face cache (scripts/setup.ps1): no network checks on every load.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
# Installation folder of scripts/setup.ps1 (venv, models): the folder that holds this Python's venv. Its model
# caches are used when present (a development venv in the repo uses the default caches instead).
HOME = Path(sys.prefix).parent
for _env, _sub in (("HF_HOME", "hf"), ("SUPERTONIC_CACHE_DIR", "supertonic3")):
    if (HOME / _sub).is_dir():
        os.environ.setdefault(_env, str(HOME / _sub))

INSTRUCTIONS = ("When voice_mode(false) or a converse result asks you to start the wake-up waiter, start that "
                "command with the Bash tool as a background task (run_in_background=true). When it ends, its "
                "output is what the user said via push-to-talk while voice mode slept: treat it as the user's "
                "spoken request, switch voice mode on (voice_mode(active=true)), follow the rules of the /moonvoice "
                "skill and answer with converse. An output in parentheses is only a notice: do nothing.")


def _protocol_streams() -> tuple:
    """Give MCP private copies of stdin/stdout; fd 0 becomes NUL, fd 1 goes to stderr.
    On Windows, creating a child process (e.g. `sox -h` when qwen-tts is imported) blocks while
    another thread reads the inherited stdin pipe, i.e. until Claude sends the next message.
    Library prints on stdout would corrupt the protocol."""
    import ctypes
    import msvcrt
    proto_in, proto_out = os.dup(0), os.dup(1)  # non-inheritable: child processes never get them
    nul = os.open(os.devnull, os.O_RDWR)
    os.dup2(nul, 0)
    os.dup2(2, 1)
    os.close(nul)
    k32 = ctypes.windll.kernel32
    k32.SetStdHandle(-10, msvcrt.get_osfhandle(0))  # STD_INPUT_HANDLE
    k32.SetStdHandle(-11, msvcrt.get_osfhandle(1))  # STD_OUTPUT_HANDLE
    sys.stdout = sys.stderr
    return proto_in, proto_out


def host() -> None:
    """`server.py --host`: the voice service (tray, key, microphone, models) that the shells forward to.
    Started by voice_mode(true) of any session, detached from it (core/hub.py)."""
    import time

    import loader
    engine = loader.load()
    if engine is None:  # its output goes nowhere: the reason goes to voice.log, where NO_HOST points
        with open(loader.DATA / "voice.log", "a", encoding="utf-8") as log:
            log.write(f"{time.strftime('%H:%M:%S')} voice service could not start: {loader.error}\n")
        return
    engine.serve()


def main() -> None:
    if "--host" in sys.argv:
        return host()
    proto = _protocol_streams()  # before any library is imported
    from io import TextIOWrapper

    import anyio
    from mcp.server.fastmcp import FastMCP
    from mcp.server.stdio import stdio_server

    import loader

    core = {"engine": loader.load()}

    def engine():
        """The loaded core, or raises with the reason (the tool answer tells Claude what to do)."""
        if core["engine"] is None:
            raise RuntimeError(loader.error)
        return core["engine"]

    mcp = FastMCP("voice", instructions=INSTRUCTIONS)

    @mcp.tool()
    def converse(message: str, wait_for_response: bool = True, listen_seconds: int = 60) -> str:
        """Speak `message` aloud in the spoken language (German unless voice_mode or a result note says otherwise),
        then listen and return what the user says.

        Keep `message` short, plain text (1-3 sentences, no markdown, no dashes).
        Set wait_for_response=false to only speak (narration while working). An empty `message` only listens
        (e.g. after writing details to the terminal), without a spoken filler.
        The user holds the push-to-talk key (tray menu, default numpad *) to talk, also while you speak (interruption) or work (queued).
        Result markers: "[Unterbrochen ...]" = user cut you off, react to what they said and do not
        repeat what they already heard; "[Während deiner Arbeit gesagt ...]" = your message was NOT
        spoken, answer the user's new input first; "[... wurde trotzdem gesprochen]" = the user heard your message,
        then answer the new input without repeating it. "[Sprachmodus vom User über die Taskleiste beendet]" =
        the user switched voice mode off: continue in text, no more voice tool calls until /moonvoice.
        "[Sprache gewechselt ...]" = the user changed the spoken language in the tray: answer in that language from now on.
        """
        return engine().converse(message, wait_for_response, listen_seconds)

    @mcp.tool()
    def voice_mode(active: bool) -> str:
        """Switch voice mode on (models, microphone, push-to-talk key, tray icon) or off (all released,
        GPU memory freed). Call with active=true when voice mode starts and active=false when it ends."""
        return engine().voice_mode(active)

    @mcp.tool()
    def settings(option: str = "", value: str = "") -> str:
        """Change a moonvoice setting exactly like the tray menu, when the user asks for it (by voice or text).
        Without arguments: the current settings. Options and values:
        perf = an|aus (performance mode: fast voice, frees GPU memory); perf_voice = männlich|weiblich (voice of
        performance mode); voice = weiblich|männlich|<own voice> (clone voice); lang = language code (de, en, fr, ...) of speaking and listening; ui_lang = auto|de|en|fr|es|it|pt|nl|pl|ja|zh (language of tray menu and windows, separate from lang);
        volume = 10..200 (percent); sounds = aus|<set>; ptt = halten|umschalten|sprache (push-to-talk mode);
        wake = an|aus (push-to-talk wakes Claude after the conversation); key = wählen (opens the window where the
        user presses a new push-to-talk key); in / out = part of a microphone / speaker name, or standard (Windows
        default)."""
        return engine().settings(option, value)

    @mcp.tool()
    def license(code: str, consent: bool = False) -> str:
        """Activate moonvoice on this PC with the code from the purchase (MV-XXXX-XXXX-XXXX-XXXX). Only after the
        user confirmed the consent sentence that the tools name (immediate delivery, right of withdrawal ends):
        then consent=true. On success voice mode can start right away (no reconnect)."""
        if core["engine"] is not None:
            return "moonvoice ist schon freigeschaltet."
        result = loader.activate(code, consent)
        if result != "ok":
            return result
        core["engine"] = loader.load()
        if core["engine"] is None:
            return loader.error
        core["engine"].start()
        return "Freigeschaltet. Starte jetzt den Sprachmodus wie im Skill moonvoice."

    async def serve() -> None:
        rin = anyio.wrap_file(TextIOWrapper(os.fdopen(proto[0], "rb"), encoding="utf-8", errors="replace"))
        wout = anyio.wrap_file(TextIOWrapper(os.fdopen(proto[1], "wb"), encoding="utf-8"))
        async with stdio_server(rin, wout) as (read, write):
            server = mcp._mcp_server
            await server.run(read, write, server.create_initialization_options())

    if core["engine"] is not None:
        core["engine"].start()
    reason = "Claude Code closed the connection"
    try:
        anyio.run(serve)
    except BaseException as e:
        reason = f"error {e!r}"
        raise
    finally:
        if core["engine"] is not None:
            core["engine"].stop(reason)


if __name__ == "__main__":
    main()
