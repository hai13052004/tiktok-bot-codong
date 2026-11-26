import asyncio
import json
import os
import random
import sys
import time
from contextlib import asynccontextmanager
from urllib.parse import quote

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import tts
from fortune import make_fortune, make_shoutout
from ingest import LiveRunner
from lines import IDLE_LINES, THANKS_LIKE_LINES, THANKS_VIEWER_LINES
from state import parse_birth
from textsafe import safe_nick

CONFIG_FILE = "config.json"
MUSIC_DIR = "music"
AUDIO_EXTS = (".mp3", ".m4a", ".webm", ".ogg", ".wav")
MAX_QUEUE = 30
MAX_PER_USER = 2
SHOW_TIMEOUT = 60
NO_AUDIO_TIME = 15
AVATARS = True
IDLE_ON = True
IDLE_MIN = 7
IDLE_MAX = 7
SHOW_NOTE = True
THANKS_COOLDOWN = 45

clients = set()
pending = []
shoutouts = []
current = None
recent = {}
wake = None
done = None
play_lock = None
idle_playing = False
bag = []
thanks_msg = None
last_thanks_at = 0
live_runner = None
dl_state = {"busy": False, "msg": ""}
cfg = {
    "username": "",
    "auto_connect": False,
    "show_note": True,
    "idle_on": True,
    "bgm_on": True,
    "bgm_vol": 0.25,
    "bgm_duck": 0.06,
}


def load_cfg():
    global SHOW_NOTE, IDLE_ON
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            cfg.update(data)
        except Exception as e:
            print("Loi doc config:", e, flush=True)
    SHOW_NOTE = bool(cfg.get("show_note", True))
    IDLE_ON = bool(cfg.get("idle_on", True))
    cfg["bgm_on"] = bool(cfg.get("bgm_on", True))
    cfg["bgm_vol"] = max(0.0, min(1.0, float(cfg.get("bgm_vol", 0.25))))
    cfg["bgm_duck"] = max(0.0, min(1.0, float(cfg.get("bgm_duck", 0.06))))


def save_cfg():
    cfg["show_note"] = SHOW_NOTE
    cfg["idle_on"] = IDLE_ON
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print("Loi luu config:", e, flush=True)


def list_music():
    os.makedirs(MUSIC_DIR, exist_ok=True)
    tracks = []
    for name in sorted(os.listdir(MUSIC_DIR)):
        if name.lower().endswith(AUDIO_EXTS):
            p = os.path.join(MUSIC_DIR, name)
            if os.path.isfile(p):
                tracks.append({
                    "name": name,
                    "url": "/music/" + quote(name),
                    "size_mb": round(os.path.getsize(p) / (1024 * 1024), 2),
                })
    return tracks


async def broadcast(msg):
    dead = []
    for ws in list(clients):
        try:
            await ws.send_text(json.dumps(msg, ensure_ascii=False))
        except Exception:
            dead.append(ws)
    for ws in dead:
        clients.discard(ws)


def item(j):
    return {"nick": j["nick"], "kind": j["kind"], "avatar": j["avatar"]}


def queue_msg():
    return {
        "type": "queue",
        "items": [item(j) for j in pending],
        "current": item(current) if current else None,
    }


def config_msg():
    return {
        "type": "config",
        "show_note": SHOW_NOTE,
        "bgm_on": cfg["bgm_on"],
        "bgm_vol": cfg["bgm_vol"],
        "bgm_duck": cfg["bgm_duck"],
        "tracks": [t["url"] for t in list_music()],
    }


def next_line():
    global bag
    if not bag:
        bag = IDLE_LINES[:]
        random.shuffle(bag)
    return bag.pop()


def clean_avatar(nick, avatar):
    av = (avatar or "")[:500]
    if not AVATARS or nick == "bạn" or not av.startswith("https://"):
        return ""
    return av


async def enqueue_internal(nick, birth, kind="que", avatar="", uid=""):
    birth = parse_birth("@" + birth)
    if not birth:
        return {"ok": False, "reason": "ngay sinh khong hop le"}
    if len(pending) >= MAX_QUEUE:
        return {"ok": False, "reason": "hang doi day"}
    if uid:
        if sum(1 for p in pending if p["uid"] == uid) >= MAX_PER_USER:
            return {"ok": False, "reason": "gioi han luot"}
        key = (uid, birth, kind)
        if time.time() - recent.get(key, 0) < 10:
            return {"ok": False, "reason": "trung lap"}
        if len(recent) > 500:
            recent.clear()
        recent[key] = time.time()
    nick = safe_nick(nick)
    av = clean_avatar(nick, avatar)
    k = "phongthuy" if kind == "phongthuy" else "que"
    pending.append({"nick": nick, "birth": birth, "kind": k, "avatar": av, "uid": uid})
    if idle_playing:
        done.set()
    wake.set()
    await broadcast(queue_msg())
    return {"ok": True, "size": len(pending)}


async def enqueue_shoutout(nick, avatar="", roses=10):
    nick = safe_nick(nick, limit=26)
    av = clean_avatar(nick, avatar)
    shoutouts.append({"nick": nick, "avatar": av, "roses": roses, "kind": "reoten"})
    if idle_playing:
        done.set()
    wake.set()
    return {"ok": True}


async def queue_like_thanks(likes, viewers):
    global thanks_msg
    thanks_msg = random.choice(THANKS_LIKE_LINES).format(likes=likes, viewers=viewers)
    wake.set()


async def queue_viewer_thanks(viewers, likes):
    global thanks_msg
    thanks_msg = random.choice(THANKS_VIEWER_LINES).format(viewers=viewers, likes=likes)
    wake.set()


async def run_job(job):
    text = make_fortune(job["nick"], job["birth"], job["kind"])
    path = await tts.synth(text)
    audio = "/audio/" + os.path.basename(path) if path else None
    done.clear()
    await broadcast({
        "type": "show",
        "nick": job["nick"],
        "birth": job["birth"],
        "kind": job["kind"],
        "avatar": job["avatar"],
        "text": text,
        "audio": audio,
    })
    wait = SHOW_TIMEOUT if audio else NO_AUDIO_TIME
    try:
        await asyncio.wait_for(done.wait(), wait)
    except asyncio.TimeoutError:
        pass
    await broadcast({"type": "hide"})


async def run_shoutout(s):
    text = make_shoutout(s["nick"], s["roses"])
    path = await tts.synth(text)
    audio = "/audio/" + os.path.basename(path) if path else None
    done.clear()
    await broadcast({
        "type": "show",
        "nick": s["nick"],
        "birth": f"Tặng {s['roses']} hoa hồng",
        "kind": "reoten",
        "avatar": s["avatar"],
        "text": text,
        "audio": audio,
    })
    wait = SHOW_TIMEOUT if audio else NO_AUDIO_TIME
    try:
        await asyncio.wait_for(done.wait(), wait)
    except asyncio.TimeoutError:
        pass
    await broadcast({"type": "hide"})


async def speak(text, force=False):
    global idle_playing
    async with play_lock:
        if not force and (pending or shoutouts or current):
            return
        idle_playing = True
        try:
            path = await tts.synth(text)
            if not force and (pending or shoutouts or current):
                return
            done.clear()
            audio = "/audio/" + os.path.basename(path) if path else None
            await broadcast({"type": "say", "text": text, "audio": audio})
            wait = SHOW_TIMEOUT if audio else NO_AUDIO_TIME
            try:
                await asyncio.wait_for(done.wait(), wait)
            except asyncio.TimeoutError:
                pass
            await broadcast({"type": "unsay"})
        finally:
            idle_playing = False


async def worker():
    global current, thanks_msg, last_thanks_at
    while True:
        await wake.wait()
        if shoutouts:
            s = shoutouts.pop(0)
            current = s
            try:
                async with play_lock:
                    await run_shoutout(s)
            except Exception as e:
                print("shoutout loi:", type(e).__name__, e, flush=True)
                await broadcast({"type": "hide"})
            current = None
            await asyncio.sleep(1)
            continue

        if pending:
            current = pending.pop(0)
            await broadcast(queue_msg())
            try:
                async with play_lock:
                    await run_job(current)
            except Exception as e:
                print("worker loi:", type(e).__name__, e, flush=True)
                await broadcast({"type": "hide"})
            current = None
            await broadcast(queue_msg())
            await asyncio.sleep(1)
            continue

        if thanks_msg and time.time() - last_thanks_at >= THANKS_COOLDOWN:
            msg = thanks_msg
            thanks_msg = None
            last_thanks_at = time.time()
            try:
                await speak(msg, force=True)
            except Exception as e:
                print("thanks loi:", type(e).__name__, e, flush=True)
            await asyncio.sleep(1)
            continue

        wake.clear()


async def idle_loop():
    global thanks_msg, last_thanks_at
    last = time.time()
    gap = random.uniform(IDLE_MIN, IDLE_MAX)
    while True:
        await asyncio.sleep(1)
        now = time.time()
        if current or pending or shoutouts or idle_playing or not clients:
            last = now
            gap = random.uniform(IDLE_MIN, IDLE_MAX)
            continue
        if thanks_msg and now - last_thanks_at >= THANKS_COOLDOWN:
            msg = thanks_msg
            thanks_msg = None
            last_thanks_at = now
            try:
                await speak(msg)
            except Exception as e:
                print("thanks idle loi:", type(e).__name__, e, flush=True)
            last = time.time()
            continue
        if not IDLE_ON:
            last = now
            continue
        if now - last >= gap:
            try:
                await speak(next_line())
            except Exception as e:
                print("idle loi:", type(e).__name__, e, flush=True)
            last = time.time()
            gap = random.uniform(IDLE_MIN, IDLE_MAX)


async def janitor():
    while True:
        tts.cleanup()
        await asyncio.sleep(600)


async def on_live_job(job):
    await enqueue_internal(
        job["nick"],
        job["birth"],
        job["kind"],
        job.get("avatar", ""),
        job.get("user_id", ""),
    )


async def download_youtube_task(url):
    global dl_state
    dl_state = {"busy": True, "msg": "Đang tải audio từ YouTube..."}
    os.makedirs(MUSIC_DIR, exist_ok=True)
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--no-playlist",
        "--restrict-filenames",
        "--max-filesize", "60m",
        "-f", "bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio",
        "-o", os.path.join(MUSIC_DIR, "%(title).50s-%(id)s.%(ext)s"),
        url,
    ]
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        out, _ = await asyncio.wait_for(proc.communicate(), timeout=180)
        txt = out.decode("utf-8", errors="ignore").strip()
        if proc.returncode == 0:
            dl_state = {"busy": False, "msg": "Tải nhạc thành công!"}
            await broadcast(config_msg())
        else:
            last_line = txt.splitlines()[-1] if txt else "Loi khong ro"
            dl_state = {"busy": False, "msg": "Lỗi tải: " + last_line[:160]}
    except Exception as e:
        dl_state = {"busy": False, "msg": f"Lỗi tải: {type(e).__name__}: {e}"}


@asynccontextmanager
async def lifespan(app):
    global wake, done, play_lock, live_runner
    load_cfg()
    wake = asyncio.Event()
    done = asyncio.Event()
    play_lock = asyncio.Lock()
    live_runner = LiveRunner(
        on_job=on_live_job,
        on_shoutout=enqueue_shoutout,
        on_like_milestone=queue_like_thanks,
        on_viewer_thanks=queue_viewer_thanks,
    )
    if cfg.get("auto_connect") and cfg.get("username"):
        try:
            await live_runner.start(cfg["username"])
        except Exception as e:
            print("Auto connect loi:", e, flush=True)
    tasks = [
        asyncio.create_task(worker()),
        asyncio.create_task(janitor()),
        asyncio.create_task(idle_loop()),
    ]
    yield
    await live_runner.stop()
    for t in tasks:
        t.cancel()


os.makedirs(tts.AUDIO_DIR, exist_ok=True)
os.makedirs("static", exist_ok=True)
os.makedirs(MUSIC_DIR, exist_ok=True)
app = FastAPI(lifespan=lifespan)
app.mount("/audio", StaticFiles(directory=tts.AUDIO_DIR), name="audio")
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/music", StaticFiles(directory=MUSIC_DIR), name="music")


class Job(BaseModel):
    nick: str
    birth: str
    kind: str = "que"
    avatar: str = ""
    uid: str = ""


class LiveStartReq(BaseModel):
    username: str
    auto_connect: bool = False


class TestShoutoutReq(BaseModel):
    nick: str = "Khách Vip"


class BgmConfigReq(BaseModel):
    bgm_on: bool
    bgm_vol: float
    bgm_duck: float


class BgmDownloadReq(BaseModel):
    url: str


class BgmDeleteReq(BaseModel):
    name: str


@app.get("/")
async def index():
    return FileResponse("index.html")


@app.get("/admin")
async def admin_page():
    return FileResponse("admin.html")


@app.post("/api/enqueue")
async def enqueue(j: Job):
    return await enqueue_internal(j.nick, j.birth, j.kind, j.avatar, j.uid)


@app.post("/api/skip")
async def skip():
    done.set()
    return {"ok": True}


@app.post("/api/clear")
async def clear():
    pending.clear()
    shoutouts.clear()
    await broadcast(queue_msg())
    return {"ok": True}


@app.post("/api/say")
async def say_now():
    asyncio.create_task(speak(next_line()))
    return {"ok": True}


@app.post("/api/idle/{state}")
async def idle_switch(state: str):
    global IDLE_ON
    IDLE_ON = state == "on"
    save_cfg()
    if not IDLE_ON and idle_playing:
        done.set()
    return {"ok": True, "idle": IDLE_ON}


@app.post("/api/note/{state}")
async def note_switch(state: str):
    global SHOW_NOTE
    SHOW_NOTE = state == "on"
    save_cfg()
    await broadcast(config_msg())
    return {"ok": True, "show_note": SHOW_NOTE}


@app.post("/api/bgm/config")
async def bgm_config(req: BgmConfigReq):
    cfg["bgm_on"] = bool(req.bgm_on)
    cfg["bgm_vol"] = max(0.0, min(1.0, float(req.bgm_vol)))
    cfg["bgm_duck"] = max(0.0, min(1.0, float(req.bgm_duck)))
    save_cfg()
    await broadcast(config_msg())
    return {"ok": True}


@app.post("/api/bgm/next")
async def bgm_next():
    await broadcast({"type": "bgm_next"})
    return {"ok": True}


@app.post("/api/bgm/download")
async def bgm_download(req: BgmDownloadReq):
    url = req.url.strip()
    if not url.startswith(("https://", "http://")):
        return {"ok": False, "reason": "Link khong hop le"}
    if dl_state["busy"]:
        return {"ok": False, "reason": "Dang tai bai khac, vui long doi"}
    asyncio.create_task(download_youtube_task(url))
    return {"ok": True}


@app.post("/api/bgm/delete")
async def bgm_delete(req: BgmDeleteReq):
    name = os.path.basename(req.name)
    p = os.path.join(MUSIC_DIR, name)
    if os.path.isfile(p):
        os.remove(p)
        await broadcast(config_msg())
        return {"ok": True}
    return {"ok": False, "reason": "Khong tim thay file"}


@app.post("/api/live/start")
async def live_start(req: LiveStartReq):
    clean = req.username.strip().lstrip("@")
    if not clean:
        return {"ok": False, "reason": "Vui long nhap username TikTok"}
    cfg["username"] = clean
    cfg["auto_connect"] = bool(req.auto_connect)
    save_cfg()
    await live_runner.start(clean)
    return {"ok": True, "live": live_runner.snapshot()}


@app.post("/api/live/stop")
async def live_stop():
    cfg["auto_connect"] = False
    save_cfg()
    await live_runner.stop()
    return {"ok": True, "live": live_runner.snapshot()}


@app.post("/api/test/shoutout")
async def test_shoutout(req: TestShoutoutReq):
    await enqueue_shoutout(req.nick, "", 10)
    return {"ok": True}


@app.get("/api/admin/status")
async def admin_status():
    return {
        "live": live_runner.snapshot() if live_runner else {},
        "saved_username": cfg.get("username", ""),
        "auto_connect": cfg.get("auto_connect", False),
        "show_note": SHOW_NOTE,
        "idle_on": IDLE_ON,
        "bgm_on": cfg["bgm_on"],
        "bgm_vol": cfg["bgm_vol"],
        "bgm_duck": cfg["bgm_duck"],
        "tracks": list_music(),
        "dl_state": dl_state,
        "queue_len": len(pending),
        "shoutout_len": len(shoutouts),
        "clients": len(clients),
        "current": item(current) if current else None,
    }


@app.get("/api/state")
async def state():
    return queue_msg()


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    await ws.send_text(json.dumps(config_msg(), ensure_ascii=False))
    await ws.send_text(json.dumps(queue_msg(), ensure_ascii=False))
    try:
        while True:
            m = await ws.receive_text()
            if m == "done":
                done.set()
    except WebSocketDisconnect:
        pass
    finally:
        clients.discard(ws)
