"""moonvoice shell: license and core loader.

Development (the repo with core/ as source): the core is imported directly, no license.
Release (core/ not shipped): the core comes from the license server, encrypted for this license.
  activate(code, consent) -> the server registers this device and returns a signed token (14 days), saved in
  <plugin data>/license.json. load() renews the token once a day while online, downloads the core of this
  version once (stored encrypted in <plugin data>/core/), unwraps the content key from the token with this
  device's fingerprint, decrypts the core into a fresh temporary folder and imports it. The compiled core checks
  the token itself (signature, expiry plus 14 days offline grace) and claims the license's seat when voice mode
  starts (one PC at a time, core/base.py seat); the shell only fetches and unpacks.
"""
import base64
import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent
DATA = Path(os.environ.get("CLAUDE_PLUGIN_DATA") or ROOT)
LICENSE = DATA / "license.json"
CORES = DATA / "core"
# first address of the license server; afterwards the address signed into the latest token wins, so the server
# can move to another domain (the old one names the new one in its tokens for a few weeks)
SERVER = os.environ.get("MOONVOICE_LICENSE_URL", "https://moonvoice.eclipze.io").rstrip("/")
LICENSE_PUBKEY = "ngJF6nZqxxVYQYkX4exZXEAUCak-qxhGfKfOcP1Fc6g"  # Ed25519 public key of the license server, also in the compiled core
VERSION = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
RENEW_AFTER_S = 86400
# own client name: Cloudflare in front of the server blocks the default "Python-urllib" (error 1010)
AGENT = f"moonvoice/{VERSION}"
TIMEOUT_S = 10
# § 356 Abs. 6 Nr. 2 BGB: express consent to the start before the withdrawal period ends, and confirmed knowledge
# that the right of withdrawal ends with that start (the server then mails the confirmation, § 312f Abs. 3)
CONSENT = ("Ich stimme ausdrücklich zu, dass moonvoice vor Ablauf der Widerrufsfrist freigeschaltet und bereitgestellt "
           "wird, und weiß, dass ich durch meine Zustimmung mit Beginn der Bereitstellung mein Widerrufsrecht verliere.")
NOT_ACTIVE = ("moonvoice ist noch nicht freigeschaltet. Frag den User nach seinem Freischaltcode (Form MV-XXXX-XXXX-"
              "XXXX-XXXX, steht auf der Seite nach dem Kauf; kaufen: {buy}) und lass ihn diesen Satz bestätigen: \""
              + CONSENT + "\" Dann rufe das Tool license(code, consent=true) auf.")
FP_SCRIPT = ("$b=(Get-CimInstance Win32_BaseBoard).SerialNumber;"
             "$c=(Get-CimInstance Win32_Processor | Select-Object -First 1).ProcessorId;"
             "$n=(Get-Partition -DriveLetter $env:SystemDrive[0]).DiskNumber;"
             "$d=(Get-CimInstance Win32_DiskDrive | Where-Object Index -eq $n).SerialNumber;"
             "Write-Output \"$b`n$c`n$d\"")
_fp: list[str] | None = None
error = ""  # why the core is not loaded (for the tools' answer)


def _b64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def fingerprint() -> list[str]:
    """Board serial, CPU id, system disk serial, each hashed (the server never sees the raw values).
    Read once per start (~3 s, PowerShell CIM); never cached on disk, so a copied license.json is useless."""
    global _fp
    if _fp is None:
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", FP_SCRIPT],
                             capture_output=True, text=True, timeout=30,
                             creationflags=subprocess.CREATE_NO_WINDOW).stdout.splitlines()
        parts = [(out[i] if i < len(out) else "").strip() for i in range(3)]
        _fp = [hashlib.sha256(f"moonvoice|{i}|{p}".encode()).hexdigest() for i, p in enumerate(parts)]
    return _fp


def _server(lic: dict) -> str:
    """Address of the license server: a test override, else the one the last token named, else the first."""
    return os.environ.get("MOONVOICE_LICENSE_URL") or lic.get("server") or SERVER


def _signed_server(token: str) -> str:
    """The server address inside the token, only if the token's signature is valid (nobody can redirect us)."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    try:
        body, sig = token.split(".")
        Ed25519PublicKey.from_public_bytes(_b64(LICENSE_PUBKEY)).verify(_b64(sig), body.encode())
        srv = json.loads(_b64(body)).get("srv", "")
    except Exception:
        return ""
    return srv if srv.startswith("https://") else ""


def _store(lic: dict, token: str) -> dict:
    lic = {**lic, "token": token, "renewed": int(time.time())}
    if srv := _signed_server(token):
        lic["server"] = srv
    _save(lic)
    return lic


def _post(base: str, path: str, body: dict) -> tuple[int, dict]:
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, {"error": f"Server antwortet mit {e.code}."}


def _read() -> dict:
    try:
        return json.loads(LICENSE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(lic: dict) -> None:
    tmp = LICENSE.with_suffix(".tmp")
    tmp.write_text(json.dumps(lic), encoding="utf-8")
    os.replace(tmp, LICENSE)


def activate(code: str, consent: bool) -> str:
    """Register this device for the code; on success the token is saved. Returns a message for Claude."""
    try:
        status, out = _post(_server(_read()), "/activate", {"code": code.strip().upper(), "fp": fingerprint(),
                                                             "consent": consent, "ver": VERSION})
    except (OSError, ValueError) as e:
        return f"Lizenzserver nicht erreichbar ({e.__class__.__name__}). Internetverbindung prüfen und erneut versuchen."
    if status == 200:
        _store({**_read(), "code": code.strip().upper()}, out["token"])
        return "ok"
    if out.get("error") == "consent_required":
        return "Ohne die Zustimmung zur sofortigen Freischaltung geht es nicht: " + CONSENT
    return out.get("error", f"Fehler {status}.")


class Outdated(RuntimeError):
    """The license server no longer serves this plugin version: the user updates, the code stays valid."""


OUTDATED = ("Diese moonvoice-Version ist veraltet. In Claude Code /plugin öffnen, moonvoice aktualisieren und "
            "Claude Code neu starten.")


def _renew(lic: dict, force: bool = False) -> dict:
    """New token once a day (or now); offline keeps the old one. A revoked license removes license.json."""
    if not force and time.time() - lic.get("renewed", 0) < RENEW_AFTER_S:
        return lic
    try:
        status, out = _post(_server(lic), "/activate", {"code": lic["code"], "fp": fingerprint(), "consent": False,
                                                 "ver": VERSION})
    except (OSError, ValueError):
        return lic  # offline: the core accepts the token up to 14 days past its expiry
    if status == 200:
        lic = _store(lic, out["token"])
    elif status in (403, 404):
        LICENSE.unlink(missing_ok=True)
        raise RuntimeError(out.get("error", "Lizenz gesperrt."))
    elif status == 426:  # version no longer served: keep the license, the user updates the plugin
        raise Outdated(out.get("error", OUTDATED))
    elif out.get("error") == "consent_required":  # this device was replaced by another one
        raise RuntimeError("dieses Gerät ist für den Code nicht mehr freigeschaltet")
    return lic


def _unwrap(token: str) -> bytes:
    """The license's content key, unwrapped with the key derived from this device's fingerprint."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    payload = json.loads(_b64(token.split(".")[0]))
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=b"moonvoice-v1",
               info=b"wrap").derive("|".join(fingerprint()).encode())
    wk = _b64(payload["wk"])
    return AESGCM(key).decrypt(wk[:12], wk[12:], payload["dev"].encode())


def _encrypted_core(lic: dict) -> bytes:
    """The encrypted core of this version: from disk, else downloaded once."""
    path = CORES / f"{VERSION}.bin"
    if not path.is_file():
        req = urllib.request.Request(f"{_server(lic)}/core/{VERSION}",
                                     headers={"Authorization": f"Bearer {lic['token']}", "User-Agent": AGENT})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                data = r.read()
        except urllib.error.HTTPError as e:
            if e.code == 426:
                raise Outdated(OUTDATED) from None
            raise
        CORES.mkdir(parents=True, exist_ok=True)
        for old in CORES.glob("*.bin"):  # cores of older versions
            old.unlink(missing_ok=True)
        path.write_bytes(data)
    return path.read_bytes()


def _import_core(blob: bytes):
    """Unzip the compiled core into a fresh temporary folder and import it (a loaded .pyd cannot be deleted:
    folders of earlier starts are removed here)."""
    for old in Path(tempfile.gettempdir()).glob("moonvoice-core-*"):
        shutil.rmtree(old, ignore_errors=True)
    folder = Path(tempfile.mkdtemp(prefix="moonvoice-core-"))
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        name = next(n for n in z.namelist() if n.startswith("core.") and n.endswith(".pyd"))
        expected = hashlib.sha256(z.read(name)).hexdigest()  # the authenticated bytes, before they touch disk
        z.extract(name, folder)
    path = folder / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:  # swapped on disk in the instant after extract
        raise RuntimeError("core file changed right after extraction")
    spec = importlib.util.spec_from_file_location("core", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["core"] = module
    spec.loader.exec_module(module)
    import core.engine as engine
    return engine


def load():
    """The engine module, or None (then `error` says why)."""
    global error
    if (ROOT / "core" / "__init__.py").is_file():
        import core.engine as engine  # development: source core next to the shell
        return engine
    lic = _read()
    if not lic.get("token"):
        error = NOT_ACTIVE.format(buy=_server(lic) + "/buy")
        return None
    try:
        lic = _renew(lic)
        try:
            key = _unwrap(lic["token"])
        except Exception:  # one fingerprint part changed (new disk): the server knows the device, new token
            lic = _renew(lic, force=True)
            key = _unwrap(lic["token"])
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        data = _encrypted_core(lic)
        engine = _import_core(AESGCM(key).decrypt(data[:12], data[12:], VERSION.encode()))
        engine.check_license(lic["token"], _server(lic))
        return engine
    except Outdated as e:
        error = str(e)
        return None
    except Exception as e:
        error = (f"moonvoice konnte nicht starten: {e}. Ist der Code gesperrt oder das Gerät gewechselt, hilft "
                 f"license(code, consent=true) mit dem Freischaltcode; kaufen: {_server(_read())}/buy")
        return None
