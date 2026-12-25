"""Testa o app inteiro com Claude, Google e Instagram de mentira. Não usa internet nem o plano. Uso: python testes/teste.py fila | resto"""
import base64
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent)]
import google_falso as G  # noqa: E402
from api import Api  # noqa: E402

PARTE = sys.argv[1] if len(sys.argv) > 1 else "fila"  # "fila" ou "resto": rodam ao mesmo tempo
PORTA = 8793 if PARTE == "fila" else 8794
raiz = Path(tempfile.mkdtemp(prefix="editors-teste-"))
dados, crus, saida = raiz / "dados", raiz / "crus", raiz / "entregas"
crus.mkdir()
saida.mkdir()
certos = falhas = 0


def ok(nome, v, extra=""):
    global certos, falhas
    certos, falhas = certos + bool(v), falhas + (not v)
    print(("  ok     " if v else "  FALHOU ") + nome + ("" if v else f"  -> {extra}"), flush=True)


def clipe(p, cor="gray", t=4):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s=360x640:d={t}:r=24", "-vf", f"drawbox=c={cor}@.4:t=fill", "-c:v", "libx264", "-preset", "ultrafast", str(p)], check=True)


for n, c in (("cru 1", "red"), ("cru 2", "green"), ("cru 3", "blue"), ("cru 4", "white"), ("cru: 5".replace(":", ""), "black")):
    clipe(crus / f"{n}.mp4", c)
    time.sleep(.05)
clipe(raiz / "molde.mp4", "gold", 6)
(crus / "leia.txt").write_text("não é vídeo")
amb = {**os.environ, "VULTO_ED_DADOS": str(dados), "VULTO_ED_PORTA": str(PORTA), "VULTO_ED_CLAUDE": str(AQUI / "claude_falso.py"), "VULTO_ED_SEM_FIREWALL": "1", "VULTO_ED_PORTA_CEL": str(PORTA + 9), "VULTO_ED_OUVIDO": str(AQUI / "ouvido_falso.py"), "VULTO_ED_GOOGLE": G.ligar(), "VULTO_ED_RITMO": "0.02", "VULTO_ED_PAUSA": ".03", "FALSO_PASSO": ".3", "PYTHONUTF8": "1"}


def ligar():
    p = subprocess.Popen([sys.executable, "-B", str(AQUI.parent / "servidor.py"), "--sem-navegador"], env=amb, stdout=open(raiz / "log.txt", "a"), stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            a = Api(PORTA, dados)
            a("fila")
            return p, a
        except (OSError, ValueError):
            time.sleep(.2)
    raise SystemExit("não ligou: " + (raiz / "log.txt").read_text())


def item(i):
    return next((x for x in a("fila")["itens"] if x["id"] == i), None)


def espera(f, t=60):
    fim = time.time() + t
    while time.time() < fim:
        if r := f():
            return r
        time.sleep(.1)
    return None


serv, a = ligar()
try:
    print("Segurança")
    def cru(rota, metodo="GET", corpo=None, **cab):
        r = urllib.request.Request(f"http://127.0.0.1:{PORTA}{rota}", corpo, {k.replace("_", "-"): v for k, v in cab.items()}, method=metodo)
        try:
            with urllib.request.urlopen(r, timeout=10) as x:
                return x.status, x.read(), x.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read(), e.headers
    ok("sem a senha interna, não lê", cru("/api/estado")[0] == 403)
    ok("sem a senha interna, não muda nada", cru("/api/ligar", "POST", b'{"ligada":false}', Content_Type="application/json")[0] == 403)
    ok("outro site não conversa com o app", cru("/api/estado", X_Vulto=a.k, Origin="https://malicioso.com")[0] == 403)
    ok("endereço trocado não passa", cru("/api/estado", X_Vulto=a.k, Host="malicioso.com")[0] == 403)
    ok("caminho livre não abre arquivo", all(cru(x)[0] == 404 for x in ("/arquivo/molde/1/../../painel.key", "/arquivo/capa/..%2f..%2fpainel.key", "/web/../servidor.py", "/servidor.py")))
    ok("página tem trava de conteúdo", "default-src 'self'" in cru("/")[2]["Content-Security-Policy"])

    print("Clientes e moldes")
    ok("cliente sem nome é recusado", a("salvar-cliente", {"nome": " "}).get("cod") == 400)
    c = a("salvar-cliente", {"nome": "Joey: Teste?", "arroba": "@joey", "fuso": "America/New_York", "idioma": "en", "obs": "Legenda no meio"})["id"]
    ok("arquivo que não é vídeo não vira molde", a("salvar-molde", {"cliente": c, "nome": "x", "arquivo": str(crus / "leia.txt")}).get("cod") == 400)
    m = a("salvar-molde", {"cliente": c, "nome": "Rápido", "notas": "copiar zoom", "arquivo": str(raiz / "molde.mp4")})["id"]
    ok("molde fica pronto com capa e prévia", espera(lambda: a("cliente", {"id": c})["moldes"][0]["pronto"]) and cru(f"/arquivo/molde/{m}/capa.jpg")[1][:2] == b"\xff\xd8" and cru(f"/arquivo/molde/{m}/previa.mp4", Range="bytes=0-9")[0] == 206)
    vs = a("pasta", {"id": c, "pasta": str(crus)})["videos"]
    ok("pasta mostra só os vídeos", len(vs) == 5, vs)
    ok("miniatura do vídeo cru", cru(f"/arquivo/mini/{vs[0]['chave']}.jpg")[1][:2] == b"\xff\xd8")
    v = {x["nome"][:5]: x["chave"] for x in vs}
    a("ajustes", {"entregas": str(saida)})
    ok("vídeo de fora da pasta não entra na fila", a("editar", {"cliente": c, "molde": m, "videos": ["f" * 24]}).get("cod") == 400)

    if PARTE == "fila":
        print("Calendário")
        l = a("lembrete", {"dia": "2026-12-30", "texto": " Entregar 2 vídeos do Greg "})["id"]
        l2 = a("lembrete", {"dia": "2026-12-28", "texto": "Reel da Dana"})["id"]
        ls = lambda: a("lembretes")["lembretes"]
        ok("lembretes guardados em ordem de data", [(x["dia"], x["texto"]) for x in ls()] == [("2026-12-28", "Reel da Dana"), ("2026-12-30", "Entregar 2 vídeos do Greg")], ls())
        ok("sem texto ou com dia que não existe é recusado", all(a("lembrete", x).get("cod") == 400 for x in ({"dia": "2026-12-30", "texto": " "}, {"dia": "2026-02-30", "texto": "x"}, {"dia": "", "texto": "x"}, {"dia": "2026-1-3", "texto": "x"})))
        a("lembrete", {"id": l, "feito": True})
        a("lembrete", {"id": l2, "dia": "2027-01-04", "texto": "Reel da Dana, adiado"})
        ok("marcar entregue e mudar de dia", [(x["dia"], x["feito"]) for x in ls()] == [("2026-12-30", 1), ("2027-01-04", 0)], ls())
        a("apagar-lembrete", {"id": l})
        ok("apagar lembrete", [x["id"] for x in ls()] == [l2] and a("apagar-lembrete", {"id": l}).get("cod") == 400)
        a("apagar-lembrete", {"id": l2})

        print("Lembretes por voz")
        fala = lambda t: a("voz-ouvir", {"som": base64.b64encode(t.encode()).decode()})
        ok("ouve e devolve o texto", a("voz-preparar", {}) == {"ok": True} and fala("dois vídeos do Joey") == {"texto": "dois vídeos do Joey"})
        ok("gravação estragada não trava as próximas", fala("ESTRAGADO").get("cod") == 400 and fala("oi") == {"texto": "oi"})
        r = a("voz-entender", {"texto": "sexta dois do Joey, terça o da Dana e a capa do Luke"})
        ok("acha as entregas, e dia que não existe vem vazio", [bool(x["dia"]) for x in r["itens"]] == [True, True, False] and r["itens"][0]["duvida"], r)
        ok("fala sem entrega vem vazia", a("voz-entender", {"texto": "nada aqui"})["itens"] == [])
        r2 = a("voz-entender", {"texto": "SEM-CLAUDE entregar o vídeo"})
        ok("sem o Claude, a fala não se perde", r2["itens"] == [{"dia": None, "texto": "SEM-CLAUDE entregar o vídeo", "duvida": ""}] and r2["aviso"], r2)
        ok("lista com um dia faltando não salva nada", a("lembretes-varios", {"itens": r["itens"]}).get("cod") == 400 and ls() == [])
        ok("salva todos de uma vez", len(a("lembretes-varios", {"itens": r["itens"][:2]})["ids"]) == 2 and len(ls()) == 2)
        for x in ls():
            a("apagar-lembrete", {"id": x["id"]})

        print("Aviso antes da entrega")
        dia = lambda n: f"{datetime.now() + timedelta(days=n):%Y-%m-%d}"
        def anotar(n, criado, texto="Vídeo"):  # anotado há "criado" dias
            i = a("lembrete", {"dia": dia(n), "texto": texto})["id"]
            with sqlite3.connect(dados / "editors.db") as con:
                con.execute("UPDATE lembretes SET criado_em=? WHERE id=?", (time.time() - criado * 86400, i))
            return i
        a("ajustes", {"aviso_hora": "00:00"})
        avisar = lambda: a("avisos", {})["aviso"]
        i = anotar(1, 5, "Vídeo do Greg")
        anotar(2, 5, "Longe")
        veio = avisar()
        ok("avisa na véspera, só a entrega certa", veio == {"titulo": "Entrega amanhã", "texto": "Vídeo do Greg"}, veio)
        ok("avisa uma vez só", avisar() is None)
        a("lembrete", {"id": i, "dia": dia(3), "texto": "Vídeo do Greg"})
        ok("adiar a entrega vale um aviso novo, no dia certo", avisar() is None and a("lembrete", {"id": i, "dia": dia(1), "texto": "x"}) and avisar() is None)
        anotar(0, 5, "Hoje mesmo")
        anotar(1, 5, "A & B <c>")
        a("lembrete", {"id": anotar(1, 5, "Entregue"), "feito": True})
        anotar(-1, 5, "Passou")
        a("ajustes", {"aviso_antes": 2})
        veio = avisar()
        ok("várias viram um aviso só; entregues e passadas ficam de fora", veio == {"titulo": "3 entregas chegando", "texto": "Hoje: Hoje mesmo\nAmanhã: A & B <c>\nEm 2 dias: Longe"}, veio)
        a("ajustes", {"aviso_antes": 0})
        anotar(1, 5)
        ok("dá para desligar", avisar() is None and a("ajustes", {"aviso_antes": 5}).get("cod") == 400 and a("ajustes", {"aviso_hora": "25:00"}).get("cod") == 400)
        os.environ.update(VULTO_ED_DADOS=str(raiz / "outro"))
        import servidor as SV
        q = lambda d, criado, antes: SV.hora_de_avisar({"dia": d, "criado_em": datetime.fromisoformat(criado).timestamp()}, antes, "09:00")
        ok("anotado em cima da hora, avisa na próxima manhã", [f"{x:%d %H}" if x else None for x in (q("2026-12-30", "2026-12-24T15:00", 1), q("2026-12-25", "2026-12-24T15:00", 1), q("2026-12-25", "2026-12-24T08:00", 1), q("2026-12-24", "2026-12-24T15:00", 1), q("2026-12-28", "2026-12-26T10:00", 3))] == ["29 09", "25 09", "24 09", None, "27 09"])
        ok("abrir com o Windows só existe no app instalado", a("ajustes", {"com_windows": True}).get("cod") == 400 and a("estado")["aviso"]["app"] is False)
        print("Celular")
        import hashlib, http.client, ssl
        fora = ssl.create_default_context()
        fora.check_hostname, fora.verify_mode = False, ssl.CERT_NONE
        sha = lambda t: hashlib.sha256(t.encode()).hexdigest()

        def cel(rota, corpo=None, chave="", bruto=None, **cab):
            x = http.client.HTTPSConnection("127.0.0.1", PORTA + 10, context=fora, timeout=20)
            x.connect()
            digital = hashlib.sha256(x.sock.getpeercert(True)).hexdigest()
            x.request("GET" if corpo is None and bruto is None else "POST", rota, bruto if bruto is not None else None if corpo is None else json.dumps(corpo), {"X-Vulto-Aparelho": chave, **cab})
            y = x.getresponse()
            b = y.read()
            x.close()
            return y.status, (json.loads(b) if "json" in y.getheader("Content-Type", "") else b), digital

        def fechada():
            try:
                cel("/oi")
            except OSError:
                return True
        ok("sem celular conectado, a porta nem existe", fechada())
        ok("ao conectar um novo, o PC abre a porta e espera", a("dispositivo-novo", {})["falta"] > 170 and cel("/oi")[1] == {"vulto": 1, "aceita": True})
        ok("sem aprovação, não vê nada", all(cel(p, c)[0] == 401 for p, c in (("/api/resumo", {}), ("/arquivo/mini/" + "a" * 24 + ".jpg", None), ("/api/estado", {}), ("/enviar?cliente=1&nome=a.mp4", {}))))
        segredo = "s" * 40
        _, r, digital = cel("/parear/pedir", {"nome": "  Galaxy   do Nick ", "compromisso": sha(segredo)})
        ok("segredo diferente do prometido é recusado", cel("/parear/mostrar", {"id": r["id"], "segredo": "outro"})[0] == 400 and a("dispositivos")["pedido"] is None)
        cel("/parear/mostrar", {"id": r["id"], "segredo": segredo})
        num = f"{int(sha(digital + segredo + r['sorteio'])[:12], 16) % 1_000_000:06d}"
        ok("PC e celular chegam ao mesmo número", a("dispositivos")["pedido"] == {"nome": "Galaxy do Nick", "numero": num}, a("dispositivos"))
        ok("outro celular não fura a vez", cel("/parear/pedir", {"nome": "x", "compromisso": sha("x")})[0] == 400)
        eu = {"id": r["id"], "segredo": segredo}
        ok("antes de aprovar, não recebe a chave", cel("/parear/espera", eu)[1] == {"estado": "esperando", "chave": None})
        ok("aprovar o número errado não vale", a("dispositivo-responder", {"aceitar": True, "numero": "000000" if num != "000000" else "1"}).get("cod") == 400)
        a("dispositivo-responder", {"aceitar": True, "numero": num})
        k = cel("/parear/espera", eu)[1]["chave"]
        z = cel("/api/resumo", {}, k)[1]
        ok("aprovado, vê o resumo, sem caminhos do PC", z["clientes"][0]["nome"].startswith("Joey") and str(raiz).replace("\\", "\\\\") not in json.dumps(z), z)
        ok("depois de um, a espera acaba", a("dispositivos")["falta"] == 0 and cel("/parear/pedir", {"nome": "x", "compromisso": sha("x")})[0] == 400)
        ok("celular não alcança ajustes, pastas nem prospecção", all(cel("/api/" + p, {}, k)[0] == 404 for p in ("ajustes", "pasta", "salvar-cliente", "desligar", "dispositivo-novo", "prospectar", "drive-sair", "estado")))
        l = {"chave": "abc-1", "dia": dia(20), "texto": "Do celular"}
        ok("entrega marcada no celular aparece no PC, sem repetir", cel("/api/lembrete", l, k)[1] == cel("/api/lembrete", l, k)[1] and [x["texto"] for x in ls()].count("Do celular") == 1)
        d = cel("/api/cliente", {"id": c}, k)[1]
        ok("vê moldes e vídeos do cliente", len(d["videos"]) == 5 and d["moldes"][0]["pronto"] and cel(f"/arquivo/capa/{m}.jpg".replace("capa", "molde", 1).replace(".jpg", "/capa.jpg"), None, k)[1][:2] == b"\xff\xd8", d)
        video = (crus / "cru 1.mp4").read_bytes()
        s1, e1, _ = cel(f"/enviar?cliente={c}&nome=..%2F..%2Fcru%201.mp4", None, k, video)
        ok("vídeo do celular entra na pasta do cliente sem gravar por cima", s1 == 200 and e1["nome"] == "cru 1 (2).mp4" and (crus / "cru 1 (2).mp4").read_bytes() == video, e1)
        ok("o que não é vídeo é recusado e não sobra resto", cel(f"/enviar?cliente={c}&nome=a.exe", None, k, b"x")[0] == 400 and not list(crus.glob("*.recebendo")))
        (crus / "cru 1 (2).mp4").unlink()
        a("dispositivo-tirar", {"id": a("dispositivos")["aparelhos"][0]["id"]})
        ok("desconectar vale na hora e o celular fica sabendo", cel("/api/resumo", {}, k)[0] == 401 and cel("/arquivo/capa/1.jpg", None, k)[0] == 401)
        time.sleep(2.5)
        ok("sem mais ninguém, a porta fecha", fechada())
        for x in ls():
            a("apagar-lembrete", {"id": x["id"]})

        print("Fila de 3")
        a("ligar", {"ligada": False})
        ok("3 vídeos entram na fila", a("editar", {"cliente": c, "molde": m, "videos": [v["cru 1"], v["cru 2"], v["cru 3"]], "antes": True})["n"] == 3)
        time.sleep(1.5)
        f = [x for x in a("fila")["itens"]]
        ok("pausada, nenhum começa", [x["status"] for x in f] == ["na_fila"] * 3, f)
        a("mover", {"id": f[2]["id"], "cima": True})
        ordem = [x["nome"] for x in a("fila")["itens"]]
        ok("dá para mudar a ordem", ordem == ["cru 1", "cru 3", "cru 2"], ordem)
        visto, junto, etapas = [], 0, set()
        a("ligar", {"ligada": True})
        fim = time.time() + 120
        while time.time() < fim:
            it = a("fila")["itens"]
            ed = [x for x in it if x["status"] == "editando"]
            junto = max(junto, len(ed))
            for x in ed:
                etapas.add(x["etapa"])
                if x["nome"] not in visto:
                    visto.append(x["nome"])
            if all(x["status"] == "pronto" for x in it):
                break
            time.sleep(.08)
        ok("um começa sozinho quando o outro termina", visto == ordem, visto)
        ok("nunca dois ao mesmo tempo", junto == 1, junto)
        ok("a timeline mostra as etapas", {"referencia", "cortes", "motions", "render", "conferir"} <= etapas, etapas)
        pr = [x for x in a("fila")["itens"] if x["status"] == "pronto"]
        ok("os 3 ficaram prontos e salvos na pasta do cliente", len(pr) == 3 and len(list((saida / "Joey Teste").glob("* - editado.mp4"))) == 3, list(saida.rglob("*")))
        ok("o antes foi salvo junto", len(list((saida / "Joey Teste").glob("* - antes.mp4"))) == 3)
        ok("resumo e lista do que conferir", len(pr[0]["resumo"]["conferir"]) == 2)
        ok("o vídeo toca na tela", cru(f"/arquivo/pronto/{pr[0]['id']}.mp4")[0] == 200 and cru(f"/arquivo/capa/{pr[0]['id']}.jpg")[0] == 200)
        ok("o original não foi tocado", all(x.stat().st_size > 1000 for x in crus.glob("*.mp4")) and len(list(crus.iterdir())) == 6)
        ok("o molde aprendeu com a primeira edição", a("cliente", {"id": c})["moldes"][0]["aprendido"] and (dados / f"moldes/{m}/base/build.py").exists())
        ok("sem Google conectado, fica só na pasta", all(x["drive"] is None for x in pr))

        print("Ajuste, erro, parar e limite")
        p1 = pr[0]["id"]
        ok("ajuste vazio é recusado", a("ajuste", {"id": p1, "texto": " "}).get("cod") == 400)
        a("ajuste", {"id": p1, "texto": "legenda maior", "lembrar": True})
        x = espera(lambda: (y := item(p1))["status"] == "pronto" and y)
        ses = (dados / f"trabalhos/{p1}/sessoes.txt").read_text(encoding="utf-8").split("\n")
        ok("ajuste gera a versão 2, continuando a mesma conversa", x and x["versao"] == 2 and "v2" in x["arquivo"] and "continuou AJUSTE" in ses[1] and ses[0].split()[0] == ses[1].split()[0], ses)
        ok("a versão 1 continua na pasta", len(list((saida / "Joey Teste").glob("*editado*.mp4"))) == 4)
        ok("o molde lembra do ajuste", "legenda maior" in a("cliente", {"id": c})["moldes"][0]["regras"])
        a("editar", {"cliente": c, "molde": m, "videos": [v["cru 4"]], "obs": "TESTE-ERRO"})
        a("editar", {"cliente": c, "molde": m, "videos": [v["cru 5"]], "obs": "normal"})
        ids = sorted(x["id"] for x in a("fila")["itens"])[-2:]
        espera(lambda: item(ids[1])["status"] == "pronto")
        ok("erro em um não trava o próximo da fila", item(ids[0])["status"] == "erro" and item(ids[1])["status"] == "pronto", [item(i) for i in ids])
        a("tentar", {"id": ids[0]})
        ok("tentar de novo funciona", espera(lambda: item(ids[0])["status"] == "pronto"))
        a("editar", {"cliente": c, "molde": m, "videos": [v["cru 1"]]})
        i = max(x["id"] for x in a("fila")["itens"])
        espera(lambda: item(i)["etapa"] == "cortes")
        ok("tirar no meio da edição é recusado", a("tirar", {"id": i}).get("cod") == 400)
        a("parar", {"id": i})
        ok("parar para na hora", espera(lambda: item(i)["status"] == "erro", 8) and "parou" in item(i)["erro"], item(i))
        a("tirar", {"id": i})
        ok("tirar da lista", item(i) is None and not (dados / f"trabalhos/{i}").exists())
        a("editar", {"cliente": c, "molde": m, "videos": [v["cru 2"]], "obs": "TESTE-LIMITE"})
        i = max(x["id"] for x in a("fila")["itens"])
        esperou = espera(lambda: a("fila")["volta"] or (item(i)["detalhe"] or "").startswith("Esperando"), 15)
        ok("limite do plano: espera e continua sozinho", esperou and espera(lambda: item(i)["status"] == "pronto", 60), item(i))
        a("editar", {"cliente": c, "molde": m, "videos": [v["cru 3"]], "obs": "TESTE-VAZIO"})
        i = max(x["id"] for x in a("fila")["itens"])
        ok("Claude sem entregar vira erro claro", espera(lambda: item(i)["status"] == "erro") and "sem entregar" in item(i)["erro"])
        a("tirar", {"id": i})

        a("editar", {"cliente": c, "molde": m, "videos": [v["cru 2"]], "obs": "TESTE-REDE TESTE-SUMIU"})
        i = max(x["id"] for x in a("fila")["itens"])
        ok("internet caiu: espera na fila e, se a conversa sumiu, segue numa nova", espera(lambda: item(i)["status"] == "pronto", 40), item(i))
        a("ajuste", {"id": i, "texto": "mais claro TESTE-ERRO"})
        espera(lambda: item(i)["status"] == "erro", 20)
        a("tirar", {"id": i})
        ok("desistir de um ajuste com erro mantém o vídeo pronto", item(i) and item(i)["status"] == "pronto" and item(i)["versao"] == 1 and (dados / f"trabalhos/{i}/projeto").exists(), item(i))

        print("Fechar no meio e abrir de novo")
        a("editar", {"cliente": c, "molde": m, "videos": [v["cru 4"]]})
        i = max(x["id"] for x in a("fila")["itens"])
        espera(lambda: item(i)["etapa"] == "motions")
        a("desligar", {})
        serv.wait(10)
        serv, a = ligar()
        ok("continua de onde parou, sozinho", espera(lambda: item(i)["status"] == "pronto") and "continuou" in (dados / f"trabalhos/{i}/sessoes.txt").read_text(encoding="utf-8").strip().split("\n")[-1])

        print("Apagar")
        ok("cliente apagado, vídeos prontos continuam no PC", a("apagar-cliente", {"id": c}).get("ok") and len(list((saida / "Joey Teste").glob("*.mp4"))) >= 6)
    else:
        a("editar", {"cliente": c, "molde": m, "videos": [v["cru 2"]]})
        p1 = a("fila")["itens"][0]["id"]
        ok("vídeo de base ficou pronto", espera(lambda: item(p1)["status"] == "pronto"))
        print("Google Drive (de mentira)")
        reg = raiz / "client_secret_teste.json"
        reg.write_text(json.dumps({"web": {"client_id": "1-a.apps.googleusercontent.com"}}))
        ok("registro do tipo errado é explicado", "Aplicativo da Web" in a("drive-registro", {"caminho": str(reg)}).get("erro", ""))
        reg.write_text(json.dumps({"installed": {"client_id": "123-abc.apps.googleusercontent.com", "client_secret": "seg-redo", "project_id": "teste"}}))
        a("drive-registro", {"caminho": str(reg)})
        ok("o segredo fica cifrado no computador", not any(b"seg-redo" in x.read_bytes() for x in dados.rglob("*") if x.is_file() and x.stat().st_size < 5_000_000))
        ok("volta de login sem pedido é recusada", "Não conectou".encode() in cru("/oauth?state=x&code=y")[1])
        # conecta sem abrir o navegador: grava o login de mentira pelo próprio módulo
        a("desligar", {})
        serv.wait(10)
        os.environ.update(amb)
        from banco import Banco
        from cofre import Cofre
        from drive import Drive
        d = Drive(Banco(dados), Cofre(dados), f"http://127.0.0.1:{PORTA}/oauth")
        url = d.iniciar()
        ok("pede só a permissão mínima do Drive", "drive.file" in url and url.count("auth%2Fdrive") == 1 and "code_challenge" in url)
        d.concluir({"state": next(iter(d.pedidos)), "code": "abc"})
        serv, a = ligar()
        e = a("estado")["drive"]
        ok("conectado e mostrando a conta", e["conectado"] and e["conta"] == "editor@exemplo.com", e)
        G.FALHAS["put"] = 1
        a("drive-enviar", {"id": p1})
        x = espera(lambda: (y := item(p1))["drive"] in ("enviado", "erro") and y, 40)
        ok("sobe para o Drive mesmo com a internet falhando", x and x["drive"] == "enviado", x)
        arqs = {k: z for k, z in G.ARQ.items()}
        vid = next(z for z in arqs.values() if z["name"].endswith(".mp4"))
        local = Path(sqlite3.connect(dados / "editors.db").execute("SELECT saida FROM trabalhos WHERE id=?", (p1,)).fetchone()[0])
        ok("o arquivo chegou inteiro", vid["bytes"] == local.read_bytes())
        ok("fica em Vulto for Editors / nome do cliente", [z["name"] for z in arqs.values()][:2] == ["Vulto for Editors", "Joey: Teste?"] and vid["parents"] == [[k for k in arqs][1]])
        ok("nada é público antes de você clicar", not G.PERMISSOES)
        r = a("drive-link", {"id": p1})
        ok("copiar link libera só para ver e monta a mensagem", G.PERMISSOES == [(vid["id"], {"role": "reader", "type": "anyone"})] and r["link"] in r["mensagem"] and "Joey" in r["mensagem"], r)
        a("ajuste", {"id": p1, "texto": "cor mais fria"})
        x = espera(lambda: (y := item(p1))["versao"] == 2 and y["status"] == "pronto" and y["drive"] == "enviado" and y, 40)
        ok("ajuste sobe sozinho e mantém o mesmo link", x and x["drive_link"] == r["link"] and vid["trocas"] == 1 and x["publico"] == 1, (item(p1), vid["trocas"], (raiz / "log.txt").read_text(encoding="utf-8")[-600:]))

        print("Prospecção (Instagram de mentira)")
        letras = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
        def codigo(dias, extra=0):
            n = ((int((datetime.now(timezone.utc) - timedelta(days=dias)).timestamp() * 1000) - 1314220021721) << 23) + extra
            s = ""
            while n:
                s, n = letras[n % 64] + s, n // 64
            return s.rjust(11, "A")
        gente = {"ana.pilates": ("8.214", "Estados Unidos", 2), "bia.moves": ("3,1 mil", "United States", 2), "carla.strong": ("5.400", "Estados Unidos", 2), "dora.famosa": ("250 mil", "Estados Unidos", 2), "eva.parada": ("4.000", "Estados Unidos", 40), "fia.fora": ("4.100", "Brasil", 2),
                 "gil.repost": ("6.000", "Estados Unidos", 2), "hana.fraca": ("7.000", "Estados Unidos", 2)}
        posts = {codigo(3, k): p for k, p in enumerate(gente)}
        onde, acoes, modos, travado = ["/"], [], [], [False]
        foto = (dados / f"trabalhos/{p1}/capa.jpg").read_bytes()

        def janela():
            while serv.poll() is None:
                try:
                    p = a("nav-proximo")["pedido"]
                except Exception:
                    time.sleep(.2)
                    continue
                if not p:
                    continue
                v, cod = None, p.get("codigo", "")
                acoes.append(p["acao"])
                if p["acao"] == "ir":
                    onde[0] = p["url"].replace("https://www.instagram.com", "")
                elif p["acao"] == "painel":
                    modos.append((p["aberto"], p.get("modo")))
                elif p["acao"] == "foto":
                    v = base64.b64encode(foto).decode()
                else:
                    eu = onde[0].strip("/").split("/")
                    if "location.pathname,entrar" in cod:
                        v = {"u": "/challenge/x" if travado[0] and "explore" in onde[0] else onde[0], "entrar": False, "menu": True, "texto": "Início Reels Mensagens " * 40}
                    elif "slice(0,24)" in cod and "main a" in cod:
                        v = list(posts)
                    elif "og:title" in cod:
                        q = posts[eu[1]]
                        v = {"t": "", "d": f'120 likes, 4 comments - {q} on December 20, 2026: "Your posture is fixable."', "link": f"/{q}/", "quando": ""}
                    elif "querySelector('header')" in cod and "reels:" in cod:
                        n, pais, idade = gente[eu[0]]
                        v = {"header": f"{eu[0]} | 90 publicações | {n} seguidores | coach {'repost page' if 'repost' in eu[0] else ''}", "numeros": [], "site": [], "reels": [{"c": codigo(idade + k * 2, k), "v": "2,5 mil", "fixo": False, "meu": True} for k in range(12)]}
                    elif "Conta situada" in cod:
                        v = gente[eu[0]][1]
                    else:
                        v = True
                    v = json.dumps(v)
                a("nav-resposta", {"id": p["id"], "ok": True, "valor": v})

        form = {"nichos": ["coaches"], "min": 1000, "max": 10000, "meta": 2, "semana": 1, "limite": 30, "pais": "us", "publico": "todos"}
        ok("sem a janela do app, explica em vez de travar", "dentro do aplicativo" in a("prospectar", form).get("erro", ""))
        threading.Thread(target=janela, daemon=True).start()
        espera(lambda: a("estado")["janela"], 10)
        ok("mínimo maior que o máximo é recusado", a("prospectar", {**form, "min": 9000, "max": 100}).get("cod") == 400)
        a("prospectar", {**form, "meta": 5, "limite": 30})
        r = espera(lambda: (y := a("fila")["rodada"])["status"] != "rodando" and y, 90)
        ls = {x["perfil"]: x for x in a("leads")["leads"]}
        ok("rodada termina sozinha", r["status"] == "pronta", r)
        ok("só entra quem passa em tudo", set(ls) <= {"ana.pilates", "bia.moves", "carla.strong", "hana.fraca"} and "ana.pilates" in ls, set(ls))
        ok("descartes explicados", {"seguidores", "posta pouco", "outro país", "página que reposta outros"} <= set(r["descartes"]), r["descartes"])
        ok("lead vem com nota, motivo e DM em inglês", ls["ana.pilates"]["nota"] == 9 and ls["ana.pilates"]["dm"].startswith("Hey ") and ls["ana.pilates"]["seguidores"] == 8214, ls["ana.pilates"])
        ok("o app só navega e lê, nunca manda DM", set(acoes) <= {"ir", "js", "foto", "painel"})
        ok("a janela do Instagram fecha no fim", modos[-1][0] is False and ("login" in modos[0]), modos)
        travado[0] = True
        a("prospectar", form)
        r = espera(lambda: (y := a("fila")["rodada"])["status"] != "rodando" and y, 30)
        ok("se o Instagram pedir verificação, para na hora", r["status"] == "parada" and "verificação" in r["detalhe"], r)
        l = ls["ana.pilates"]["id"]
        ok("DM editada fica salva", a("lead", {"id": l, "dm": "Hey Ana!", "status": "enviada"}).get("ok"))
        n = a("lead-cliente", {"id": l})["cliente"]
        ok("lead vira cliente", a("cliente", {"id": n})["cliente"]["arroba"] == "ana.pilates")
        r = a("exportar", {"onde": "drive"})
        ok("planilha vai para o Drive", "spreadsheets" in r.get("link", ""), r)
        csv = raiz / "antiga.csv"
        csv.write_text('Data,Perfil,Link,Nicho,País,Sinal do país,Seguidores,Último Reels,Reels em 30 dias,Nota,Motivo,DM personalizada,Status\n22/12/2026,@velho.lead,x,Coach,EUA,bio,5000,20/12/2026,8,8,bom,"Hey Mike! Nice.",DM enviada\n22/12/2026,@ana.pilates,x,Coach,EUA,bio,5000,20/12/2026,8,8,bom,oi,Novo\n', encoding="utf-8-sig")
        ok("importa a planilha antiga sem repetir ninguém", a("importar", {"caminho": str(csv)})["n"] == 1 and any(x["perfil"] == "velho.lead" and x["status"] == "enviada" for x in a("leads")["leads"]))

        a("drive-sair", {})
        ok("desconectar o Google apaga o login", not a("estado")["drive"]["conectado"])
finally:
    try:
        a("desligar", {})
        serv.wait(10)
    except Exception:
        serv.kill()
log = (raiz / "log.txt").read_text(encoding="utf-8", errors="replace")
ok("nenhum erro interno no registro", "Erro interno" not in log and "Traceback" not in log and "Erro n" not in log, log[-1500:])
print(f"\n{certos} certos, {falhas} falhas")
shutil.rmtree(raiz, ignore_errors=True)
sys.exit(bool(falhas))
