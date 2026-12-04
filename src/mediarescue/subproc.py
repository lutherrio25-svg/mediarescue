"""Spawn child processes without flashing a console window.

The windowed build (`mediarescue-window.exe`) owns no console, and Windows hands every
console-subsystem child it spawns (ffmpeg, ffprobe, mp3val, tvly) a brand-new one — so one scan
popped a terminal per probe and one repair popped them again per step. Passing CREATE_NO_WINDOW to
every spawn keeps the children exactly as invisible as their piped output already is. On platforms
without the concept the dict is empty and nothing changes."""
import subprocess

NO_WINDOW: dict = ({"creationflags": subprocess.CREATE_NO_WINDOW}
                   if hasattr(subprocess, "CREATE_NO_WINDOW") else {})
