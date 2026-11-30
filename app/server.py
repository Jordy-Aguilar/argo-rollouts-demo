"""Aplicación de demostración para Argo Rollouts (Canary y Blue-Green).

Variables de entorno (se fijan al construir la imagen con --build-arg):
  APP_VERSION       versión mostrada en la web (v1, v2, ...)
  APP_COLOR         color de fondo de la página
  SIMULATE_FAILURE  'true' -> simula una versión defectuosa:
                    HTTP 500 en / y /version, y readiness probe fallida.
"""
import json
import os
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = os.environ.get("APP_VERSION", "v1")
COLOR = os.environ.get("APP_COLOR", "blue")
BROKEN = os.environ.get("SIMULATE_FAILURE", "false").lower() == "true"
PORT = int(os.environ.get("PORT", "8080"))
HOSTNAME = socket.gethostname()

PAGE = """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Demo Argo Rollouts - __VERSION__</title>
  <style>
    body { font-family: Arial, sans-serif; background: __COLOR__; color: #fff;
           text-align: center; padding-top: 80px; margin: 0; }
    h1 { font-size: 4em; margin-bottom: 0.2em; }
    p { font-size: 1.3em; }
  </style>
</head>
<body>
  <h1>__VERSION__</h1>
  <p>Versión desplegada: <b>__VERSION__</b></p>
  <p>Pod: __HOST__</p>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            if BROKEN:
                self._send(500, "text/plain; charset=utf-8", "fallo simulado\n")
            else:
                self._send(200, "text/plain; charset=utf-8", "ok\n")

        elif self.path == "/version":
            body = json.dumps({"version": VERSION, "pod": HOSTNAME, "broken": BROKEN})
            self._send(500 if BROKEN else 200, "application/json", body + "\n")

        elif self.path == "/":
            if BROKEN:
                self._send(500, "text/html; charset=utf-8",
                           "<h1>Error 500</h1><p>Versión defectuosa (simulada)</p>")
            else:
                page = (PAGE.replace("__COLOR__", COLOR)
                            .replace("__VERSION__", VERSION)
                            .replace("__HOST__", HOSTNAME))
                self._send(200, "text/html; charset=utf-8", page)

        else:
            self._send(404, "text/plain; charset=utf-8", "not found\n")

    def _send(self, status, content_type, body):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        sys.stdout.write("%s - %s\n" % (self.address_string(), fmt % args))
        sys.stdout.flush()


def main():
    print(f"Iniciando {VERSION} (color={COLOR}, fallo_simulado={BROKEN}) en puerto {PORT}",
          flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
