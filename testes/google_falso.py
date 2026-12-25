"""Finge ser o Google Drive nos testes. Guarda tudo na memória."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ARQ, ENVIOS, PERMISSOES, FALHAS = {}, {}, [], {"put": 0}
PEDACO = 8 * 1024 * 1024


class G(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def r(self, cod, d=None, **cab):
        b = json.dumps(d or {}).encode()
        self.send_response(cod)
        for k, v in cab.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def tudo(self):
        return self.rfile.read(int(self.headers.get("Content-Length") or 0))

    def novo(self, meta):
        i = f"arq{len(ARQ) + 1}"
        ARQ[i] = {**meta, "id": i, "trashed": False, "webViewLink": f"https://drive.google.com/file/d/{i}/view", "bytes": b"", "trocas": 0}
        return i

    def do_POST(self):
        u, b = urlparse(self.path), self.tudo()
        if u.path == "/token":
            q = parse_qs(b.decode())
            assert q["grant_type"][0] == "refresh_token" or q.get("code_verifier")
            return self.r(200, {"access_token": "curto", "refresh_token": "longo", "expires_in": 3600, "scope": "https://www.googleapis.com/auth/drive.file"})
        if u.path == "/revoke":
            return self.r(200)
        assert self.headers["Authorization"] == "Bearer curto"
        if m := re.fullmatch(r"/drive/v3/files/(\w+)/permissions", u.path):
            PERMISSOES.append((m[1], json.loads(b)))
            return self.r(200, {"id": "p"})
        if u.path == "/drive/v3/files":
            return self.r(200, {"id": self.novo(json.loads(b))})
        if "multipart" in u.query:
            i = self.novo(json.loads(b.split(b"\r\n\r\n")[1].split(b"\r\n--")[0]))
            ARQ[i]["bytes"] = b
            return self.r(200, {"id": i, "webViewLink": f"https://docs.google.com/spreadsheets/d/{i}/edit"})
        self.comecar(self.novo(json.loads(b)))

    def comecar(self, i):
        e = f"e{len(ENVIOS) + 1}"
        ENVIOS[e] = {"id": i, "b": b""}
        self.r(200, Location=f"http://127.0.0.1:{self.server.server_address[1]}/envio/{e}")

    def do_PATCH(self):
        i = urlparse(self.path).path.rsplit("/", 1)[1]
        ARQ[i].update(json.loads(self.tudo()), trocas=ARQ[i]["trocas"] + 1)
        self.comecar(i)

    def do_PUT(self):
        e, b = ENVIOS[self.path.rsplit("/", 1)[1]], self.tudo()
        faixa = self.headers["Content-Range"]
        total = int(faixa.rsplit("/", 1)[1])
        if FALHAS["put"] and b:  # internet instável
            FALHAS["put"] -= 1
            return self.r(503)
        if b:
            assert int(re.match(r"bytes (\d+)-", faixa)[1]) == len(e["b"])
            e["b"] += b
        if len(e["b"]) == total:
            ARQ[e["id"]]["bytes"] = e["b"]
            return self.r(200, {"id": e["id"], "webViewLink": ARQ[e["id"]]["webViewLink"]})
        self.r(308, **({"Range": f"bytes=0-{len(e['b']) - 1}"} if e["b"] else {}))

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/drive/v3/about":
            return self.r(200, {"user": {"emailAddress": "editor@exemplo.com"}})
        a = ARQ.get(u.path.rsplit("/", 1)[1])
        self.r(200, {k: v for k, v in a.items() if k != "bytes"}) if a else self.r(404, {"error": {"status": "NOT_FOUND"}})


def ligar(porta=0):
    s = ThreadingHTTPServer(("127.0.0.1", porta), G)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{s.server_address[1]}"
