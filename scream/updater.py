"""Self-update from GitHub Releases. Verifies a published SHA-256 and the new bundle before swapping."""
from __future__ import annotations

import hashlib
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import requests

from scream import __version__

REPO = "varun-at/scream"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
BUNDLE_ID = "com.scream.dictation"
ALLOWED_HOSTS = ("github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com")


@dataclass
class Release:
    version: str
    notes: str
    zip_url: str
    sha_url: str


def _ver(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v.split("-")[0])[:3])


def app_path() -> Path | None:
    """Path of the running Scream.app, or None when not running as a packaged app."""
    if not getattr(sys, "frozen", False):
        return None
    p = Path(sys.executable).resolve().parents[2]
    return p if p.suffix == ".app" else None


def check() -> Release | None:
    r = requests.get(API, headers={"Accept": "application/vnd.github+json", "User-Agent": "scream-updater"}, timeout=(5, 10))
    r.raise_for_status()
    data = r.json()
    version = data["tag_name"].lstrip("v")
    if _ver(version) <= _ver(__version__):
        return None
    assets = {a["name"]: a["browser_download_url"] for a in data.get("assets", [])}
    zip_name = f"Scream-{version}.zip"
    if zip_name not in assets or zip_name + ".sha256" not in assets:
        return None
    return Release(version, data.get("body") or "", assets[zip_name], assets[zip_name + ".sha256"])


def _download(url: str, dest: Path) -> None:
    host = re.match(r"https://([^/]+)/", url)
    if not host or not host.group(1).endswith(ALLOWED_HOSTS):
        raise RuntimeError("Refusing to download from an unexpected host.")
    with requests.get(url, stream=True, timeout=(5, 60), headers={"User-Agent": "scream-updater"}) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)


def install(rel: Release) -> None:
    """Download, verify, then hand off to a detached script that swaps the app and relaunches it."""
    target = app_path()
    if target is None:
        raise RuntimeError("Updates only work in the packaged Scream.app.")
    if not os.access(target.parent, os.W_OK):
        raise RuntimeError(f"No permission to write to {target.parent}.")

    work = Path(tempfile.mkdtemp(prefix="scream-update-"))
    zip_path = work / "Scream.zip"
    _download(rel.zip_url, zip_path)
    sha_file = work / "sha256"
    _download(rel.sha_url, sha_file)
    expected = sha_file.read_text().split()[0].lower()
    actual = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    if actual != expected:
        raise RuntimeError("Checksum mismatch. Update aborted.")

    out = work / "out"
    subprocess.run(["ditto", "-x", "-k", str(zip_path), str(out)], check=True)
    new_app = next(out.glob("*.app"), None)
    if new_app is None:
        raise RuntimeError("Update archive has no app inside.")
    info = plistlib.loads((new_app / "Contents" / "Info.plist").read_bytes())
    if info.get("CFBundleIdentifier") != BUNDLE_ID or _ver(info.get("CFBundleShortVersionString", "0")) <= _ver(__version__):
        raise RuntimeError("Update archive failed validation.")
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(new_app)], check=True, capture_output=True)

    script = work / "swap.sh"
    script.write_text(
        "#!/bin/bash\n"
        f"while kill -0 {os.getpid()} 2>/dev/null; do sleep 0.3; done\n"
        f'rm -rf "{target}.old"; mv "{target}" "{target}.old" && '
        f'ditto "{new_app}" "{target}" && rm -rf "{target}.old" || mv "{target}.old" "{target}"\n'
        f'xattr -dr com.apple.quarantine "{target}" 2>/dev/null\n'
        f'open "{target}"\n'
        f'rm -rf "{work}"\n'
    )
    subprocess.Popen(["/bin/bash", str(script)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
