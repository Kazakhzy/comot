"""Comot - comot video/foto dari Instagram, TikTok, Facebook, dan X.

Server kecil yang hanya bisa diakses dari komputer ini (127.0.0.1).
Video diunduh dengan yt-dlp, foto dengan gallery-dl.
"""
from __future__ import annotations

import gc
import glob
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import metadata
from pathlib import Path
from urllib.parse import urlparse

# Saat dijalankan lewat pythonw.exe tidak ada konsol sama sekali.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

import yt_dlp  # noqa: E402
from yt_dlp.utils import DownloadCancelled  # noqa: E402

APP_DIR = Path(__file__).resolve().parent
APP_ID = "comot"
APP_VERSION = "1.3.0"
HOST = "127.0.0.1"
BASE_PORT = 8765
CONFIG_PATH = APP_DIR / "config.json"
HISTORY_PATH = APP_DIR / "history.json"
HISTORY_LIMIT = 300
COOKIE_FILE = APP_DIR / "cookies.txt"
ASSETS = {"/icon.svg": "image/svg+xml", "/icon.png": "image/png"}
DEFAULT_DIR = Path.home() / "Downloads" / "Comot"
IDLE_EXIT_SECONDS = 300
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

PLATFORMS = [
    ("instagram", "Instagram", ("instagram.com", "instagr.am")),
    ("tiktok", "TikTok", ("tiktok.com",)),
    ("facebook", "Facebook", ("facebook.com", "fb.watch", "fb.com")),
    ("x", "X", ("x.com", "twitter.com", "t.co")),
]
PLATFORM_NAMES = {key: name for key, name, _ in PLATFORMS}
COOKIE_CHOICES = ("none", "firefox", "chrome", "edge", "brave", "file")
MODES = ("auto", "video", "photo", "audio")

VIDEO_EXT = {".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi", ".flv"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".avif", ".bmp"}
AUDIO_EXT = {".mp3", ".m4a", ".aac", ".opus", ".ogg", ".wav", ".flac"}

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
LOGIN_HINTS = ("login", "log in", "logged", "cookies", "private", "authenticat",
               "sign in", "restricted", "not authorized", "unauthorized", "401", "403")

lock = threading.Lock()
history_lock = threading.Lock()
jobs: dict[str, dict] = {}
job_order: list[str] = []
slots = threading.Semaphore(2)
last_seen = {"t": 0.0}
server_ref: dict = {}


# ---------------------------------------------------------------- konfigurasi

def load_config() -> dict:
    cfg = {"download_dir": str(DEFAULT_DIR), "cookies": "none"}
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if isinstance(data.get("download_dir"), str) and data["download_dir"].strip():
            cfg["download_dir"] = data["download_dir"]
        if data.get("cookies") in COOKIE_CHOICES:
            cfg["cookies"] = data["cookies"]
    except (OSError, ValueError):
        pass
    return cfg


config = load_config()


def save_config() -> None:
    CONFIG_PATH.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")


def download_dir() -> Path:
    # SOSMED_DL_DIR menimpa folder dari pengaturan (dipakai untuk uji coba).
    return Path(os.environ.get("SOSMED_DL_DIR") or config["download_dir"]).expanduser()


def ffmpeg_path() -> str | None:
    return shutil.which("ffmpeg")


# ------------------------------------------------------------------ utilitas

def detect_platform(url: str) -> str | None:
    host = (urlparse(url).hostname or "").lower()
    for key, _name, domains in PLATFORMS:
        if any(host == d or host.endswith("." + d) for d in domains):
            return key
    return None


def normalize_url(raw: str) -> str | None:
    raw = raw.strip()
    if not raw:
        return None
    if not re.match(r"^https?://", raw, re.I):
        if "://" in raw or "." not in raw:
            return None
        raw = "https://" + raw
    parsed = urlparse(raw)
    return raw if parsed.hostname else None


def human(n: float | None) -> str:
    if not n:
        return "0 B"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return ""


def file_kind(path: str) -> str:
    ext = os.path.splitext(path)[1].lower()
    if ext in VIDEO_EXT:
        return "video"
    if ext in IMAGE_EXT:
        return "image"
    if ext in AUDIO_EXT:
        return "audio"
    return "file"


def file_entry(path: str) -> dict:
    try:
        size = os.path.getsize(path)
    except OSError:
        size = 0
    return {"name": os.path.basename(path), "path": path, "size": human(size), "bytes": size,
            "kind": file_kind(path)}


def clean_error(text: str) -> str:
    text = ANSI_RE.sub("", str(text)).strip()
    text = re.sub(r"^ERROR:\s*", "", text)
    return text[:600]


def needs_login(text: str) -> bool:
    low = text.lower()
    return any(h in low for h in LOGIN_HINTS)


def set_job(job: dict, **changes) -> None:
    with lock:
        job.update(changes)


# ------------------------------------------------------------- video (yt-dlp)

class QuietLogger:
    def debug(self, msg):
        pass

    info = warning = error = debug


def run_ytdlp(job: dict, dest: Path, audio_only: bool) -> list[str]:
    def hook(d: dict) -> None:
        if job.get("_cancel"):
            raise DownloadCancelled("Dibatalkan")
        if d.get("tmpfilename"):
            job["_tmp"].add(d["tmpfilename"])
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            done = d.get("downloaded_bytes") or 0
            detail = f"{human(done)} / {human(total)}" if total else human(done)
            if d.get("speed"):
                detail += f" · {human(d['speed'])}/s"
            set_job(job, phase="downloading", progress=round(done * 100 / total, 1) if total else None, detail=detail)
        elif status == "finished":
            set_job(job, phase="processing", progress=100, detail="")

    ffmpeg = ffmpeg_path()
    opts: dict = {
        "outtmpl": {"default": str(dest / "%(uploader,uploader_id,channel|post).40B - %(id)s.%(ext)s")},
        "windowsfilenames": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "logger": QuietLogger(),
        "progress_hooks": [hook],
        "retries": 3,
        "fragment_retries": 3,
        "concurrent_fragment_downloads": 4,
        "socket_timeout": 30,
    }
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    if audio_only:
        if not ffmpeg:
            raise RuntimeError("NO_FFMPEG: audio mode needs ffmpeg, but it was not found on this computer.")
        opts["format"] = "ba/b"
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ]
    elif ffmpeg:
        opts["format"] = "bv*+ba/b"
        opts["format_sort"] = ["res", "vcodec:h264", "acodec:m4a"]
        opts["merge_output_format"] = "mp4"
    else:
        opts["format"] = "b"

    cookies = config["cookies"]
    if cookies == "file":
        if COOKIE_FILE.is_file():
            opts["cookiefile"] = str(COOKIE_FILE)
    elif cookies != "none":
        opts["cookiesfrombrowser"] = (cookies,)

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(job["url"], download=True)

    files: list[str] = []
    titles: list[str] = []
    uploaders: list[str] = []

    def walk(node: dict | None) -> None:
        if not node:
            return
        if node.get("title"):
            titles.append(str(node["title"]))
        for key in ("uploader", "channel", "uploader_id"):
            if node.get(key):
                uploaders.append(str(node[key]))
                break
        if "entries" in node:
            for entry in node.get("entries") or []:
                walk(entry)
            return
        for item in node.get("requested_downloads") or []:
            path = item.get("filepath")
            if path and os.path.isfile(path):
                files.append(path)

    walk(info)
    if titles and not job.get("title"):
        set_job(job, title=titles[0][:140])
    if uploaders and not job.get("uploader"):
        set_job(job, uploader=uploaders[0][:60])
    return files


# ------------------------------------------------------------ foto (gallery-dl)

def run_gallery(job: dict, dest: Path) -> list[str]:
    python = Path(sys.executable).with_name("python.exe")
    cmd = [str(python if python.is_file() else sys.executable), "-m", "gallery_dl", "-D", str(dest)]
    cookies = config["cookies"]
    if cookies == "file":
        if COOKIE_FILE.is_file():
            cmd += ["--cookies", str(COOKIE_FILE)]
    elif cookies != "none":
        cmd += ["--cookies-from-browser", cookies]
    cmd.append(job["url"])

    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", NO_COLOR="1")
    proc = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
        text=True, encoding="utf-8", errors="replace", env=env, creationflags=NO_WINDOW,
    )
    job["_proc"] = proc
    files: list[str] = []
    messages: list[str] = []
    assert proc.stdout is not None
    for line in proc.stdout:
        line = ANSI_RE.sub("", line).strip()
        if not line:
            continue
        candidate = line[2:] if line.startswith("# ") else line
        if os.path.isfile(candidate):
            if candidate not in files:
                files.append(candidate)
                set_job(job, progress=None, phase="photos", count=len(files), detail="")
        else:
            messages.append(line)
    proc.wait()
    job["_proc"] = None
    if not files and not job.get("_cancel"):
        errors = [m for m in messages if "[error]" in m] or messages
        text = re.sub(r"^\[[^\]]+\]\[[^\]]+\]\s*", "", errors[-1]) if errors else "No photos found at this link."
        raise RuntimeError(clean_error(text))
    return files


# ------------------------------------------------------------------ pekerjaan

def drop_job(job: dict) -> None:
    with lock:
        jobs.pop(job["id"], None)
        if job["id"] in job_order:
            job_order.remove(job["id"])


def cleanup_cancelled(job: dict) -> None:
    """Buang potongan file yang belum selesai, lalu hapus job dari daftar."""
    drop_job(job)
    # Diulang beberapa kali: potongan video yang sedang ditulis baru bisa dihapus setelah dilepas.
    for _attempt in range(3):
        gc.collect()
        for tmp in list(job.get("_tmp") or ()):
            leftovers = [tmp, *glob.glob(glob.escape(tmp) + "-Frag*")]
            if tmp.endswith(".part"):
                leftovers.append(tmp[:-5] + ".ytdl")
            for leftover in leftovers:
                try:
                    os.remove(leftover)
                except OSError:
                    pass
        time.sleep(0.8)


def process(job: dict) -> None:
    with slots:
        if job.get("_cancel") or job["id"] not in jobs:
            drop_job(job)
            return
        set_job(job, status="running", phase="fetching", detail="")
        mode = job["mode"]
        folder = PLATFORM_NAMES.get(job["platform"], "Lainnya")
        files: list[str] = []
        errors: list[str] = []
        try:
            dest = download_dir() / folder
            dest.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            set_job(job, status="error", phase="error", error="folder", error_detail=str(exc), detail="", finished=time.time())
            return

        if mode in ("auto", "video", "audio"):
            try:
                files += run_ytdlp(job, dest, audio_only=(mode == "audio"))
            except Exception as exc:  # yt-dlp melempar banyak jenis error
                if not job.get("_cancel"):
                    errors.append(clean_error(exc))
        if job.get("_cancel"):
            cleanup_cancelled(job)
            return

        has_video = any(file_kind(f) == "video" for f in files)
        if mode == "photo" or (mode == "auto" and not has_video):
            set_job(job, progress=None, phase="photos", count=0, detail="")
            try:
                for path in run_gallery(job, dest):
                    if path not in files:
                        files.append(path)
            except Exception as exc:
                errors.append(clean_error(exc))
        if job.get("_cancel"):
            cleanup_cancelled(job)
            return

        if files:
            set_job(job, status="done", phase="done", progress=100, detail="", finished=time.time(),
                    files=[file_entry(f) for f in files],
                    title=job.get("title") or os.path.basename(files[0]))
            save_history()
            return

        raw = " | ".join(dict.fromkeys(errors)) or "No downloadable media found."
        if "NO_FFMPEG" in raw:
            code = "ffmpeg"
        elif any(needs_login(e) for e in errors):
            code = "login"
        elif "unsupported url" in raw.lower():
            code = "unsupported"
        else:
            code = "failed"
        # "error" berisi kode; teksnya (Indonesia/Inggris) disusun di tampilan.
        set_job(job, status="error", phase="error", error=code, error_detail=raw, detail="", progress=None,
                finished=time.time())


# ------------------------------------------------------------------- riwayat

def save_history() -> None:
    with lock:
        done = [{k: v for k, v in jobs[i].items() if not k.startswith("_")}
                for i in job_order if jobs[i]["status"] == "done"][:HISTORY_LIMIT]
    with history_lock:
        tmp = HISTORY_PATH.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(done, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, HISTORY_PATH)
        except OSError:
            pass


def load_history() -> None:
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if not isinstance(data, list):
        return
    for item in data:
        if not isinstance(item, dict) or not isinstance(item.get("files"), list):
            continue
        paths = [f.get("path") for f in item["files"] if isinstance(f, dict)]
        files = [file_entry(p) for p in paths if isinstance(p, str) and os.path.isfile(p)]
        url = item.get("url")
        if not files or not isinstance(url, str):
            continue
        job = new_job(url, item.get("mode") if item.get("mode") in MODES else "auto")
        job.update(status="done", phase="done", progress=100, detail="", files=files,
                   title=str(item.get("title") or files[0]["name"])[:140],
                   uploader=str(item.get("uploader") or "")[:60],
                   created=float(item.get("created") or time.time()),
                   finished=float(item.get("finished") or item.get("created") or time.time()))
        jobs[job["id"]] = job
        job_order.append(job["id"])


def new_job(url: str, mode: str) -> dict:
    return {
        "id": uuid.uuid4().hex[:12],
        "url": url,
        "platform": detect_platform(url) or "other",
        "mode": mode,
        "status": "queued",
        "title": "",
        "uploader": "",
        "progress": None,
        "phase": "queued",
        "count": 0,
        "detail": "",
        "files": [],
        "error": "",
        "error_detail": "",
        "created": time.time(),
        "finished": None,
        # Kunci berawalan "_" hanya untuk dipakai di dalam server.
        "_cancel": False,
        "_tmp": set(),
        "_proc": None,
    }


def add_job(url: str, mode: str) -> dict:
    job = new_job(url, mode)
    with lock:
        jobs[job["id"]] = job
        job_order.insert(0, job["id"])
    threading.Thread(target=process, args=(job,), daemon=True).start()
    return job


def public_job(job: dict) -> dict:
    out = {k: v for k, v in job.items() if k != "files" and not k.startswith("_")}
    out["platform_name"] = PLATFORM_NAMES.get(job["platform"], "Lainnya")
    out["files"] = [{k: v for k, v in f.items() if k != "path"} for f in job["files"]]
    return out


def has_active_jobs() -> bool:
    with lock:
        return any(j["status"] in ("queued", "running") for j in jobs.values())


def pkg_version(name: str) -> str:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "?"


def pick_folder(initial: str, title: str) -> str | None:
    code = (
        "import sys, tkinter as tk\n"
        "from tkinter import filedialog\n"
        "root = tk.Tk(); root.withdraw(); root.attributes('-topmost', True)\n"
        "print(filedialog.askdirectory(initialdir=sys.argv[1], title=sys.argv[2]) or '')\n"
    )
    python = Path(sys.executable).with_name("python.exe")
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    result = subprocess.run(
        [str(python if python.is_file() else sys.executable), "-c", code, initial, title],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env=env, creationflags=NO_WINDOW, timeout=600,
    )
    if result.returncode != 0:
        raise RuntimeError("picker")
    path = result.stdout.strip()
    return os.path.normpath(path) if path else None


# ----------------------------------------------------------------- server HTTP

class Handler(BaseHTTPRequestHandler):
    server_version = "Comot"

    def log_message(self, *_args) -> None:
        pass

    # Hanya layani permintaan yang memang datang dari jendela app ini, supaya
    # situs lain yang terbuka di browser tidak bisa menyuruh app mengunduh.
    def allowed(self, post: bool) -> bool:
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if self.headers.get("Host", "") not in hosts:
            return False
        if post:
            origin = self.headers.get("Origin")
            if origin and origin not in {f"http://{h}" for h in hosts}:
                return False
            if "application/json" not in self.headers.get("Content-Type", ""):
                return False
        return True

    def send_json(self, obj, status: int = 200) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > 1_000_000:
            return {}
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except ValueError:
            return {}
        return data if isinstance(data, dict) else {}

    def do_GET(self) -> None:
        if not self.allowed(post=False):
            self.send_error(403)
            return
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            body = (APP_DIR / "index.html").read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
        elif path in ASSETS:
            try:
                body = (APP_DIR / "assets" / path[1:]).read_bytes()
            except OSError:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", ASSETS[path])
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "max-age=3600")
            self.end_headers()
            self.wfile.write(body)
        elif path == "/api/ping":
            self.send_json({"app": APP_ID})
        elif path == "/api/state":
            last_seen["t"] = time.time()
            with lock:
                listing = [public_job(jobs[i]) for i in job_order]
            self.send_json({
                "jobs": listing,
                "config": {"download_dir": str(download_dir()), "cookies": config["cookies"]},
                "ffmpeg": bool(ffmpeg_path()),
                "cookie_file": COOKIE_FILE.is_file(),
                "version": APP_VERSION,
                "versions": {"yt-dlp": pkg_version("yt-dlp"), "gallery-dl": pkg_version("gallery-dl")},
            })
        elif path.startswith("/files/"):
            self.serve_media(path)
        else:
            self.send_error(404)

    def job_file(self, job_id, index) -> str | None:
        with lock:
            job = jobs.get(str(job_id))
            try:
                path = job["files"][int(index)]["path"] if job else None
            except (IndexError, ValueError, TypeError):
                path = None
        return path if path and os.path.isfile(path) else None

    def serve_media(self, path: str) -> None:
        parts = path.split("/")
        target = self.job_file(parts[2], parts[3]) if len(parts) == 4 else None
        if not target:
            self.send_error(404)
            return
        size = os.path.getsize(target)
        start, end, status = 0, size - 1, 200
        match = re.match(r"bytes=(\d*)-(\d*)$", self.headers.get("Range", "").strip())
        if match and (match.group(1) or match.group(2)):
            if match.group(1):
                start = int(match.group(1))
                end = min(int(match.group(2)), size - 1) if match.group(2) else size - 1
            else:
                start = max(0, size - int(match.group(2)))
            if start > end or start >= size:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{size}")
                self.end_headers()
                return
            status = 206
        self.send_response(status)
        self.send_header("Content-Type", mimetypes.guess_type(target)[0] or "application/octet-stream")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        try:
            with open(target, "rb") as fh:
                fh.seek(start)
                remaining = end - start + 1
                while remaining > 0:
                    chunk = fh.read(min(65536, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)
        except (ConnectionError, OSError):
            pass

    def do_POST(self) -> None:
        if not self.allowed(post=True):
            self.send_error(403)
            return
        path = urlparse(self.path).path
        data = self.read_body()

        if path == "/api/download":
            mode = data.get("mode") if data.get("mode") in MODES else "auto"
            raw_urls = re.split(r"\s+", str(data.get("text") or ""))
            urls = list(dict.fromkeys(u for u in (normalize_url(r) for r in raw_urls) if u))[:25]
            if not urls:
                self.send_json({"error": "no_links"}, 400)
                return
            self.send_json({"added": [add_job(u, mode)["id"] for u in urls]})

        elif path == "/api/config":
            if data.get("cookies") in COOKIE_CHOICES:
                config["cookies"] = data["cookies"]
            folder = data.get("download_dir")
            if isinstance(folder, str) and folder.strip():
                target = Path(folder.strip()).expanduser()
                if not target.is_absolute():
                    self.send_json({"error": "folder_relative"}, 400)
                    return
                try:
                    target.mkdir(parents=True, exist_ok=True)
                except OSError as exc:
                    self.send_json({"error": "folder_bad", "detail": str(exc)}, 400)
                    return
                config["download_dir"] = str(target)
            save_config()
            self.send_json({"ok": True})

        elif path == "/api/pick-folder":
            try:
                chosen = pick_folder(str(download_dir()), str(data.get("title") or "Pilih folder")[:80])
            except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
                self.send_json({"error": "picker"}, 500)
                return
            self.send_json({"path": chosen})

        elif path in ("/api/open", "/api/reveal"):
            target = self.job_file(data.get("job"), data.get("file", 0))
            if not target:
                self.send_json({"error": "file_gone"}, 404)
                return
            if path == "/api/open":
                os.startfile(target)  # noqa: S606 - file hasil unduhan sendiri
            else:
                subprocess.Popen(["explorer", f"/select,{target}"])
            self.send_json({"ok": True})

        elif path == "/api/open-folder":
            folder = download_dir()
            try:
                folder.mkdir(parents=True, exist_ok=True)
                os.startfile(folder)  # noqa: S606
            except OSError as exc:
                self.send_json({"error": "open_failed", "detail": str(exc)}, 500)
                return
            self.send_json({"ok": True})

        elif path == "/api/clear":
            wanted = ("error",) if data.get("what") == "errors" else ("done", "error")
            with lock:
                for job_id in [i for i in job_order if jobs[i]["status"] in wanted]:
                    job_order.remove(job_id)
                    del jobs[job_id]
            save_history()
            self.send_json({"ok": True})

        elif path in ("/api/cancel", "/api/remove", "/api/retry"):
            with lock:
                job = jobs.get(str(data.get("job")))
            if not job:
                self.send_json({"error": "job_gone"}, 404)
                return
            active = job["status"] in ("queued", "running")
            if path == "/api/cancel" and active:
                job["_cancel"] = True
                if job["status"] == "queued":
                    drop_job(job)
                else:
                    set_job(job, phase="cancelling")
                    proc = job.get("_proc")
                    if proc is not None:
                        try:
                            proc.terminate()
                        except OSError:
                            pass
            elif path == "/api/remove" and not active:
                drop_job(job)
                save_history()
            elif path == "/api/retry" and job["status"] == "error":
                drop_job(job)
                add_job(job["url"], job["mode"])
            self.send_json({"ok": True})

        elif path == "/api/quit":
            self.send_json({"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()

        else:
            self.send_error(404)


# -------------------------------------------------------------------- startup

def already_running(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/api/ping", timeout=1.5) as resp:
            return json.loads(resp.read().decode("utf-8")).get("app") == APP_ID
    except (OSError, ValueError):
        return False


def open_ui(url: str) -> None:
    candidates = [
        r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
        r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
        r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
        r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
        r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
    ]
    for candidate in candidates:
        exe = os.path.expandvars(candidate)
        if os.path.isfile(exe):
            subprocess.Popen([exe, f"--app={url}", "--window-size=960,860"])
            return
    webbrowser.open(url)


def idle_watchdog(server: ThreadingHTTPServer) -> None:
    # Jendela app ditutup -> tidak ada lagi yang memanggil /api/state -> berhenti sendiri.
    while True:
        time.sleep(15)
        seen = last_seen["t"]
        if seen and time.time() - seen > IDLE_EXIT_SECONDS and not has_active_jobs():
            server.shutdown()
            return


def main() -> None:
    show_ui = "--no-browser" not in sys.argv
    server = None
    for port in range(BASE_PORT, BASE_PORT + 10):
        if already_running(port):
            if show_ui:
                open_ui(f"http://{HOST}:{port}/")
            return
        try:
            server = ThreadingHTTPServer((HOST, port), Handler)
            break
        except OSError:
            continue
    if server is None:
        print("Tidak ada port kosong untuk menjalankan app.")
        sys.exit(1)

    server.daemon_threads = True
    load_history()
    url = f"http://{HOST}:{server.server_address[1]}/"
    print(f"Comot jalan di {url}")
    threading.Thread(target=idle_watchdog, args=(server,), daemon=True).start()
    if show_ui:
        open_ui(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
