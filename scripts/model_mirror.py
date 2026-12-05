"""moonvoice model download: the pinned revision from Hugging Face, and if Hugging Face fails (outage, model
deleted by its owner), the same files from the GitHub release of moonvoice, checked against the SHA-256 values
in models-mirror.json. Files already in place (size as listed) are kept, so a rerun of the setup works offline.

    python model_mirror.py fetch <repo> [<folder>]   setup.ps1 (HF_HOME set). Without folder: the Hugging Face
                                                     cache; with folder: that folder (Supertonic's model folder)
    python model_mirror.py pack <repo> <revision> <source folder> <out folder>
                                                     maintainer: release assets plus manifest entry from a local
                                                     copy; then `gh release upload models-1 <out>/*`
"""
import hashlib
import json
import os
import shutil
import sys
import urllib.request
from pathlib import Path

MIRROR = "https://github.com/eclipzemedia/moonvoice/releases/download/models-1"
MANIFEST = Path(__file__).with_name("models-mirror.json")
PART = 1900 * 1024 * 1024  # GitHub release assets must stay below 2 GiB


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def _complete(folder: Path, files: list) -> bool:
    return all((folder / f["path"]).is_file() and (folder / f["path"]).stat().st_size == f["size"] for f in files)


def fetch(repo: str, local_dir: str = "") -> None:
    entry = json.loads(MANIFEST.read_text(encoding="utf-8"))[repo]
    if local_dir:
        folder = Path(local_dir)
    else:
        from huggingface_hub import constants
        folder = Path(constants.HF_HUB_CACHE) / ("models--" + repo.replace("/", "--")) / "snapshots" / entry["revision"]
    if _complete(folder, entry["files"]):
        return
    try:
        from huggingface_hub import snapshot_download
        snapshot_download(repo, revision=entry["revision"], local_dir=local_dir or None)
        if _complete(folder, entry["files"]):
            return
        print("Hugging Face delivered an incomplete copy; using the moonvoice mirror", flush=True)
    except Exception as e:  # noqa: BLE001 - any failure of the primary source means: try the mirror
        print(f"Hugging Face failed ({type(e).__name__}); using the moonvoice mirror", flush=True)
    for f in entry["files"]:
        dst = folder / f["path"]
        if dst.is_file() and dst.stat().st_size == f["size"] and _sha256(dst) == f["sha256"]:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp, h = dst.with_name(dst.name + ".download"), hashlib.sha256()
        try:
            with open(tmp, "wb") as out:
                for asset in f["parts"]:
                    req = urllib.request.Request(f"{MIRROR}/{asset}", headers={"User-Agent": "moonvoice-setup"})
                    with urllib.request.urlopen(req, timeout=60) as r:
                        while chunk := r.read(1 << 20):
                            out.write(chunk)
                            h.update(chunk)
        except Exception as e:  # noqa: BLE001 - network errors (OSError, IncompleteRead): no half file left behind
            tmp.unlink(missing_ok=True)
            sys.exit(f"mirror download failed ({type(e).__name__}: {e}): {f['path']}")
        if h.hexdigest() != f["sha256"]:
            tmp.unlink()
            sys.exit(f"mirror download damaged (checksum): {f['path']}")
        if dst.is_symlink() or dst.exists():
            dst.unlink()
        os.replace(tmp, dst)


def pack(repo: str, revision: str, source: str, out: str) -> None:
    src, dst = Path(source), Path(out)
    dst.mkdir(parents=True, exist_ok=True)
    slug, files = repo.split("/")[1].lower(), []
    for path in sorted(p for p in src.rglob("*") if p.is_file() and ".cache" not in p.relative_to(src).parts):
        rel = path.relative_to(src).as_posix()
        name, size = f"{slug}--{rel.replace('/', '--')}", path.stat().st_size
        if size <= PART:
            shutil.copyfile(path, dst / name)
            parts = [name]
        else:
            parts = []
            with open(path, "rb") as f:
                while chunk := f.read(PART):
                    parts.append(f"{name}.{len(parts) + 1:03d}")
                    (dst / parts[-1]).write_bytes(chunk)
        files.append({"path": rel, "size": size, "sha256": _sha256(path), "parts": parts})
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    manifest[repo] = {"revision": revision, "files": files}
    MANIFEST.write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"{repo}: {len(files)} files, {sum(len(f['parts']) for f in files)} assets")


if __name__ == "__main__":
    cmd, args = (sys.argv[1:2] or [""])[0], sys.argv[2:]
    if cmd == "fetch" and len(args) in (1, 2):
        fetch(*args)
    elif cmd == "pack" and len(args) == 4:
        pack(*args)
    else:
        sys.exit(__doc__)
