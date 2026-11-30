"""Servidor HTTP para a aplicação web de conversão AFN -> AFD."""

from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from afn_afd import convert_afn_to_afd, simulate_word

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}


class AFNHandler(BaseHTTPRequestHandler):
    """Handler HTTP para servir arquivos estáticos e API REST."""

    server_version = "AFN-AFD-Server/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Log limpo no stdout
        print(f"[{self.log_date_time_string()}] {self.address_string()} - {format % args}")

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 1_000_000:
            raise ValueError("Corpo da requisição inválido ou muito grande.")
        raw = self.rfile.read(length).decode("utf-8")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("JSON inválido.")
        return data

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return

        if path == "/":
            path = "/index.html"

        rel_path = path.lstrip("/")
        target = (STATIC_DIR / rel_path).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Arquivo não encontrado")
            return

        content = target.read_bytes()
        mime = MIME_TYPES.get(target.suffix.lower(), "application/octet-stream")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        try:
            body = self._read_json_body()
            if path == "/api/convert":
                result = convert_afn_to_afd(
                    states_raw=str(body.get("states", "")),
                    initial_raw=str(body.get("initial", "")),
                    transitions_raw=str(body.get("transitions", "")),
                    finals_raw=str(body.get("finals", "")),
                    enforce_limits=bool(body.get("enforce_limits", True)),
                    include_dead_state=bool(body.get("include_dead_state", False)),
                    ampersand_as_epsilon=bool(body.get("ampersand_as_epsilon", False)),
                )
                self._send_json(HTTPStatus.OK, {"ok": True, "result": result})
                return

            if path == "/api/simulate":
                conversion = convert_afn_to_afd(
                    states_raw=str(body.get("states", "")),
                    initial_raw=str(body.get("initial", "")),
                    transitions_raw=str(body.get("transitions", "")),
                    finals_raw=str(body.get("finals", "")),
                    enforce_limits=bool(body.get("enforce_limits", True)),
                    include_dead_state=bool(body.get("include_dead_state", False)),
                    ampersand_as_epsilon=bool(body.get("ampersand_as_epsilon", False)),
                )
                sim = simulate_word(
                    conversion,
                    word=str(body.get("word", "")),
                    ampersand_as_epsilon=bool(body.get("ampersand_as_epsilon", False)),
                )
                self._send_json(HTTPStatus.OK, {"ok": True, "simulation": sim})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "Rota não encontrada."})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc)})
        except Exception as exc:
            self._send_json(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                {"ok": False, "error": f"Erro interno: {exc}"},
            )


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer((host, port), AFNHandler)
    print(f"Servidor AFN -> AFD rodando em http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando servidor...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
