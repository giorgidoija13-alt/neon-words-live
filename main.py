import os
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("neon-words")

username = os.getenv("TIKTOK_USERNAME", "").strip()
comments = []
next_id = 1


async def run_tiktok_bridge():
    global next_id

    if not username:
        logger.error("TIKTOK_USERNAME is not set")
        return

    while True:
        client = TikTokLiveClient(unique_id=username)

        @client.on(CommentEvent)
        async def on_comment(event: CommentEvent):
            global next_id
            comments.append({
                "id": next_id,
                "user": getattr(event.user, "nickname", "viewer"),
                "text": event.comment,
            })
            next_id += 1
            if len(comments) > 200:
                del comments[:-200]

        try:
            logger.info("Connecting to TikTok LIVE for @%s", username)
            await client.start()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("TikTok connection failed; retrying in 15 seconds")

        await asyncio.sleep(15)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(run_tiktok_bridge())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def home():
    return {"status": "NEON WORDS bridge is running"}


@app.get("/comments")
async def get_comments(after: int = 0):
    return {
        "comments": [c for c in comments if c["id"] > after]
    }
