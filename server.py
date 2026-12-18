import asyncio
import base64
import json
import os
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import edge_tts

PORT = 8095
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


async def synthesize_with_retry(text: str, voice: str, rate: str, pitch: str, max_attempts: int = 3):
    last_err = None
    for attempt in range(max_attempts):
        try:
            communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
            chunks = []
            boundaries = []
            async for chunk in communicate.stream():
                ctype = chunk.get("type")
                if ctype == "audio":
                    chunks.append(chunk["data"])
                elif ctype in ("SentenceBoundary", "WordBoundary"):
                    if ctype == "SentenceBoundary":
                        start_s = chunk.get("offset", 0) / 10_000_000.0
                        dur_s = chunk.get("duration", 0) / 10_000_000.0
                        boundaries.append({
                            "start": round(start_s, 3),
                            "end": round(start_s + dur_s, 3),
                            "text": chunk.get("text", "")
                        })
            audio_bytes = b"".join(chunks)
            if not audio_bytes:
                raise RuntimeError("Audio MP3 kosong dari Edge TTS.")
            return audio_bytes, boundaries
        except Exception as exc:
            last_err = exc
            if attempt < max_attempts - 1:
                await asyncio.sleep(0.6 * (attempt + 1))
    raise last_err


def normalize_scene_sentence(text: str) -> str:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        return "Lanjut."
    # Keep internal pauses as commas so Edge TTS emits one SentenceBoundary per scene
    body = re.sub(r"[.!?]+(?=\s+\S)", ",", clean)
    body = re.sub(r"[.!?]+$", "", body).strip()
    return f"{body}."


class StudioHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def do_GET(self):
        if self.path == "/api/health":
            payload = json.dumps({"ok": True, "edge_tts": True}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        super().do_GET()

    def do_POST(self):
        if self.path not in ("/api/tts", "/api/tts-batch"):
            self.send_error(404, "Endpoint not found")
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            body = json.loads(raw.decode("utf-8"))

            voice = str(body.get("voice", "id-ID-ArdiNeural")).strip() or "id-ID-ArdiNeural"
            rate = str(body.get("rate", "+0%")).strip() or "+0%"
            pitch = str(body.get("pitch", "+0Hz")).strip() or "+0Hz"

            if self.path == "/api/tts-batch":
                texts = body.get("texts") or []
                if not isinstance(texts, list) or len(texts) == 0:
                    raise ValueError("Daftar teks adegan kosong.")
                sentences = [normalize_scene_sentence(t) for t in texts]
                joined = " ".join(sentences)
                mp3_bytes, boundaries = asyncio.run(
                    synthesize_with_retry(joined, voice, rate, pitch)
                )
                payload = json.dumps({
                    "audio_base64": base64.b64encode(mp3_bytes).decode("ascii"),
                    "boundaries": boundaries,
                    "sentence_count": len(sentences)
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return

            text = str(body.get("text", "")).strip()
            if not text:
                raise ValueError("Teks narasi kosong.")

            mp3_bytes, _ = asyncio.run(synthesize_with_retry(text, voice, rate, pitch))
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(len(mp3_bytes)))
            self.end_headers()
            self.wfile.write(mp3_bytes)
        except Exception as exc:
            err_payload = json.dumps({"error": str(exc)}).encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(err_payload)))
            self.end_headers()
            self.wfile.write(err_payload)

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), StudioHandler)
    print(f"Lentera Motion Studio running at http://localhost:{PORT}/ (Edge TTS batch enabled)")
    server.serve_forever()
