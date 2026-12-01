"""Find the local media tools or install the pinned Windows build for this user."""
import hashlib
from http.client import HTTPException
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import threading
from urllib.request import urlopen
from zipfile import ZipFile, BadZipFile


BUILD = "ffmpeg-9.1-essentials_build"
URL = f"https://github.com/GyanD/codexffmpeg/releases/download/9.1/{BUILD}.zip"
SHA256 = "b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd"
SIZE = 119467219
NAMES = ("ffmpeg", "ffprobe")
_lock = threading.RLock()
_progress = {}


def folder():
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "DWBColabKit/tools" / BUILD


def version(path, name):
    if not path or not Path(path).is_file():
        return ""
    try:
        check = subprocess.run([str(path), "-version"], capture_output=True, timeout=5,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired):
        return ""
    prefix = (name + " version ").encode()
    if check.returncode or not check.stdout.startswith(prefix):
        return ""
    parts = check.stdout[len(prefix):].split(maxsplit=1)
    return parts[0].decode("ascii", "replace") if parts else ""


def find():
    for source, paths in (("kit", [folder() / (n + ".exe") for n in NAMES]),
                          ("system", [shutil.which(n) for n in NAMES])):
        versions = [version(p, n) for p, n in zip(paths, NAMES)]
        if all(versions):
            return paths, {"state": "ready", "source": source, "version": versions[0]}
    return None, {"state": "missing"}


def update(**values):
    with _lock:
        _progress.clear()
        _progress.update(values)


def install():
    try:
        dest = folder()
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            work = Path(tmp)
            archive = work / "build.zip"
            sha = hashlib.sha256()
            received = 0
            # B310 is suppressed: fixed HTTPS release URL; archive size and SHA-256 are verified.
            with urlopen(URL, timeout=60) as response, archive.open("wb") as output:  # nosec B310
                while block := response.read(1024 * 1024):
                    received += len(block)
                    if received > SIZE:
                        raise ValueError("ขนาดไฟล์ดาวน์โหลดไม่ตรงกับรุ่นที่กำหนด")
                    output.write(block)
                    sha.update(block)
                    update(state="installing", phase="download", percent=received * 100 // SIZE)
            if received != SIZE or sha.hexdigest() != SHA256:
                raise ValueError("ตรวจสอบไฟล์ดาวน์โหลดไม่ผ่าน กรุณาลองใหม่")
            update(state="installing", phase="verify")
            with ZipFile(archive) as bundle:
                for name in NAMES:
                    exe = name + ".exe"
                    with bundle.open(f"{BUILD}/bin/{exe}") as src, (work / exe).open("wb") as out:
                        shutil.copyfileobj(src, out)
                    if not version(work / exe, name):
                        raise ValueError("เครื่องนี้เปิด " + exe + " ไม่ได้")
            dest.mkdir(exist_ok=True)
            for name in NAMES:
                exe = name + ".exe"
                os.replace(work / exe, dest / exe)
        update()
    except ValueError as exc:
        update(state="error", message=str(exc))
    except (OSError, HTTPException, BadZipFile, KeyError, EOFError) as exc:
        update(state="error", message=f"ติดตั้งไม่สำเร็จ ตรวจอินเทอร์เน็ตและพื้นที่ว่าง แล้วลองใหม่ ({type(exc).__name__})")
    finally:
        with _lock:
            if _progress.get("state") == "installing":
                update(state="error", message="การติดตั้งหยุดก่อนเสร็จ กรุณาลองใหม่")


def status(start=False):
    with _lock:
        if _progress.get("state") == "installing":
            return _progress.copy()
        _, detected = find()
        if detected["state"] == "ready":
            return detected
        if os.name != "nt" or platform.machine().lower() not in {"amd64", "x86_64"}:
            return {"state": "unsupported", "message": "เครื่องนี้ต้องติดตั้ง FFmpeg และ ffprobe ผ่านระบบก่อนรวมคลิป"}
        if start:
            update(state="installing", phase="download", percent=0)
            threading.Thread(target=install, daemon=True).start()
        return _progress.copy() or detected
