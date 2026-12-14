"""Ask GitHub whether this build is still the newest release.

One module for both surfaces: the window and the command line must tell the same story about
versions, so the comparison, the network call and the "skip this version" memory live here with
no tkinter in sight. Nothing in this module raises for a missing network: an update check is a
courtesy, never a reason for the app to fail at startup.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

from . import __version__
from .subproc import run_tracked

REPO = "lutherrio25-svg/mediarescue"
RELEASES_URL = f"https://github.com/{REPO}/releases"
LATEST_URL = f"https://github.com/{REPO}/releases/latest"
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases/latest"


def version_tuple(text: str) -> tuple[int, ...]:
    """('v0.13.0') -> (0, 13, 0), so two releases can be compared without packaging."""
    parts = []
    for chunk in str(text).replace("-", ".").split("."):
        digits = "".join(character for character in chunk if character.isdigit())
        if digits:
            parts.append(int(digits))
    return tuple(parts[:3])


def clean_notes(body: str, limit: int = 12) -> list[str]:
    """Release notes as plain bullet lines: the window shows these, markdown marks and all."""
    lines = []
    for raw in str(body or "").splitlines():
        text = raw.strip()
        for marker in ("### ", "## ", "# ", "- ", "* ", "• "):
            if text.startswith(marker):
                text = text[len(marker):].strip()
                break
        if text:
            lines.append(text)
        if len(lines) >= limit:
            break
    return lines


def check_latest(*, current: str | None = None, timeout: float = 8.0) -> dict:
    """Compare `current` against the newest GitHub release. Never raises.

    Returns {status, current, latest, published, notes, message} where status is
    "update" (a newer release exists), "current" (this build is newest) or "error"
    (no answer to compare against -- offline, or GitHub said something unexpected).
    """
    here = current or __version__
    try:
        request = urllib.request.Request(
            RELEASES_API,
            headers={"User-Agent": f"mediarescue/{here}", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        latest = str(payload.get("tag_name") or "").lstrip("vV")
        if not latest:
            raise ValueError("no release in the answer")
        published = str(payload.get("published_at") or "")[:10]
        notes = clean_notes(payload.get("body") or "")
        assets = [{"name": str(a.get("name") or ""),
                   "url": str(a.get("browser_download_url") or "")}
                  for a in (payload.get("assets") or [])]
        if version_tuple(latest) > version_tuple(here):
            return {"status": "update", "current": here, "latest": latest,
                    "published": published, "notes": notes, "assets": assets,
                    "message": f"v{latest} is out ({published}); this is v{here}."}
        return {"status": "current", "current": here, "latest": latest,
                "published": published, "notes": notes, "assets": assets,
                "message": f"this is the latest release (v{here})."}
    except urllib.error.HTTPError as error:
        return {"status": "error", "current": here, "latest": "", "published": "",
                "notes": [], "assets": [],
                "message": f"GitHub answered {error.code}; nothing to compare against."}
    except Exception:
        return {"status": "error", "current": here, "latest": "", "published": "",
                "notes": [], "assets": [],
                "message": "could not reach GitHub; try again later."}


# ------------------------------------------------------------------ per-machine memory
def settings_path() -> Path:
    """Where "skip this version" is remembered. Per user, per machine, tiny."""
    if os.name == "nt":
        root = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return root / "mediarescue" / "settings.json"


def skipped_version() -> str | None:
    """The release the user said not to be told about again, if any."""
    try:
        data = json.loads(settings_path().read_text(encoding="utf-8"))
        value = str(data.get("skip_version") or "")
        return value or None
    except Exception:
        return None


def skip_version(version: str) -> None:
    """Remember "Skip This Version" so the window stops asking about this one release."""
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict = {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        data = {}
    data["skip_version"] = str(version).lstrip("vV")
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ self-update
def pick_installer(assets: list[dict]) -> tuple[dict, dict] | None:
    """The release's setup exe and its .sha256 sidecar — the exact pair `get.ps1` installs by."""
    setup = next((a for a in assets if str(a.get("name", "")).endswith("-setup.exe")), None)
    if setup is None or not setup.get("url"):
        return None
    sidecar = next((a for a in assets
                    if a.get("name") == f"{setup.get('name')}.sha256" and a.get("url")), None)
    return (setup, sidecar) if sidecar else None


def pick_wheel(assets: list[dict]) -> dict | None:
    """The release's universal wheel — how a pip build updates itself in place."""
    wheel = next((a for a in assets
                  if str(a.get("name", "")).endswith(".whl") and a.get("url")), None)
    return wheel


def pip_install(wheel: Path) -> None:
    """`pip install --quiet --upgrade <wheel>`, hidden like every other tool spawn.

    This is the pip build's silent install: no browser, no commands to type, and the new
    code is what opens the next time the app starts. Raises with pip's own last words
    when the environment says no.
    """
    import sys

    result = run_tracked([sys.executable, "-m", "pip", "install", "--quiet", "--upgrade",
                          str(wheel)], capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        tail = (result.stderr or result.stdout or "pip refused the wheel").strip()[-300:]
        raise RuntimeError(tail)


def download(url: str, dest: Path, progress: Callable[[int, int], None] | None = None) -> None:
    """Stream `url` into `dest`, reporting (done, total) as bytes move. Raises on failure."""
    request = urllib.request.Request(url, headers={"User-Agent": f"mediarescue/{__version__}"})
    with urllib.request.urlopen(request, timeout=60) as response, open(dest, "wb") as out:
        size = int(response.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = response.read(64 * 1024)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            if progress is not None:
                progress(done, size)
    if dest.stat().st_size == 0:
        raise ValueError("the download came back empty")


def verify_sha256(path: Path, sidecar_text: str) -> bool:
    """The installer is unsigned, so the published digest is the receipt — compare it exactly."""
    wanted = (str(sidecar_text).split() or [""])[0].lower()
    if len(wanted) != 64:
        return False
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest() == wanted


def start_installer(setup: Path, app_exe: Path) -> None:
    """Hand the update to the installer and get out of its way — no manual reinstall.

    The app must not hold its own exe open while the installer replaces files, so a detached
    `cmd` takes over the sequence: run the installer (the one UAC prompt for Program Files,
    `/VERYSILENT` like `get.ps1`), then open the app again. The app comes back whether the
    install went through or the user cancelled — and a cancelled update simply leaves the
    old version in place.
    """
    if os.name != "nt":
        raise OSError("self-update is a Windows installer hand-off; update this build manually")
    # One invisible helper process owns the sequence. Three rules, each earned the hard way:
    # no `start` (its builtin materialises a console window even under CREATE_NO_WINDOW),
    # no `Start-Process -Wait` (it waits for the elevation *stub*, not the installer -- so the
    # app reopened while files were still being replaced and Inno silently skipped the locked
    # exe), and the old app must be gone before the installer starts or the same lock bites.
    # The .NET Process.Start + WaitForExit holds the real elevated process handle; when the
    # update is cancelled the app still comes back -- on the old version, as it should.
    from .subproc import NO_WINDOW

    # /DIR = where the old version already lives. Inno otherwise installs to the *previous*
    # recorded location (it proved it by happily reinstalling to a scratch dir while the real
    # app waited in Program Files), and an updater must update the app it was asked about.
    script = (
        "$ErrorActionPreference='SilentlyContinue';"
        f"$app='{app_exe}';"
        f"$dir='{app_exe.parent}';"
        "$deadline=(Get-Date).AddSeconds(30);"
        "while((Get-Date) -lt $deadline -and "
        "@(Get-Process | Where-Object {$_.Path -eq $app}).Count -gt 0){Start-Sleep -Milliseconds 500};"
        "$psi=New-Object System.Diagnostics.ProcessStartInfo;"
        f"$psi.FileName='{setup}';"
        "$psi.Arguments='/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /DIR=\"' + $dir + '\"';"
        "$psi.UseShellExecute=$true;"
        "$p=[System.Diagnostics.Process]::Start($psi);"
        "$p.WaitForExit();"
        "Start-Process -FilePath $app")
    subprocess.Popen(["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                     close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, **NO_WINDOW)
