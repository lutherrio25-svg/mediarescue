"""A windowed build must not flash a terminal per child process.

The flag has to reach EVERY subprocess the package spawns — one unflagged call site is one
flashing console per scan. These tests pin the plumbing, not the Windows behaviour."""
import subprocess
import sys
from pathlib import Path

import pytest

from mediarescue import external, ffmpeg, source, subproc


@pytest.mark.skipif(sys.platform != "win32", reason="CREATE_NO_WINDOW is a Windows concept")
def test_no_window_carries_create_no_window():
    assert subproc.NO_WINDOW["creationflags"] == subprocess.CREATE_NO_WINDOW


def _recorder(monkeypatch, module):
    captured = {}

    def fake_run(cmd, **kwargs):
        captured.update(kwargs)
        return subprocess.CompletedProcess(cmd, 0, stdout='{"results": []}', stderr="")

    monkeypatch.setattr(module.subprocess, "run", fake_run)
    return captured


def test_ffmpeg_run_passes_the_hidden_window_flag(monkeypatch):
    cap = _recorder(monkeypatch, ffmpeg)
    ffmpeg.run(["ffmpeg", "-version"])
    assert cap.get("creationflags", 0) == subproc.NO_WINDOW.get("creationflags", 0)


def test_mp3val_passes_the_hidden_window_flag(monkeypatch):
    cap = _recorder(monkeypatch, external)
    external.run_mp3val("mp3val", Path("copy.mp3"))
    assert cap.get("creationflags", 0) == subproc.NO_WINDOW.get("creationflags", 0)


def test_tvly_search_passes_the_hidden_window_flag(monkeypatch):
    cap = _recorder(monkeypatch, source)
    monkeypatch.setattr(source, "_tvly_command", lambda: ["tvly"])
    assert source._search_tvly("query") == []
    assert cap.get("creationflags", 0) == subproc.NO_WINDOW.get("creationflags", 0)
