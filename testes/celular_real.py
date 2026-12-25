"""O programa de Windows já montado recebe o celular e repassa ao servidor, sem estragar nada. Uso: celular_real.py PASTA PROGRAMA.exe
Nada sai do PC: com VULTO_ED_SEM_FIREWALL a porta só existe dentro dele."""
import hashlib, http.client, json, os, socket, ssl, subprocess, sys, threading, time, urllib.request
from pathlib import Path
sys.argv[2] = str(Path(sys.argv[2]).resolve()); raiz = Path(sys.argv[1]).resolve(); raiz.mkdir(parents=True, exist_ok=True)
os.environ.update(VULTO_ED_DADOS=str(raiz), VULTO_ED_PORTA="8797", VULTO_ED_PORTA_CEL="8777", VULTO_ED_SEM_FIREWALL="1", VULTO_ED_CLAUDE=str(Path(__file__).with_name("claude_falso.py")))
exe = subprocess.Popen([sys.argv[2], "--escondido"])
sha = lambda t: hashlib.sha256(t.encode()).hexdigest()
fora = ssl.create_default_context(); fora.check_hostname, fora.verify_mode = False, ssl.CERT_NONE


def pc(rota, corpo=None):
    r = urllib.request.Request("http://127.0.0.1:8797/api/" + rota, None if corpo is None else json.dumps(corpo).encode(), {"X-Vulto": (raiz / "painel.key").read_text().strip(), "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=20))


def cel(rota, corpo=None, chave="", bruto=None):
    x = http.client.HTTPSConnection("127.0.0.1", 8777, context=fora, timeout=30); x.connect()
    d = hashlib.sha256(x.sock.getpeercert(True)).hexdigest()
    x.request("POST" if corpo is not None or bruto is not None else "GET", rota, bruto if bruto is not None else None if corpo is None else json.dumps(corpo), {"X-Vulto-Aparelho": chave})
    y = x.getresponse(); b = y.read(); x.close()
    return y.status, json.loads(b) if "json" in y.getheader("Content-Type", "") else b, d


def aberta():
    with socket.socket() as s: s.settimeout(1); return s.connect_ex(("127.0.0.1", 8777)) == 0


def espera(f, s=20):
    for _ in range(s * 5):
        try:
            if f(): return True
        except OSError: pass
        time.sleep(.2)
    return False


def ok(nome, v): print("  ok    " if v else "  FALHOU", nome); global ruim; ruim += not v


ruim = 0
try:
    ok("o app ligou escondido", espera(lambda: "itens" in pc("fila")))
    time.sleep(5); ok("sem celular, a porta nem existe", not aberta())
    pc("dispositivo-novo", {}); t = time.time(); ok(f"porta aberta ao conectar um novo ({time.time() - t:.0f} s)", espera(aberta))
    s = "q" * 40; _, r, d = cel("/parear/pedir", {"nome": "Teste", "compromisso": sha(s)}); eu = {"id": r["id"], "segredo": s}; cel("/parear/mostrar", eu)
    n = pc("dispositivos")["pedido"]["numero"]; ok("mesmo número passando pelo programa", n == f"{int(sha(d + s + r['sorteio'])[:12], 16) % 1_000_000:06d}")
    pc("dispositivo-responder", {"aceitar": True, "numero": n}); k = cel("/parear/espera", eu)[1]["chave"]
    c = pc("salvar-cliente", {"nome": "Teste"})["id"]; (raiz / "crus").mkdir(exist_ok=True); pc("pasta", {"id": c, "pasta": str(raiz / "crus")})
    grande = os.urandom(1 << 20) * 200; t = time.time(); e, v, _ = cel(f"/enviar?cliente={c}&nome=grande.mp4", None, k, grande)
    ok(f"200 MB chegam iguais ({200 / (time.time() - t):.0f} MB/s)", e == 200 and (raiz / "crus/grande.mp4").read_bytes() == grande); (raiz / "crus/grande.mp4").unlink()
    ok("recusa chega legível", cel(f"/enviar?cliente={c}&nome=a.exe", None, k, b"x" * 90000)[0] == 400)
    certos = []; ls = [threading.Thread(target=lambda: certos.append(cel("/api/resumo", {}, k)[0] == 200)) for _ in range(40)]
    [x.start() for x in ls]; [x.join() for x in ls]; ok("40 pedidos juntos", len(certos) == 40 and all(certos))
    pc("dispositivo-tirar", {"id": pc("dispositivos")["aparelhos"][0]["id"]}); ok("desconectado fica sabendo", cel("/api/resumo", {}, k)[0] == 401)
    ok("e a porta fecha", espera(lambda: not aberta(), 12))
finally:
    subprocess.run([sys.argv[2], "--sair"], timeout=40); print("fechou", exe.wait(20), "falhas:", ruim)
