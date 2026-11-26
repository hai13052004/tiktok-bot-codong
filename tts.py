import asyncio
import hashlib
import os
import time

import edge_tts
from gtts import gTTS

AUDIO_DIR = "audio"
VOICE = "vi-VN-HoaiMyNeural"
EDGE_TIMEOUT = 10
EDGE_PAUSE = 300
edge_down_until = 0


def path_for(text):
    h = hashlib.md5((VOICE + text).encode()).hexdigest()
    return os.path.join(AUDIO_DIR, h + ".mp3")


async def edge(text, out):
    comm = edge_tts.Communicate(text, VOICE)
    await asyncio.wait_for(comm.save(out), EDGE_TIMEOUT)


def gtts_sync(text, out):
    gTTS(text, lang="vi").save(out)


def ok(p):
    return os.path.exists(p) and os.path.getsize(p) > 1000


async def synth(text):
    global edge_down_until
    os.makedirs(AUDIO_DIR, exist_ok=True)
    out = path_for(text)
    if ok(out):
        print("TTS cache", flush=True)
        return out
    tmp = out + ".tmp"
    if time.time() >= edge_down_until:
        for _ in range(2):
            try:
                await edge(text, tmp)
                if ok(tmp):
                    os.replace(tmp, out)
                    print("TTS edge ok", flush=True)
                    return out
            except Exception as e:
                print("edge loi:", type(e).__name__, e, flush=True)
        edge_down_until = time.time() + EDGE_PAUSE
        print("Tam bo edge", EDGE_PAUSE, "giay", flush=True)
    try:
        await asyncio.to_thread(gtts_sync, text, tmp)
        if ok(tmp):
            os.replace(tmp, out)
            print("TTS gtts ok", flush=True)
            return out
    except Exception as e:
        print("gtts loi:", type(e).__name__, e, flush=True)
    if os.path.exists(tmp):
        os.remove(tmp)
    return None


def cleanup(max_age=3600):
    if not os.path.isdir(AUDIO_DIR):
        return
    now = time.time()
    for f in os.listdir(AUDIO_DIR):
        p = os.path.join(AUDIO_DIR, f)
        if now - os.path.getmtime(p) > max_age:
            os.remove(p)
