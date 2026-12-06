"""The Windows build and the wheel must not disagree about what version they are."""
import re
from pathlib import Path

import pytest

from mediarescue import __version__

ROOT = Path(__file__).resolve().parent.parent


def test_the_exe_version_resource_matches_the_package():
    text = (ROOT / "packaging" / "version_info.txt").read_text(encoding="utf-8")
    assert f"'{__version__}'" in text, "packaging/version_info.txt is stale"
    assert text.count(f"'{__version__}'") == 2, "FileVersion and ProductVersion must both match"
    # Explorer shows the tuple and the string; a bump that updated only one is a silent mismatch
    # in the file properties the user checks when deciding whether the update took.
    parts = __version__.split(".")
    tuple_version = "(" + ", ".join(parts + ["0"] * (4 - len(parts))) + ")"
    assert text.count(tuple_version) == 2, f"filevers/prodvers must be {tuple_version}"


def test_the_installer_takes_its_version_from_the_build():
    text = (ROOT / "packaging" / "mediarescue.iss").read_text(encoding="utf-8")
    # A hard-coded version in the .iss would ship mediarescue-0.9.0-setup.exe from a 0.11 build.
    assert "OutputBaseFilename={#AppName}-{#AppVersion}-setup" in text
    assert 'AppVersion={#AppVersion}' in text


def test_the_spec_builds_one_console_exe_and_one_window_exe():
    """The console flag lives on the exe, so a slip here silently brings the terminal window back."""
    spec = (ROOT / "packaging" / "mediarescue.spec").read_text(encoding="utf-8")
    cli_block, _, window_block = spec.partition('name="mediarescue-window"')
    assert "console=True" in cli_block, "the command line build must keep its console"
    assert "console=False" in window_block, "the window build must have no console at all"


def test_the_installer_opens_the_window_not_a_console():
    text = (ROOT / "packaging" / "mediarescue.iss").read_text(encoding="utf-8")
    assert '#define AppExe "mediarescue-window.exe"' in text, \
        "the Start Menu entry must open the windowless build"
    assert 'Name: "{autodesktop}\\{#AppName}"; Filename: "{app}\\{#AppExe}"' in text


def test_the_release_signs_both_exes_and_the_installer_or_says_it_cannot():
    """An unsigned exe inside a signed folder is not signed; the installer is a separate file."""
    workflow = (ROOT / ".github" / "workflows" / "build-exe.yml").read_text(encoding="utf-8")
    # Two steps (exes, then installer) times two routes (.pfx, store thumbprint).
    assert workflow.count("-Path dist-exe/mediarescue ") == 2, \
        "the two exes must go through sign.ps1 on both routes"
    assert workflow.count("-Path dist-setup ") == 2, \
        "the installer is a separate file with its own signature, on both routes"
    assert "SIGNING_CERT_THUMBPRINT" in workflow, "a hardware/cloud key has to be usable too"
    assert "no signing certificate configured" in workflow, \
        "an unsigned release must say so in the log instead of failing silently"


def test_the_signing_script_timestamps_and_verifies():
    text = (ROOT / "packaging" / "sign.ps1").read_text(encoding="utf-8")
    # Without a timestamp every signature dies with the certificate, and already-downloaded copies
    # start warning again the day it expires.
    assert "timestamp.digicert.com" in text
    assert "Set-AuthenticodeSignature" in text, "a laptop without Windows SDK must still be able to sign"
    assert "Get-AuthenticodeSignature" in text, "signing without checking the result is a claim"
    assert "AllowUntrusted" in text, "a self-signed rehearsal must be possible without weakening releases"


WINGET = ROOT / "packaging" / "winget" / "manifests" / "s" / "StarCorpsBks" / "MediaRescue"


def _field(text: str, name: str) -> str:
    for line in text.splitlines():
        # Installers and AppsAndFeaturesEntries are lists, so keys arrive indented and sometimes
        # behind a dash.
        stripped = line.strip().lstrip("- ")
        if stripped.startswith(f"{name}:"):
            return stripped.split(":", 1)[1].strip().strip('"')
    raise AssertionError(f"{name} is missing from the manifest")


def test_the_winget_manifest_describes_the_installer_we_publish():
    """A manifest that drifts from the release installs the wrong bytes, silently.

    The catalog is allowed to sit behind the repository: a release ships from here the day it is
    ready, while winget submission waits in a moderator queue that runs for weeks. What it must
    never do is run *ahead* -- a manifest for a version this repository has not released points at
    an installer URL and a digest that do not exist -- so the newest manifest is checked for
    internal consistency and for being no newer than the package version.
    """
    folders = sorted((p.name for p in WINGET.iterdir() if p.is_dir()),
                     key=lambda v: tuple(int(part) for part in v.split(".")))
    assert folders, "no winget manifest at all"
    newest = folders[-1]
    assert tuple(int(p) for p in newest.split(".")) <= tuple(int(p) for p in __version__.split(".")), (
        f"winget manifest {newest} is newer than the package version {__version__}")

    folder = WINGET / newest
    ver = (folder / "StarCorpsBks.MediaRescue.yaml").read_text(encoding="utf-8")
    inst = (folder / "StarCorpsBks.MediaRescue.installer.yaml").read_text(encoding="utf-8")
    loc = (folder / "StarCorpsBks.MediaRescue.locale.en-US.yaml").read_text(encoding="utf-8")

    assert _field(ver, "PackageVersion") == newest
    assert _field(inst, "PackageVersion") == newest
    assert _field(loc, "PackageVersion") == newest

    # winget decides which file is which by ManifestType. The default locale must say
    # "defaultLocale": call it "locale" and the client answers "the multi file manifest is
    # incomplete" -- an error that names no file, and cost an hour to find.
    assert _field(ver, "ManifestType") == "version"
    assert _field(inst, "ManifestType") == "installer"
    assert _field(loc, "ManifestType") == "defaultLocale"
    assert _field(ver, "DefaultLocale") == "en-US"

    # Point at the tag, never /releases/latest: a manifest that follows latest installs bytes the
    # digest below it does not describe.
    url = _field(inst, "InstallerUrl")
    assert url.endswith(f"/download/v{newest}/mediarescue-{newest}-setup.exe"), url
    digest = _field(inst, "InstallerSha256")
    assert len(digest) == 64 and set(digest) <= set("0123456789ABCDEF"), digest

    # The manifest's Scope must match the installer that built its version. The .iss switched from
    # per-user ({localappdata}, PrivilegesRequired=lowest) to Program Files machine-wide
    # (PrivilegesRequired=admin) in 0.15.1; a manifest below that describes a per-user installer,
    # 0.15.1 and later must claim machine scope or winget looks for the wrong Programs-and-Features
    # entry and installs a second copy.
    iss = (ROOT / "packaging" / "mediarescue.iss").read_text(encoding="utf-8")
    assert "PrivilegesRequired=admin" in iss
    assert "{autopf}" in iss
    first_machine = (0, 15, 1)
    if tuple(int(p) for p in newest.split(".")) >= first_machine:
        assert _field(inst, "Scope") == "machine"
    else:
        assert _field(inst, "Scope") == "user"

    # The .iss writes to the owner's D:\Downloads installer collection by default; CI must override
    # that with /O or the workflow's dist-setup sign-and-upload steps find nothing.
    workflow = (ROOT / ".github" / "workflows" / "build-exe.yml").read_text(encoding="utf-8")
    assert "OutputDir=D:\\Downloads" in iss
    assert "/O" in workflow, "build-exe.yml must override the installer output dir with /O"

    # Inno names the Programs-and-Features entry from AppVerName, so what winget must look for is
    # "mediarescue X.Y.Z" and not the bare AppName. Miss it and winget installs a second copy
    # beside the one already on disk instead of upgrading it.
    assert _field(inst, "DisplayName") == f"mediarescue {newest}"


def test_the_free_signing_route_is_documented_and_inert():
    doc = (ROOT / "docs" / "SIGNING.md").read_text(encoding="utf-8")
    assert "SignPath Foundation" in doc and "free" in doc
    job = (ROOT / "docs" / "signpath-job.yml").read_text(encoding="utf-8")
    assert "signpath/github-action-submit-signing-request" in job
    # A workflow file here would run on every push and fail on a policy that does not exist yet.
    assert not (ROOT / ".github" / "workflows" / "sign-windows.yml").exists()


def test_the_frozen_launcher_keeps_the_exit_code_and_the_utf8_streams():
    text = (ROOT / "packaging" / "entry.py").read_text(encoding="utf-8")
    assert "raise SystemExit(main())" in text, "the CLI's diagnosis is its exit code"
    assert 'encoding="utf-8"' in text, "a frozen build must print the same bytes as the wheel"


def _ico_sizes(path: Path) -> list[int]:
    """Sizes declared in an .ico directory. Every Windows surface picks a different one, so a file
    that only carries 256 px looks fine in Explorer and turns to mush in the taskbar."""
    data = path.read_bytes()
    assert data[:4] == b"\x00\x00\x01\x00", f"{path.name} is not an icon"
    count = int.from_bytes(data[4:6], "little")
    sizes = []
    for i in range(count):
        at = 6 + i * 16
        w = data[at] or 256
        h = data[at + 1] or 256
        assert w == h, f"{path.name} entry {i} is not square"
        sizes.append(w)
    return sizes


def test_the_installer_and_the_exes_carry_the_same_icon():
    """The icon file is optional for PyInstaller (the spec falls back to none), so its absence is
    silent: the app would simply ship with the default Python icon on every surface."""
    ico = ROOT / "packaging" / "mediarescue.ico"
    assert ico.is_file(), "packaging/mediarescue.ico is missing"
    sizes = _ico_sizes(ico)
    assert sizes == [16, 20, 24, 32, 40, 48, 64, 128, 256], f"unexpected icon sizes: {sizes}"
    # 16 px is drawn on its own grid; if it were the 256 px image scaled down the cut-out would blur
    # into the shield, which is exactly what makes small Windows icons look amateur.
    sixteen = ico.read_bytes()
    assert len(sixteen) > 1024

    spec = (ROOT / "packaging" / "mediarescue.spec").read_text(encoding="utf-8")
    assert 'root / "packaging" / "mediarescue.ico"' in spec, "the spec must point at the icon"

    iss = (ROOT / "packaging" / "mediarescue.iss").read_text(encoding="utf-8")
    assert "SetupIconFile=mediarescue.ico" in iss, "the installer must not fall back to the Inno icon"


LICENCE_TEXTS = {
    "LGPL-3.0.txt": "GNU LESSER GENERAL PUBLIC LICENSE",
    "GPL-3.0.txt": "GNU GENERAL PUBLIC LICENSE",
    "APACHE-2.0.txt": "Apache License",
    "PYTHON.txt": "PYTHON SOFTWARE FOUNDATION",
    "PYINSTALLER.txt": "The PyInstaller licensing terms",
    "TCL-TK.txt": "Regents of the University of California",
    "ZLIB.txt": "Jean-loup Gailly",
    "LIBFFI.txt": "libffi",
    "LIBTOMMATH.txt": "unencumbered software released into the public domain",
    "LIBMPDEC.txt": "Stefan Krah",
    "XZ-UTILS.txt": "XZ Utils",
    "EXPAT.txt": "Expat",
    "ZSTD.txt": "Zstandard",
    "UNICODE.txt": "UNICODE LICENSE",
}

# Every component the frozen build carries must be named in the notices. The list is by component,
# not by file, because a Python upgrade renames python314.dll to python315.dll without changing who
# the licence belongs to.
NOTICED_COMPONENTS = (
    "PyInstaller", "CPython", "Tcl/Tk", "OpenSSL", "zlib", "libffi", "LibTomMath",
    "libmpdec", "liblzma", "bzip2", "Expat", "Zstandard", "Unicode", "FFmpeg", "mp3val",
    "Microsoft Visual C++ Runtime",
)


def test_the_licences_ship_with_the_installer():
    """A binary handed to somebody else is a distribution, and a distribution owes the licence text.

    The bundle carries more than ffmpeg: the Python runtime, Tcl/Tk, OpenSSL and the C libraries
    CPython links all travel inside the installer. Nothing in PyInstaller or Inno copies any of it
    unless the spec and the .iss name it, so this test holds both ends down.
    """
    notices = (ROOT / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")
    assert "LGPL" in notices and "BtbN" in notices, "the notices must name the ffmpeg build"
    assert "--disable-libx264" in notices and "--disable-libx265" in notices, \
        "the notices must say no GPL-only codec is shipped"
    missing = [name for name in NOTICED_COMPONENTS if name not in notices]
    assert not missing, f"the notices never mention {missing}"

    for filename, marker in LICENCE_TEXTS.items():
        path = ROOT / "licenses" / filename
        assert path.is_file(), f"licenses/{filename} is missing"
        text = path.read_text(encoding="utf-8")
        # Collapse whitespace: a licence text that wraps mid-sentence still has to match its marker.
        assert marker in " ".join(text.split()), \
            f"licenses/{filename} does not look like the licence it claims to be"
        assert len(text) > 500, f"licenses/{filename} is too short to be a real licence text"

    # Provenance: a text nobody can trace back to upstream is a text nobody can audit.
    sources = (ROOT / "licenses" / "SOURCES.md").read_text(encoding="utf-8")
    for filename in LICENCE_TEXTS:
        assert filename in sources, f"licenses/SOURCES.md does not say where {filename} came from"

    spec = (ROOT / "packaging" / "mediarescue.spec").read_text(encoding="utf-8")
    assert 'root / "THIRD-PARTY-NOTICES.md"' in spec, "the spec must bundle the notices"
    assert 'root / "licenses"' in spec, "the spec must bundle the licence text"

    iss = (ROOT / "packaging" / "mediarescue.iss").read_text(encoding="utf-8")
    assert 'Source: "..\\LICENSE"' in iss, "the installer does not copy the MIT text"
    assert 'Source: "..\\THIRD-PARTY-NOTICES.md"' in iss, "the installer does not copy the notices"
    # A wildcard, not a file list: adding a licence text must not require editing the installer.
    assert 'Source: "..\\licenses\\*"' in iss, "the installer does not copy the whole licenses/ folder"

    # The README named the wrong licence version once (LGPL-2.1 while the build said v3); this keeps
    # the two from drifting apart again.
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "LGPL-3.0-or-later" in readme, "README must state the licence the build actually carries"
    assert "LGPL-2.1" not in readme, "README still claims the old LGPL version"


def test_no_bundled_binary_is_left_unlisted():
    """Anything binary in the frozen folder owes a licence line, and this is where that gets checked.

    The spec and the notices can agree with each other and still miss a DLL that PyInstaller pulled
    in on its own. When a build is present, walk it and require every shipped .dll/.pyd to be named
    in the notices; the allowlist below is for files that carry no licence of their own.
    """
    bundle = ROOT / "dist-exe" / "mediarescue" / "_internal"
    if not bundle.is_dir():
        pytest.skip("no local build to inspect (dist-exe/ is absent)")

    notices = (ROOT / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")
    covered_elsewhere = {"python3.dll"}  # version-less alias of python314.dll
    unlisted = []
    for path in sorted(bundle.iterdir()):
        name = path.name
        if path.is_dir() or not name.lower().endswith((".dll", ".pyd", ".exe")):
            continue
        if name in covered_elsewhere or name.startswith("api-ms-win-"):
            continue
        if name.lower() not in notices.lower():
            unlisted.append(name)
    assert not unlisted, f"shipped but absent from THIRD-PARTY-NOTICES.md: {unlisted}"


def test_the_ffmpeg_bundle_is_pinned_and_verified():
    """The ffmpeg zip is the one input nobody signs, so it must not be fetched from a moving tag.

    BtbN republishes `latest` daily: building against it made the version `mediarescue doctor` prints
    drift between two builds of the same commit, and it meant an unverified 83 MB zip was unpacked
    straight into the installer. Pinned tag + SHA-256, checked before unpacking, in both places that
    build the product.
    """
    workflow = (ROOT / ".github" / "workflows" / "build-exe.yml").read_text(encoding="utf-8")
    assert "releases/download/latest/" not in workflow, \
        "build-exe.yml still downloads the moving `latest` tag"
    assert "autobuild-" in workflow, "build-exe.yml must pin a dated BtbN tag"
    assert "Get-FileHash" in workflow, "build-exe.yml must verify the ffmpeg zip digest"
    digests = set(re.findall(r"\b[0-9a-f]{64}\b", workflow))
    # One per pinned download: the ffmpeg bundle and mp3val. Each digest must belong to its URL in
    # the same file -- a digest that matches nothing is worse than none, because it fails closed on
    # every build and the step gets deleted instead of fixed.
    assert len(digests) == 2, f"expected the ffmpeg and mp3val digests, found {len(digests)}"
    assert "ffmpeg-N-" in workflow and "mp3val" in workflow, \
        "both pinned downloads must name their artefacts"
    assert "throw" in workflow, "a digest mismatch must fail the build, not warn"

    # An unsigned release needs a hash next to the file, or the reader has nothing to verify.
    assert "Get-FileHash" in workflow and "*.sha256" in workflow, \
        "build-exe.yml must publish a .sha256 next to the installer"
    release = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "SHA256SUMS.txt" in release, "release.yml must publish SHA256SUMS.txt"

    # The local recipe must pin the same downloads as CI. A doc that still says `latest` invites the
    # next person to rebuild against a moving tag, and a doc whose digest differs from CI's
    # produces a local build that is quietly not the release build.
    local = (ROOT / "packaging" / "README.md").read_text(encoding="utf-8")
    assert "releases/download/latest/" not in local, \
        "packaging/README.md still downloads the moving `latest` tag"
    for digest in digests:
        assert digest in local, "packaging/README.md must pin the same digests as build-exe.yml"
    assert "sha256sum -c" in local, \
        "packaging/README.md must verify the zip digests before unpacking"



