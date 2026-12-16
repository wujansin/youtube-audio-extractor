# YouTube 音訊取出工具

輸入 YouTube 影片網址，自動取出聲音檔（MP3）並下載到本地裝置。

## 架構：為什麼需要後端？

GitHub Pages 是**純靜態網站**，只能放 HTML/CSS/JS，無法在伺服器端執行 yt-dlp；
瀏覽器也因為 CORS（跨來源限制）無法直接抓取 YouTube 的音訊串流。
所以本專案分成兩部分：

```
瀏覽器（GitHub Pages 靜態前端 index.html）
   │  POST {API}/api/extract  {"url": "..."}
   ▼
後端 API（FastAPI + yt-dlp + ffmpeg，部署在 Render / Railway / 自己主機）
   │  下載最佳音訊 → 轉 MP3 (192k) → 回傳檔案
   ▼
瀏覽器觸發下載，MP3 存到本地裝置
```

- `index.html` — 前端（單檔，含 CSS/JS），放 GitHub Pages
- `server/app.py` — 後端 API（FastAPI）
- `Dockerfile` / `render.yaml` — 後端部署設定

## 前端部署（GitHub Pages）

1. 把本專案推到 GitHub repository。
2. 到 repo 的 **Settings → Pages**，Source 選 **Deploy from a branch**，
   Branch 選 `main`（或 `master`）、資料夾選 `/ (root)`，按 Save。
3. 等一兩分鐘，網站會出現在 `https://<你的帳號>.github.io/<repo 名稱>/`。

## 後端部署

### 方式一：Render（免費方案，有附 render.yaml）

1. 到 [render.com](https://render.com) 註冊並連結 GitHub。
2. **New → Blueprint**，選這個 repo，Render 會讀 `render.yaml` 自動建立
   Docker web service（免費方案）。
3. 部署完成後會拿到一個網址，例如 `https://youtube-audio-extractor-api.onrender.com`，
   這就是要填進前端的「後端 API 網址」。

> 注意：Render 免費方案閒置一段時間會休眠，第一次呼叫要等約 30–60 秒喚醒，屬正常現象。

也可以用 **New → Web Service** 手動建立：Runtime 選 Docker，其餘預設即可
（`Dockerfile` 已處理 ffmpeg 與 PORT 環境變數）。

### 方式二：本機執行（自己電腦當後端）

需要 Python 3.10+ 與 ffmpeg（macOS：`brew install ffmpeg`；
Ubuntu/Debian：`sudo apt install ffmpeg`；Windows 可從 ffmpeg.org 下載）。

```bash
cd server
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

啟動後 API 網址就是 `http://localhost:8000`。
注意：GitHub Pages 是 https，瀏覽器會擋下 https 頁面呼叫 http 的 localhost 以外位址
（混合內容）；本機測試時建議直接用瀏覽器開本機的 `index.html`，
或把後端部署到有 https 的平台（Render 等）再從 GitHub Pages 使用。

### 方式三：Docker（自己的主機 / VPS）

```bash
docker build -t youtube-audio-extractor .
docker run -d -p 8000:8000 youtube-audio-extractor
```

## 使用方式

1. 打開前端網站（GitHub Pages 網址）。
2. 第一次使用先填「後端 API 網址」（會存在瀏覽器 localStorage，之後不用重填）。
3. 貼上 YouTube 影片網址，按「取出 MP3 並下載」。
4. 後端處理完成後，MP3 會自動下載到本地裝置，檔名為影片標題。

## API 說明

| 方法 | 路徑 | 說明 |
|---|---|---|
| GET | `/` | 健康檢查，回 `{"status": "ok"}` |
| POST | `/api/extract` | Body `{"url": "https://www.youtube.com/watch?v=..."}`，成功回 MP3 檔案下載；失敗回 JSON `{"detail": "錯誤訊息"}` |

只接受 `youtube.com` / `youtu.be` 網址，其他一律拒絕。

## 注意事項

- 請僅下載**你自己有權利使用的內容**（例如自己的影片、已取得授權或授權允許下載的內容），
  並遵守 YouTube 服務條款與著作權法規。本工具僅供個人學習與合法用途。
- YouTube 可能對機房 IP 進行 bot 檢查，導致雲端部署的後端偶爾下載失敗；
  這時可改在本機執行後端，或稍後再試。
- 長影片下載與轉檔需要時間，請耐心等候；免費平台的資源有限，不適合大量或長時間影片。
