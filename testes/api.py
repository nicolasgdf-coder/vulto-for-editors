import json, sys, urllib.request, urllib.error
from pathlib import Path
class Api:
    def __init__(s, porta, dados): s.u, s.k = f"http://127.0.0.1:{porta}/api/", Path(dados, "painel.key").read_text().strip()
    def __call__(s, rota, corpo=None):
        r = urllib.request.Request(s.u + rota, None if corpo is None else json.dumps(corpo).encode(), {"X-Vulto": s.k, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=40) as x: return json.load(x)
        except urllib.error.HTTPError as e: return {"cod": e.code, **json.load(e)}
