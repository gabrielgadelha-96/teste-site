FROM denoland/deno:bin AS deno

FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "yt-dlp[default,curl-cffi]"
COPY --from=deno /deno /usr/local/bin/deno
WORKDIR /app
COPY servidor.py .
RUN useradd -m app
USER app
CMD ["python", "-u", "servidor.py"]
