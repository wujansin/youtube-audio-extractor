FROM python:3.12-slim

# ffmpeg 轉檔；deno 是 yt-dlp 解 YouTube JS 挑戰需要的 runtime；
# nodejs + git 用來建置 bgutil PO token provider（機房 IP 需要 PO token）
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg curl unzip git nodejs npm ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh

# bgutil PO token provider HTTP server（port 4416，只在本機內部使用）
RUN git clone --single-branch --branch 2.0.2 https://github.com/Brainicism/bgutil-ytdlp-pot-provider.git /opt/bgutil \
    && cd /opt/bgutil/server \
    && npm ci \
    && npx tsc

WORKDIR /app
COPY server/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY server/app.py ./app.py
COPY server/start.sh ./start.sh
RUN chmod +x ./start.sh

ENV PORT=8000
EXPOSE 8000
CMD ["./start.sh"]
