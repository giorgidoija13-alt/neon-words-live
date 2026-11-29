
import os
import asyncio
from fastapi import FastAPI
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent

app = FastAPI()

username = os.getenv("TIKTOK_USERNAME", "").strip()
client = TikTokLiveClient(unique_id=username) if username else None

comments = []
next_id = 1

@app.get("/")
async def home():
    return {"status": "NEON WORDS bridge is running"}

@app.get("/comments")
async def get_comments(after: int = 0):
    return {
        "comments": [
            c for c in comments if c["id"] > after
        ]
    }

if client:
    @client.on(CommentEvent)
    async def on_comment(event: CommentEvent):
        global next_id

        comments.append({
            "id": next_id,
            "user": getattr(event.user, "nickname", "viewer"),
            "text": event.comment
        })

        next_id += 1

        if len(comments) > 200:
            del comments[:-200]

    @app.on_event("startup")
    async def start_tiktok():
        asyncio.create_task(client.start())
      
