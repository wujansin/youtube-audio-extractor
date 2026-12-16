"""YouTube 音訊取出後端 API。

POST /api/extract  {"url": "https://www.youtube.com/watch?v=..."}
  -> 用 yt-dlp 下載最佳音訊，ffmpeg 轉成 MP3 (192k) 後回傳檔案下載。
GET /              健康檢查。
"""
import os
import re
import shutil
import tempfile
from urllib.parse import quote, urlparse

import yt_dlp
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from starlette.background import BackgroundTask

app = FastAPI(title="YouTube Audio Extractor API")

# 前端是靜態網站（GitHub Pages），允許任何來源呼叫
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


class ExtractRequest(BaseModel):
    url: str


def is_youtube_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    host = re.sub(r"^(www\.|m\.|music\.)", "", host)
    return host in ("youtube.com", "youtu.be")


def safe_filename(title: str) -> str:
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "_", title).strip(" .")
    return (name[:120] or "youtube-audio") + ".mp3"


@app.get("/")
def health():
    return {"status": "ok", "service": "youtube-audio-extractor", "version": 3}


@app.post("/api/extract")
def extract(req: ExtractRequest):
    url = req.url.strip()
    if not is_youtube_url(url):
        raise HTTPException(status_code=400, detail="只接受 youtube.com / youtu.be 的網址")

    tmpdir = tempfile.mkdtemp(prefix="yt-audio-")
    cleanup = BackgroundTask(shutil.rmtree, tmpdir, ignore_errors=True)
    try:
        # 機房 IP 常被 YouTube 擋下預設 client，依序嘗試其他 player client
        client_sets = [
            None,
            ["tv"],
            ["ios"],
            ["android"],
            ["web_safari"],
            ["mweb"],
        ]
        info = None
        last_error = None
        for clients in client_sets:
            ydl_opts = {
                "format": "bestaudio/best",
                "outtmpl": os.path.join(tmpdir, "audio.%(ext)s"),
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
                "retries": 2,
                "postprocessors": [
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": "mp3",
                        "preferredquality": "192",
                    }
                ],
            }
            if clients:
                ydl_opts["extractor_args"] = {"youtube": {"player_client": clients}}
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                if os.path.isfile(os.path.join(tmpdir, "audio.mp3")):
                    break
            except yt_dlp.utils.DownloadError as e:
                last_error = e
                info = None
                continue
        if info is None and last_error is not None:
            raise last_error
        title = (info or {}).get("title") or "youtube-audio"

        mp3_path = os.path.join(tmpdir, "audio.mp3")
        if not os.path.isfile(mp3_path):
            raise HTTPException(status_code=502, detail="轉檔失敗，沒有產生 MP3 檔案")

        filename = safe_filename(title)
        return FileResponse(
            mp3_path,
            media_type="audio/mpeg",
            background=cleanup,
            headers={
                "Content-Disposition": (
                    f'attachment; filename="audio.mp3"; '
                    f"filename*=UTF-8''{quote(filename)}"
                )
            },
        )
    except HTTPException:
        shutil.rmtree(tmpdir, ignore_errors=True)
        raise
    except yt_dlp.utils.DownloadError as e:
        shutil.rmtree(tmpdir, ignore_errors=True)
        msg = str(e).strip().splitlines()[-1] if str(e).strip() else "下載失敗"
        return JSONResponse(status_code=502, content={"detail": f"yt-dlp 下載失敗：{msg}"})
    except Exception as e:  # noqa: BLE001
        shutil.rmtree(tmpdir, ignore_errors=True)
        return JSONResponse(status_code=500, content={"detail": f"伺服器錯誤：{e}"})
