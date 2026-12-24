import html
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VIDEO = "bv*[format_note!*=?watermark]+ba/b[format_note!*=?watermark]/bv*[format_note!*=?watermark]"
TESTES = [
    ("TikTok", "https://www.tiktok.com/@patroxofficial/video/6742501081818877190"),
    ("Instagram", "https://www.instagram.com/reel/CDUMkliABpa/"),
    ("YouTube", "https://www.youtube.com/watch?v=jNQXAC9IVRw"),
]

resultados = {}
rodando = threading.Lock()


def baixar(link):
    pasta = tempfile.mkdtemp()
    inicio = time.time()
    try:
        p = subprocess.run(
            [sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-playlist", "--no-progress",
             "-f", VIDEO, "-S", "res:1080,vcodec:h264,acodec:aac", "--merge-output-format", "mp4",
             "-o", os.path.join(pasta, "%(id)s.%(ext)s"), link],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        arquivos = [(a, os.path.getsize(os.path.join(pasta, a))) for a in os.listdir(pasta)]
        ok = p.returncode == 0 and bool(arquivos)
        erros = [l for l in p.stderr.splitlines() if l.startswith("ERROR")]
        detalhe = ", ".join(f"{a} ({t / 1e6:.1f} MB)" for a, t in arquivos) if ok else "\n".join(erros or [p.stderr[-800:]])
    except subprocess.TimeoutExpired:
        ok, detalhe = False, "passou de 180 segundos"
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
    return ok, f"{time.time() - inicio:.0f}s", detalhe


def testar():
    with rodando:
        for nome, link in TESTES:
            resultados[nome] = (None, "", "testando")
            resultados[nome] = baixar(link)


class Pagina(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/saude":
            return self.responder("ok")
        if self.path != "/":
            return self.send_error(404)
        linhas = "".join(
            f"<tr><td>{n}<td>{'...' if ok is None else 'PASSOU' if ok else 'FALHOU'}<td>{t}<td><pre>{html.escape(d)}</pre>"
            for n, (ok, t, d) in list(resultados.items()))
        fim = len(resultados) == len(TESTES) and not rodando.locked()
        self.responder(
            "<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            + ("" if fim else "<meta http-equiv=refresh content=4>")
            + "<style>body{font:16px system-ui;margin:24px}td{padding:8px;vertical-align:top}pre{white-space:pre-wrap;margin:0}</style>"
            + f"<h1>{'Teste terminado' if fim else 'Testando'}</h1><table>{linhas}</table>")

    def responder(self, corpo):
        dados = corpo.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)


if __name__ == "__main__":
    # Roda uma vez ao subir: visitar a página não dispara download.
    threading.Thread(target=testar, daemon=True).start()
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8000))), Pagina).serve_forever()
