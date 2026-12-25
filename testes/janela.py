"""Testa a ponte com a janela de Windows, sem login: abre o painel, lê e fotografa a página pública do Instagram. Uso: janela.py PASTA PROGRAMA.exe"""
import base64, os, subprocess, sys, threading, time
from pathlib import Path
raiz = Path(sys.argv[1]); raiz.mkdir(parents=True, exist_ok=True)
os.environ.update(VULTO_ED_DADOS=str(raiz), VULTO_ED_PORTA="8796", VULTO_ED_CLAUDE=str(Path(__file__).with_name("claude_falso.py")))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); sys.argv = sys.argv[:1] + ["--sem-navegador"] + sys.argv[1:]
import prospeccao as P, servidor as s
threading.Thread(target=s.main, daemon=True).start()
time.sleep(1)
exe = subprocess.Popen([sys.argv[3]])
while not s.nav.vivo(): time.sleep(.3)
n = s.nav
MED = "({w:innerWidth,h:innerHeight,ua:navigator.userAgent,toque:navigator.maxTouchPoints,senha:document.querySelectorAll('input[name=password],input[type=password]').length,url:location.pathname})"
try:
    for modo in ("login", "robo"):
        t = time.time(); n.fazer("painel", aberto=True, modo=modo); n.ir("https://www.instagram.com/", 4)
        print(modo, n.js(MED), n.js(P.JS_ONDE) | {"texto": ""}, round(time.time() - t, 1), "s")
        f = base64.b64decode(n.fazer("foto")); (raiz / f"foto-{modo}.jpg").write_bytes(f); print("  foto", len(f) // 1024, "KB")
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(Path(__file__).with_name("foto.ps1")), str(raiz / f"janela-{modo}.png"), str(exe.pid)])
    for u in ("https://exemplo.com/", "file:///C:/Windows/win.ini"):
        try: n.ir(u, 0); print("ABRIU", u)
        except P.Erro as e: print("recusou", u, "->", e)
    print("js com acento", n.js("({a:'ação “ok”'})"))
    n.fazer("painel", aberto=False)
finally:
    sys.stdout.flush(); time.sleep(.3)
    subprocess.run([sys.argv[3], "--sair"], timeout=40); print("fechou", exe.wait(20))
