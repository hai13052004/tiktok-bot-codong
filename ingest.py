import asyncio
import random
import sys
import time

import httpx
from TikTokLive import TikTokLiveClient
from TikTokLive.events import (
    CommentEvent,
    ConnectEvent,
    DisconnectEvent,
    GiftEvent,
    LikeEvent,
    RoomUserSeqEvent,
)

from state import StateManager, gift_points, is_rose

SERVER = "http://localhost:8000"
LIKE_STEP = 500
THANKS_MIN = 180
THANKS_MAX = 300

sm = StateManager()
AV = {}
sender = None


def get_avatar(user):
    for attr in ("avatar_thumb", "avatar_medium", "avatar_large"):
        img = getattr(user, attr, None)
        if not img:
            continue
        for key in ("url_list", "urls", "m_urls"):
            urls = getattr(img, key, None)
            if urls:
                return str(urls[0])
    return ""


def who(user):
    if not user:
        return "", "bạn"
    uid = str(getattr(user, "id", "") or getattr(user, "unique_id", "") or "")
    nick = getattr(user, "nickname", "") or getattr(user, "unique_id", "") or "bạn"
    if uid:
        AV[uid] = get_avatar(user)
    return uid, nick


def show(job):
    if job:
        job["avatar"] = AV.get(job["user_id"], "")
        has = "co" if job["avatar"] else "khong"
        print(">>> JOB:", job["kind"], job["nick"], job["birth"], "avatar:", has, flush=True)
        if sender:
            sender(job)
    return job


async def post_job(job):
    body = {
        "nick": job["nick"],
        "birth": job["birth"],
        "kind": job["kind"],
        "avatar": job.get("avatar", ""),
        "uid": job["user_id"],
    }
    for _ in range(6):
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                r = await c.post(SERVER + "/api/enqueue", json=body)
            res = r.json()
        except Exception as e:
            print("Loi gui server:", type(e).__name__, e, flush=True)
            return
        print("Gui server:", res, flush=True)
        if res.get("ok") or res.get("reason") != "hang doi day":
            return
        await asyncio.sleep(10)


def process_gift(event):
    if getattr(event.gift, "streakable", False) and event.streaking:
        return None
    name = event.gift.name
    diamonds = getattr(event.gift, "diamond_count", 0) or 0
    count = max(1, getattr(event, "repeat_count", 1) or 1)
    uid, nick = who(event.user)
    pts = gift_points(name, diamonds, count)
    print("GIFT", nick, name, "x%d" % count, "xu:", diamonds, "diem:", pts, flush=True)
    if pts == 0:
        return None
    return show(sm.on_gift(uid, nick, pts, time.time()))


def process_rose_shoutout(event):
    if getattr(event.gift, "streakable", False) and event.streaking:
        return 0
    name = getattr(event.gift, "name", "")
    if not is_rose(name):
        return 0
    count = max(1, getattr(event, "repeat_count", 1) or 1)
    uid, nick = who(event.user)
    return sm.add_roses(uid, nick, count, time.time())


def process_comment(event):
    uid, nick = who(event.user)
    print("CMT", nick, event.comment, flush=True)
    return show(sm.on_comment(uid, nick, event.comment, time.time()))


class LiveRunner:
    """Quan ly ket noi TikTokLive chay nen ben trong server."""

    def __init__(self, on_job, on_shoutout, on_like_milestone, on_viewer_thanks):
        self.on_job = on_job
        self.on_shoutout = on_shoutout
        self.on_like_milestone = on_like_milestone
        self.on_viewer_thanks = on_viewer_thanks

        self.username = ""
        self.status = "idle"
        self.last_error = ""
        self.viewers = 0
        self.likes = 0
        self.room_id = None

        self._next_like_milestone = None
        self._task = None
        self._thanks_task = None
        self._client = None
        self._stopping = False

    def snapshot(self):
        return {
            "username": self.username,
            "status": self.status,
            "last_error": self.last_error,
            "viewers": self.viewers,
            "likes": self.likes,
            "room_id": self.room_id,
        }

    async def start(self, username):
        clean = (username or "").strip().lstrip("@")
        if not clean:
            raise ValueError("Username khong duoc de trong")
        await self.stop()
        self._stopping = False
        self.username = clean
        self.status = "connecting"
        self.last_error = ""
        self.viewers = 0
        self.likes = 0
        self.room_id = None
        self._next_like_milestone = None
        self._task = asyncio.create_task(self._connect_loop(clean))
        self._thanks_task = asyncio.create_task(self._periodic_thanks_loop())

    async def stop(self):
        self._stopping = True
        if self._client:
            try:
                await asyncio.wait_for(self._client.disconnect(), timeout=2.5)
            except Exception:
                pass
        for t in (self._thanks_task, self._task):
            if t and not t.done():
                t.cancel()
                try:
                    await asyncio.wait_for(t, timeout=2.5)
                except (asyncio.CancelledError, asyncio.TimeoutError, Exception):
                    pass
        self._thanks_task = None
        self._task = None
        self._client = None
        self.status = "stopped"

    def _build_client(self, username):
        client = TikTokLiveClient(unique_id=username)

        @client.on(ConnectEvent)
        async def on_connect(event):
            self.status = "connected"
            self.last_error = ""
            self.room_id = getattr(client, "room_id", None)
            print("Da ket noi:", username, "room_id:", self.room_id, flush=True)

        @client.on(DisconnectEvent)
        async def on_disconnect(event):
            if not self._stopping and self.status == "connected":
                self.status = "retrying"
            print("Mat ket noi:", username, flush=True)

        @client.on(GiftEvent)
        async def on_gift(event):
            job = process_gift(event)
            if job:
                await self.on_job(job)
            n = process_rose_shoutout(event)
            if n > 0:
                uid, nick = who(event.user)
                av = AV.get(uid, "")
                for _ in range(n):
                    await self.on_shoutout(nick, av, 10)

        @client.on(CommentEvent)
        async def on_comment(event):
            job = process_comment(event)
            if job:
                await self.on_job(job)

        @client.on(RoomUserSeqEvent)
        async def on_users(event):
            v = int(getattr(event, "total", 0) or getattr(event, "total_user", 0) or 0)
            if v > 0:
                self.viewers = v

        @client.on(LikeEvent)
        async def on_like(event):
            total = int(getattr(event, "total", 0) or 0)
            cnt = int(getattr(event, "count", 0) or 0)
            if total > 0:
                self.likes = max(self.likes, total)
            elif cnt > 0:
                self.likes += cnt
            if self.likes <= 0:
                return
            if self._next_like_milestone is None:
                self._next_like_milestone = ((self.likes // LIKE_STEP) + 1) * LIKE_STEP
                return
            if self.likes >= self._next_like_milestone:
                self._next_like_milestone = ((self.likes // LIKE_STEP) + 1) * LIKE_STEP
                await self.on_like_milestone(self.likes, self.viewers)

        return client

    async def _connect_loop(self, username):
        delay = 5
        while not self._stopping:
            wait = delay
            try:
                self.status = "connecting"
                self._client = self._build_client(username)
                await self._client.connect()
                if self._stopping:
                    break
                delay = 5
                wait = delay
            except asyncio.CancelledError:
                break
            except Exception as e:
                if self._stopping:
                    break
                self.status = "retrying"
                err = f"{type(e).__name__}: {e}"
                if "DEVICE_BLOCKED" in err or "WebcastBlockedError" in err:
                    self.last_error = "TikTok tạm chặn (DEVICE_BLOCKED) — nghỉ 120s trước khi thử lại. " + err
                    wait = 120
                else:
                    self.last_error = err
                    wait = delay
                    delay = min(delay * 2, 60)
                print("Loi live:", self.last_error, flush=True)
            self._client = None
            if self._stopping:
                break
            print("Thu lai sau", wait, "giay", flush=True)
            try:
                await asyncio.sleep(wait)
            except asyncio.CancelledError:
                break

    async def _periodic_thanks_loop(self):
        while not self._stopping:
            await asyncio.sleep(random.uniform(THANKS_MIN, THANKS_MAX))
            if not self._stopping and self.status == "connected":
                await self.on_viewer_thanks(self.viewers, self.likes)


async def main(username):
    global sender
    loop = asyncio.get_running_loop()
    sender = lambda job: loop.create_task(post_job(job))
    delay = 5
    while True:
        try:
            client = TikTokLiveClient(unique_id=username)

            @client.on(ConnectEvent)
            async def on_connect(event):
                print("Da ket noi:", username, flush=True)

            @client.on(DisconnectEvent)
            async def on_disconnect(event):
                print("Mat ket noi", flush=True)

            @client.on(GiftEvent)
            async def on_gift(event):
                process_gift(event)

            @client.on(CommentEvent)
            async def on_comment(event):
                process_comment(event)

            await client.connect()
            delay = 5
        except Exception as e:
            print("Loi:", type(e).__name__, e, flush=True)
        print("Thu lai sau", delay, "giay", flush=True)
        await asyncio.sleep(delay)
        delay = min(delay * 2, 60)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
