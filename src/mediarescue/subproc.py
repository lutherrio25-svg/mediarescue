"""Spawn child processes invisibly -- and never leave one orphaned behind.

The windowed build (`mediarescue-window.exe`) owns no console, and Windows hands every
console-subsystem child it spawns (ffmpeg, ffprobe, mp3val, tvly) a brand-new one — so one scan
popped a terminal per probe and one repair popped them again per step. Passing CREATE_NO_WINDOW to
every spawn keeps the children exactly as invisible as their piped output already is. On platforms
without the concept the dict is empty and nothing changes.

Invisibility is half of it: the close button must also *end* the work. Windows does not take a
child down with its parent, so a repair killed mid-ffmpeg would keep burning CPU on files nobody
can see. `run_tracked` registers every tool it starts and `kill_children` ends them all — that is
what the window's close button calls.
"""
import contextlib
import subprocess

NO_WINDOW: dict = ({"creationflags": subprocess.CREATE_NO_WINDOW}
                   if hasattr(subprocess, "CREATE_NO_WINDOW") else {})

_RUNNING: set = set()


def run_tracked(cmd, *, timeout=None, capture_output=False, text=False, errors=None,
                check=False) -> subprocess.CompletedProcess:
    """`subprocess.run` with the child registered for `kill_children`.

    Returns the same `CompletedProcess` shape the call sites have always read
    (`returncode`, `stdout`, `stderr`), so nothing above this line changes.
    """
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE if capture_output else None,
        stderr=subprocess.PIPE if capture_output else None,
        text=text, errors=errors, **NO_WINDOW)
    _RUNNING.add(process)
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        raise
    finally:
        _RUNNING.discard(process)
    done = subprocess.CompletedProcess(cmd, process.returncode, stdout, stderr)
    if check and done.returncode:
        raise subprocess.CalledProcessError(done.returncode, cmd, stdout, stderr)
    return done


def kill_children() -> None:
    """End every tool this module started — what the window's close button must leave behind."""
    for process in list(_RUNNING):
        with contextlib.suppress(OSError):
            process.kill()
    _RUNNING.clear()
