"""Loopback-only bridge from the local BHINAI page to Upscayl's NCNN engine."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import tempfile
import urllib.parse

ROOT = Path(__file__).resolve().parent
UPSCAYL = Path(r"C:\Program Files\Upscayl\resources\bin\upscayl-bin.exe")
MODELS = Path(r"C:\Program Files\Upscayl\resources\models")
ALLOWED_MODELS = {
    "upscayl-standard-4x",
    "high-fidelity-4x",
    "digital-art-4x",
    "remacri-4x",
    "ultramix-balanced-4x",
    "ultrasharp-4x",
}
MAX_BYTES = 20 * 1024 * 1024


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        origin = self.headers.get("Origin", "")
        if origin in ("null", "http://127.0.0.1", "http://localhost"):
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Model, X-Scale")

    def _reply(self, code, body, content_type="text/plain; charset=utf-8"):
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._reply(204, b"")

    def do_GET(self):
        if self.path == "/":
            page = (ROOT / "index.html").read_bytes()
            return self._reply(200, page, "text/html; charset=utf-8")
        if self.path != "/health":
            return self._reply(404, b"Not found")
        if not UPSCAYL.is_file() or not MODELS.is_dir():
            return self._reply(503, b"Upscayl executable or models directory not found")
        return self._reply(200, b"Upscayl ready", "text/plain; charset=utf-8")

    def do_POST(self):
        if urllib.parse.urlparse(self.path).path != "/upscale":
            return self._reply(404, b"Not found")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > MAX_BYTES:
                return self._reply(413, b"Image must be between 1 byte and 20 MB")
            model = self.headers.get("X-Model", "upscayl-standard-4x")
            scale = self.headers.get("X-Scale", "4")
            if model not in ALLOWED_MODELS or scale not in {"2", "4", "8"}:
                return self._reply(400, b"Unsupported model or scale")
            payload = self.rfile.read(length)
            if len(payload) != length:
                return self._reply(400, b"Incomplete upload")
            with tempfile.TemporaryDirectory(prefix="bhinai-") as temp:
                suffix = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}.get(self.headers.get("Content-Type", ""))
                if not suffix:
                    return self._reply(415, b"Only PNG, JPG, and WebP are supported")
                src, dst = Path(temp) / f"source{suffix}", Path(temp) / "upscaled.png"
                src.write_bytes(payload)
                command = [str(UPSCAYL), "-i", str(src), "-o", str(dst), "-s", scale,
                           "-m", str(MODELS), "-n", model, "-f", "png", "-c", "0"]
                result = subprocess.run(command, capture_output=True, text=True, timeout=900)
                if result.returncode or not dst.is_file():
                    detail = (result.stderr or result.stdout or "Upscayl failed")[-1200:]
                    return self._reply(500, detail.encode("utf-8", "replace"))
                return self._reply(200, dst.read_bytes(), "image/png")
        except subprocess.TimeoutExpired:
            return self._reply(504, b"Upscayl timed out")
        except Exception as exc:
            return self._reply(500, str(exc).encode("utf-8", "replace"))

    def log_message(self, *_args):
        pass


if __name__ == "__main__":
    if not UPSCAYL.is_file():
        raise SystemExit(f"Upscayl executable not found: {UPSCAYL}")
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
