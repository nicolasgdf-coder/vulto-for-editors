"""Vulto for Editors: servidor local. Só atende este computador (127.0.0.1)."""
import html
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
import winreg
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl

import claude
import dispositivos as D
import prospeccao as P
import voz
from banco import Banco
from claude import SEM_JANELA, Erro
from cofre import Cofre
from drive import Drive
from edicao import SKILL, VIDEOS, Estudio, nome_limpo

AQUI = Path(__file__).resolve().parent
DADOS = Path(os.environ.get("VULTO_ED_DADOS") or Path.home() / ".vulto-editors")
PORTA = int(os.environ.get("VULTO_ED_PORTA") or 8766)
PAGINAS = {"/app.css": ("app.css", "text/css"), "/app.js": ("app.js", "text/javascript")}

banco, cofre = Banco(DADOS), Cofre(DADOS)
drive = Drive(banco, cofre, f"http://127.0.0.1:{PORTA}/oauth")
estudio = Estudio(banco, DADOS, drive)
nav = P.Navegador()
garimpo = P.Garimpo(banco, nav)
ouvinte = voz.Voz()


def segredo():
    """Senha interna: só as telas do próprio app a conhecem. Barra qualquer outro site ou página."""
    a = DADOS / "painel.key"
    if not a.exists():
        a.write_text(secrets.token_urlsafe(32), encoding="ascii")
    return a.read_text(encoding="ascii").strip()


SEGREDO = segredo()


def txt(d, k, n):
    return str(d.get(k) or "").strip()[:n]


def exigir(tabela, i):
    r = banco.uma(f"SELECT * FROM {tabela} WHERE id=?", i)
    if not r:
        raise Erro("Isso não existe mais. Atualize a tela.")
    return r


# ---------- telas ----------
TRAB = "SELECT t.*,c.nome cliente,m.nome molde FROM trabalhos t LEFT JOIN clientes c ON c.id=t.cliente_id LEFT JOIN moldes m ON m.id=t.molde_id"


def pct(t):
    """Quanto falta do render, contado pela ferramenta que está gerando o vídeo."""
    try:
        d = json.loads((estudio.trab(t["id"]) / "andamento.json").read_text(encoding="utf-8"))
        return d if time.time() - d["em"] < 90 else None
    except (OSError, ValueError, KeyError):
        return None


def arrumar(t):
    t = {k: v for k, v in t.items() if k not in ("sessao", "drive_id", "origem")}
    t["resumo"] = json.loads(t["resumo"]) if t["resumo"] else None
    if t["status"] == "editando" and (a := pct(t)):
        t["pct"], t["detalhe"] = a["pct"], a["texto"]
    t["tem_antes"] = bool(t.pop("saida_antes"))
    t["existe"] = bool(t["saida"] and Path(t["saida"]).is_file())
    t["arquivo"] = Path(t["saida"]).name if t["saida"] else None
    return t


def estado(_):
    cs = banco.linhas("SELECT c.*,(SELECT COUNT(*) FROM moldes WHERE cliente_id=c.id) moldes,(SELECT COUNT(*) FROM trabalhos WHERE cliente_id=c.id AND status='pronto') prontos,(SELECT COUNT(*) FROM trabalhos WHERE cliente_id=c.id AND status IN ('na_fila','editando')) na_fila,"
                      "(SELECT MAX(pronto_em) FROM trabalhos WHERE cliente_id=c.id) ultimo FROM clientes c ORDER BY COALESCE(ultimo,c.criado_em) DESC")
    for c in cs:
        c.pop("drive_pasta")
    achado = None if cofre.tem("cliente") else drive.achado()
    return {"clientes": cs, "teste": bool(os.environ.get("VULTO_ED_CLAUDE")), "claude": bool(claude.caminho()), "skill": (SKILL / "SKILL.md").exists() and (SKILL / ".venv").exists(), "ffmpeg": bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), "node": bool(shutil.which("node")),
            "drive": {"conectado": drive.conectado(), "conta": banco.config("drive_conta", ""), "registro": cofre.tem("cliente"), "ativar": drive.ativar(), "achado": achado and achado[0]},
            "ajustes": {"entregas": str(estudio.entregas()), "modelo": banco.config("modelo", "sonnet"), "drive_auto": banco.config("drive_auto", "1") == "1", "assinatura": banco.config("assinatura", "")}, "aviso": {**aviso(), "windows": com_windows(), "app": APP.exists()},
            "nichos": [{"id": k, "nome": v[0], "prioridade": v[1]} for k, v in P.NICHOS.items()], "paises": {k: v[0] for k, v in P.PAISES.items()}, "janela": nav.vivo()}


def fila(_):
    ls = [arrumar(t) for t in banco.linhas(TRAB + " WHERE t.status IN ('na_fila','editando','erro') ORDER BY t.status<>'editando',t.ordem,t.id")]
    pr = [arrumar(t) for t in banco.linhas(TRAB + " WHERE t.status='pronto' ORDER BY t.pronto_em DESC LIMIT 60")]
    r = banco.uma("SELECT * FROM rodadas ORDER BY id DESC LIMIT 1")
    e = estudio.espera
    return {"espera": {"motivo": e["motivo"], "texto": e["texto"]} if e and not estudio.atual else None, "ligada": estudio.ligada(), "volta": estudio.volta if estudio.volta > time.time() else None, "itens": ls + pr, "agora": time.time(), "rodada": r and rodada(r), "celular": aparelhos.aberta()}


def rodada(r):
    return {**r, "pedido": json.loads(r["pedido"]), "descartes": json.loads(r["descartes"]), "termos": json.loads(r["termos"])}


def ver_cliente(d):
    c = exigir("clientes", d.get("id"))
    c.pop("drive_pasta")
    ms = banco.linhas("SELECT m.*,(SELECT COUNT(*) FROM trabalhos WHERE molde_id=m.id AND status='pronto') usos FROM moldes m WHERE cliente_id=? ORDER BY id", c["id"])
    for m in ms:
        m.pop("arquivo")
        m["aprendido"] = (estudio.molde(m["id"]) / "base").exists()
    r = {"cliente": c, "moldes": ms, "videos": [], "aviso": None}
    if c["pasta"]:
        try:
            r["videos"] = estudio.listar(c["pasta"], c["id"])
        except Erro as e:
            r["aviso"] = str(e)
    return r


# ---------- clientes e moldes ----------
def salvar_cliente(d):
    if not txt(d, "nome", 80):
        raise Erro("Escreva o nome do cliente.")
    v = {"nome": txt(d, "nome", 80), "arroba": txt(d, "arroba", 60).lstrip("@"), "fuso": txt(d, "fuso", 40), "idioma": d.get("idioma") if d.get("idioma") in ("en", "pt", "es") else "en", "obs": txt(d, "obs", 2000)}
    if not re.fullmatch(r"[\w/+-]*", v["fuso"]):
        raise Erro("Fuso horário inválido.")
    if d.get("id"):
        exigir("clientes", d["id"])
        banco.mudar("clientes", d["id"], **v)
        return {"id": d["id"]}
    return {"id": banco.inserir("clientes", **v, criado_em=time.time())}


def ocupado(coluna, i):
    if banco.uma(f"SELECT 1 FROM trabalhos WHERE {coluna}=? AND status IN ('na_fila','editando')", i):
        raise Erro("Há vídeos na fila usando isto. Espere terminarem ou tire da fila.")


def apagar_cliente(d):
    c = exigir("clientes", d.get("id"))
    ocupado("cliente_id", c["id"])
    for m in banco.linhas("SELECT id FROM moldes WHERE cliente_id=?", c["id"]):
        apagar_molde(m)
    for t in banco.linhas("SELECT id FROM trabalhos WHERE cliente_id=?", c["id"]):
        shutil.rmtree(estudio.trab(t["id"]), ignore_errors=True)  # só a cópia de trabalho; os prontos ficam na pasta de entregas
    banco.rodar("DELETE FROM trabalhos WHERE cliente_id=?", c["id"])
    banco.rodar("UPDATE leads SET cliente_id=NULL WHERE cliente_id=?", c["id"])
    banco.rodar("DELETE FROM clientes WHERE id=?", c["id"])
    return {"ok": True}


def escolher(d):
    """Abre a janela do Windows para escolher pasta ou arquivo."""
    tipo = d.get("tipo")
    if tipo not in ("pasta", "video", "csv", "json"):
        raise Erro("Pedido inválido.")
    r = subprocess.run([sys.executable, str(AQUI / "seletor.py"), tipo, *([txt(d, "inicio", 400)] if txt(d, "inicio", 400) and Path(txt(d, "inicio", 400)).is_dir() else [])], capture_output=True, text=True, encoding="utf-8", creationflags=SEM_JANELA)
    return {"caminho": r.stdout.strip() or None}


def pasta(d):
    c = exigir("clientes", d.get("id"))
    if not Path(txt(d, "pasta", 500)).is_dir():
        raise Erro("Essa pasta não existe.")
    banco.mudar("clientes", c["id"], pasta=str(Path(txt(d, "pasta", 500))))
    return ver_cliente(d)


def salvar_molde(d):
    if not txt(d, "nome", 80):
        raise Erro("Dê um nome ao molde.")
    if d.get("id"):
        exigir("moldes", d["id"])
        banco.mudar("moldes", d["id"], nome=txt(d, "nome", 80), notas=txt(d, "notas", 3000), regras=txt(d, "regras", 4000))
        return {"id": d["id"]}
    exigir("clientes", d.get("cliente"))
    return {"id": estudio.novo_molde(d["cliente"], txt(d, "nome", 80), txt(d, "notas", 3000), txt(d, "arquivo", 600))}


def apagar_molde(d):
    m = exigir("moldes", d.get("id"))
    ocupado("molde_id", m["id"])
    banco.rodar("DELETE FROM moldes WHERE id=?", m["id"])
    shutil.rmtree(estudio.molde(m["id"]), ignore_errors=True)
    return {"ok": True}


def recomecar_molde(d):
    """Esquece o projeto aprendido: a próxima edição volta a olhar só o vídeo do molde."""
    m = exigir("moldes", d.get("id"))
    ocupado("molde_id", m["id"])
    shutil.rmtree(estudio.molde(m["id"]) / "base", ignore_errors=True)
    return {"ok": True}


# ---------- fila ----------
def editar(d):
    c, m = exigir("clientes", d.get("cliente")), exigir("moldes", d.get("molde"))
    ks = [k for k in d.get("videos") or [] if isinstance(k, str)][:200]
    if m["cliente_id"] != c["id"] or not ks:
        raise Erro("Escolha um molde e pelo menos um vídeo.")
    if not m["pronto"]:
        raise Erro("O molde ainda está sendo preparado. Espere alguns segundos.")
    e = estado({})
    if not (e["claude"] and e["skill"] and e["ffmpeg"] and e["node"]):
        raise Erro("Falta uma das ferramentas de edição. Veja em Ajustes o que está faltando.")
    return {"n": estudio.enfileirar(c["id"], m["id"], ks, txt(d, "obs", 2000), bool(d.get("antes")))}


def ligar(d):
    banco.guardar("fila", "1" if d.get("ligada") else "0")
    if d.get("ligada"):
        estudio.tentar_ja()
    estudio.acordar_adianto.set()
    return {"ligada": estudio.ligada()}


def mover(d):
    """Troca de lugar com o vizinho de cima ou de baixo."""
    ls = banco.linhas("SELECT id FROM trabalhos WHERE status='na_fila' ORDER BY ordem,id")
    ids = [x["id"] for x in ls]
    if d.get("id") in ids:
        a = ids.index(d["id"])
        b = a + (-1 if d.get("cima") else 1)
        if 0 <= b < len(ids):
            ids[a], ids[b] = ids[b], ids[a]
    for n, i in enumerate(ids):
        banco.mudar("trabalhos", i, ordem=n + 1)
    return {"ok": True}


def parar(d):
    estudio.parar(d.get("id"))
    return {"ok": True}


def tentar(d):
    t = exigir("trabalhos", d.get("id"))
    if t["status"] != "erro":
        raise Erro("Este vídeo não está com erro.")
    banco.mudar("trabalhos", t["id"], status="na_fila", erro=None, etapa=None, detalhe=None)
    estudio.acordar.set()
    return {"ok": True}


def tirar(d):
    t = exigir("trabalhos", d.get("id"))
    if t["status"] == "editando":
        raise Erro("Este vídeo está sendo editado agora. Pare a edição primeiro.")
    estudio.largar(t["id"])
    if t["versao"] > 1:  # desistiu do ajuste: volta a ser o pronto de antes
        banco.mudar("trabalhos", t["id"], status="pronto", versao=t["versao"] - 1, ajuste=None, erro=None, etapa=None, detalhe=None)
        return {"ok": True}
    banco.rodar("DELETE FROM trabalhos WHERE id=?", t["id"])
    shutil.rmtree(estudio.trab(t["id"]), ignore_errors=True)
    return {"ok": True}


def ajuste(d):
    t = exigir("trabalhos", d.get("id"))
    if t["status"] != "pronto" or not txt(d, "texto", 2000):
        raise Erro("Escreva o que você quer mudar no vídeo.")
    if not estudio.trab(t["id"]).exists():
        raise Erro("O projeto deste vídeo não existe mais. Coloque o vídeo na fila de novo.")
    estudio.pedir_ajuste(t, txt(d, "texto", 2000), bool(d.get("lembrar")))
    return {"ok": True}


def abrir(d):
    """Mostra o arquivo pronto no Explorador do Windows."""
    if d.get("entregas"):
        estudio.entregas().mkdir(parents=True, exist_ok=True)
        os.startfile(estudio.entregas())
        return {"ok": True}
    t = exigir("trabalhos", d.get("id"))
    if not t["saida"] or not Path(t["saida"]).is_file():
        raise Erro("O arquivo não está mais na pasta de entregas.")
    subprocess.Popen(f'explorer /select,"{t["saida"]}"')
    return {"ok": True}


# ---------- Google Drive ----------
def drive_enviar(d):
    t = exigir("trabalhos", d.get("id"))
    if not drive.conectado():
        raise Erro("Conecte o Google Drive em Ajustes primeiro.")
    if t["status"] != "pronto":
        raise Erro("Este vídeo ainda não está pronto.")
    banco.mudar("trabalhos", t["id"], drive="esperando", drive_pct=0, drive_erro=None)
    estudio.acordar_envio.set()
    return {"ok": True}


def drive_link(d):
    """A pessoa clicou para copiar o link: só agora ele passa a abrir para quem tiver o endereço."""
    t = exigir("trabalhos", d.get("id"))
    if t["drive"] != "enviado":
        raise Erro("O vídeo ainda não terminou de subir para o Drive.")
    link = drive.liberar(t["drive_id"]) if not t["publico"] else t["drive_link"]
    banco.mudar("trabalhos", t["id"], publico=1, drive_link=link)
    c = exigir("clientes", t["cliente_id"])
    nome = c["nome"].split()[0]
    assina = banco.config("assinatura", "")
    m = f"Hey {nome}! Your new video is ready:\n{link}\n\nTake a look and let me know if you'd like any changes." if t["versao"] < 2 else f"Hey {nome}! The updated version is ready, same link:\n{link}\n\nLet me know what you think."
    return {"link": link, "mensagem": m + (f"\n\n{assina}" if assina else "")}


def drive_registro(d):
    if d.get("usar"):
        drive.usar_achado()
    elif d.get("caminho"):
        a = Path(txt(d, "caminho", 600))
        if a.suffix.lower() != ".json" or not a.is_file() or a.stat().st_size > 20000:
            raise Erro("Escolha o arquivo JSON que o Google baixou.")
        drive.guardar_cliente(a.read_text(encoding="utf-8-sig"))
    return {"ok": True}


def drive_conectar(_):
    webbrowser.open(drive.iniciar())  # sempre no navegador de verdade, na página do Google
    return {"ok": True}


def drive_sair(_):
    drive.sair()
    return {"ok": True}


def ajustes(d):
    if "modelo" in d:
        if d["modelo"] not in ("sonnet", "opus"):
            raise Erro("Opção inválida.")
        banco.guardar("modelo", d["modelo"])
    if "drive_auto" in d:
        banco.guardar("drive_auto", "1" if d["drive_auto"] else "0")
    if "assinatura" in d:
        banco.guardar("assinatura", txt(d, "assinatura", 80))
    if d.get("entregas"):
        if not Path(txt(d, "entregas", 500)).is_dir():
            raise Erro("Essa pasta não existe.")
        banco.guardar("entregas", str(Path(txt(d, "entregas", 500))))
    if "aviso_antes" in d:
        if d["aviso_antes"] not in ANTES:
            raise Erro("Opção inválida.")
        banco.guardar("aviso_antes", d["aviso_antes"])
    if "aviso_hora" in d:
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(d["aviso_hora"])):
            raise Erro("Escolha um horário válido.")
        banco.guardar("aviso_hora", d["aviso_hora"])
    if "com_windows" in d:
        com_windows(bool(d["com_windows"]))
    return {"ok": True}


# ---------- prospecção ----------
def prospectar(d):
    return {"id": garimpo.comecar(d)}


def parar_prospeccao(_):
    garimpo.quer_parar = True
    return {"ok": True}


def leads(_):
    return {"leads": banco.linhas("SELECT * FROM leads ORDER BY em DESC,nota DESC LIMIT 1000"), "hoje": garimpo.hoje(), "rodadas": [rodada(r) for r in banco.linhas("SELECT * FROM rodadas ORDER BY id DESC LIMIT 10")]}


def salvar_lead(d):
    l = exigir("leads", d.get("id"))
    if "status" in d:
        if d["status"] not in P.STATUS:
            raise Erro("Situação inválida.")
        banco.mudar("leads", l["id"], status=d["status"])
    if "dm" in d:
        banco.mudar("leads", l["id"], dm=txt(d, "dm", 800))
    return {"ok": True}


def virar_cliente(d):
    l = exigir("leads", d.get("id"))
    if not l["cliente_id"]:
        i = banco.inserir("clientes", nome=l["nome"] or l["perfil"], arroba=l["perfil"], fuso="America/New_York" if "Unidos" in (l["pais"] or "") else "", idioma="en", obs="", criado_em=time.time())
        banco.mudar("leads", l["id"], cliente_id=i, status="cliente")
        return {"cliente": i}
    return {"cliente": l["cliente_id"]}


def apagar_lead(d):
    l = exigir("leads", d.get("id"))
    banco.rodar("DELETE FROM leads WHERE id=?", l["id"])
    banco.rodar("INSERT OR REPLACE INTO vistos VALUES(?,?,?)", l["perfil"], "apagado por você", time.time())
    return {"ok": True}


def importar(d):
    a = Path(txt(d, "caminho", 600))
    if a.suffix.lower() != ".csv" or not a.is_file() or a.stat().st_size > 5_000_000:
        raise Erro("Escolha uma planilha em CSV.")
    b = a.read_bytes()
    try:
        texto = b.decode("utf-8-sig")
    except UnicodeDecodeError:  # o Excel em português salva assim
        texto = b.decode("cp1252", "replace")
    n = P.importar(banco, texto)
    return {"n": n}


def exportar(d):
    ls = banco.linhas("SELECT * FROM leads" + (" WHERE rodada_id=?" if d.get("rodada") else ""), *([d["rodada"]] if d.get("rodada") else []))
    if not ls:
        raise Erro("Ainda não há leads para salvar.")
    nome = f"Prospecção_dia_{datetime.now():%d-%m-%Y}"
    if d.get("onde") == "drive":
        link = drive.planilha(nome, P.planilha(ls))
        if d.get("rodada"):
            banco.mudar("rodadas", d["rodada"], planilha=link)
        return {"link": link}
    pasta = estudio.entregas() / "Prospecção"
    pasta.mkdir(parents=True, exist_ok=True)
    a, n = pasta / f"{nome}.csv", 2
    while a.exists():
        a, n = pasta / f"{nome}_{n}.csv", n + 1
    a.write_bytes(P.planilha(ls, ";"))  # o Excel em português separa as colunas por ponto e vírgula
    subprocess.Popen(f'explorer /select,"{a}"')
    return {"arquivo": a.name}


def instagram(d):
    if not nav.vivo():
        raise Erro("Isso só funciona dentro do aplicativo Vulto for Editors.")
    if garimpo.rodada:
        raise Erro("A prospecção está usando a janela do Instagram agora.")
    nav.fazer("painel", aberto=bool(d.get("aberto")), modo="login", limite=20)
    if d.get("aberto"):
        nav.ir("https://www.instagram.com/", 0)
    return {"ok": True}


# ---------- calendário de entregas ----------
def lembretes(_):
    return {"lembretes": banco.linhas("SELECT id,dia,texto,feito FROM lembretes ORDER BY dia,feito,id"), "aviso": aviso()}


def conferir(d):
    dia, texto = txt(d, "dia", 10), txt(d, "texto", 500)
    try:
        if datetime.strptime(dia, "%Y-%m-%d").strftime("%Y-%m-%d") != dia:
            raise ValueError
    except ValueError:
        raise Erro("Escolha um dia válido.") from None
    if not texto:
        raise Erro("Escreva o lembrete.")
    return {"dia": dia, "texto": texto}


def salvar_lembrete(d):
    if d.get("id"):
        l = exigir("lembretes", d["id"])
        if "feito" in d:
            banco.mudar("lembretes", l["id"], feito=int(bool(d["feito"])))
            return {"id": l["id"]}
        v = conferir(d)
        if v["dia"] != l["dia"]:  # adiou: o aviso vale de novo para a data nova
            v |= {"criado_em": time.time(), "avisado": 0}
        banco.mudar("lembretes", l["id"], **v)
        return {"id": l["id"]}
    chave = txt(d, "chave", 40) or None  # vem do celular: se a resposta se perdeu no caminho, repetir não duplica
    if chave and (l := banco.uma("SELECT id FROM lembretes WHERE chave=?", chave)):
        return {"id": l["id"]}
    return {"id": banco.inserir("lembretes", **conferir(d), criado_em=time.time(), chave=chave)}


def salvar_lembretes(d):
    """Vários de uma vez, vindos da voz. Confere todos antes, para não salvar pela metade."""
    vs = [conferir(x) for x in (d.get("itens") or [])[:40] if isinstance(x, dict)]
    if not vs:
        raise Erro("Não há nenhum lembrete para salvar.")
    return {"ids": [banco.inserir("lembretes", **v, criado_em=time.time()) for v in vs]}


def apagar_lembrete(d):
    l = exigir("lembretes", d.get("id"))
    banco.rodar("DELETE FROM lembretes WHERE id=?", l["id"])
    return {"ok": True}


def nomes():
    return [c["nome"] for c in banco.linhas("SELECT nome FROM clientes ORDER BY id DESC LIMIT 60")]


def voz_preparar(_):
    ouvinte.preparar()
    return {"ok": True}


def voz_ouvir(d):
    return {"texto": ouvinte.ouvir(str(d.get("som") or ""), [n.split()[0] for n in nomes()[:25]])}


def voz_entender(d):
    fala = txt(d, "texto", 4000)
    if not fala:
        raise Erro("Não ouvi nenhuma palavra.")
    try:
        return {"itens": voz.entender(fala, nomes()), "aviso": ""}
    except Erro as e:  # sem o Claude a fala não se perde: a pessoa só escolhe o dia
        return {"itens": [{"dia": None, "texto": fala[:500], "duvida": ""}], "aviso": f"{e} Guardei o que você falou, é só escolher o dia."}


# ---------- aviso antes da entrega ----------
ANTES = (0, 1, 2, 3, 7)  # dias antes; 0 é não avisar
APP = AQUI.parent / "Vulto for Editors.exe"
INICIAR = r"Software\Microsoft\Windows\CurrentVersion\Run"
testar_aviso = threading.Event()


def aviso():
    return {"antes": int(banco.config("aviso_antes", "1")), "hora": banco.config("aviso_hora", "09:00")}


def com_windows(liga=None):
    """Abrir junto com o Windows, escondido, para o aviso chegar sem a pessoa abrir o app."""
    if liga is not None and not APP.exists():
        raise Erro("Isso só funciona no aplicativo instalado.")
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, INICIAR, 0, winreg.KEY_READ | (winreg.KEY_WRITE if liga is not None else 0)) as k:
        try:
            tem = str(APP).lower() in winreg.QueryValueEx(k, "Vulto for Editors")[0].lower()
        except OSError:
            tem = False
        if liga:
            winreg.SetValueEx(k, "Vulto for Editors", 0, winreg.REG_SZ, f'"{APP}" --escondido')
        elif liga is False and tem:
            winreg.DeleteValue(k, "Vulto for Editors")
        return tem if liga is None else liga


def hora_de_avisar(l, antes, hora):
    """Dias antes, na hora escolhida. Se foi anotado depois disso, vale a próxima manhã, até a do próprio dia."""
    dia = datetime.strptime(f"{l['dia']} {hora}", "%Y-%m-%d %H:%M")
    return next((t for n in range(antes, -1, -1) if (t := dia - timedelta(days=n)).timestamp() > l["criado_em"]), None)


def avisos(_, agora=None):
    """A janela do Windows pergunta de tempos em tempos. Cada entrega é avisada uma vez."""
    if testar_aviso.is_set():
        testar_aviso.clear()
        return {"aviso": {"titulo": "Entrega amanhã", "texto": "Teste: é assim que o aviso aparece."}}
    a, agora = aviso(), agora or datetime.now()
    hoje = agora.date()
    ls = [l for l in banco.linhas("SELECT * FROM lembretes WHERE feito=0 AND avisado=0 AND dia>=? AND dia<=? ORDER BY dia,id", f"{hoje}", f"{hoje + timedelta(days=a['antes'])}") if a["antes"] and (t := hora_de_avisar(l, a["antes"], a["hora"])) and t <= agora]
    if not ls:
        return {"aviso": None}
    for l in ls:
        banco.mudar("lembretes", l["id"], avisado=1)

    def falta(l):
        n = (datetime.strptime(l["dia"], "%Y-%m-%d").date() - hoje).days
        return "hoje" if n == 0 else "amanhã" if n == 1 else f"em {n} dias"
    if len(ls) == 1:
        return {"aviso": {"titulo": f"Entrega {falta(ls[0])}", "texto": ls[0]["texto"][:200]}}
    linhas = [f"{falta(l).capitalize()}: {l['texto'][:70]}" for l in ls[:3]] + ([f"e mais {len(ls) - 3}"] if len(ls) > 3 else [])
    return {"aviso": {"titulo": f"{len(ls)} entregas chegando", "texto": "\n".join(linhas)}}


def aviso_teste(_):
    if not nav.vivo():
        raise Erro("O aviso só aparece com o aplicativo Vulto for Editors aberto.")
    testar_aviso.set()
    return {"ok": True}


# ---------- celular ----------
def ver_dispositivos(_=None):
    return aparelhos.ver()


def dispositivo_novo(_):
    aparelhos.novo()
    return aparelhos.ver()


def dispositivo_liberar(_):
    aparelhos.firewall(pedir=True)
    return aparelhos.ver()


def dispositivo_cancelar(_):
    aparelhos.cancelar()
    return aparelhos.ver()


def dispositivo_responder(d):
    aparelhos.responder(bool(d.get("aceitar")), txt(d, "numero", 6))
    return aparelhos.ver()


def dispositivo_tirar(d):
    aparelhos.tirar(exigir("aparelhos", d.get("id"))["id"])
    return aparelhos.ver()


def cel_resumo(_):
    """Tudo que o celular mostra, sem nenhum caminho de pasta deste PC."""
    f = fila({})
    for t in f["itens"]:
        t.pop("saida")
        t.pop("drive_link")
    return {"pc": socket.gethostname(), "enderecos": D.enderecos(), "ligada": f["ligada"], "volta": f["volta"], "espera": f["espera"], "agora": f["agora"], "itens": f["itens"], **lembretes({}),
            "clientes": banco.linhas("SELECT c.id,c.nome,c.arroba,(SELECT COUNT(*) FROM moldes WHERE cliente_id=c.id AND pronto=1) moldes FROM clientes c ORDER BY COALESCE((SELECT MAX(criado_em) FROM trabalhos WHERE cliente_id=c.id),c.criado_em) DESC")}


def cel_cliente(d):
    r = ver_cliente(d)
    return {"id": r["cliente"]["id"], "pasta": Path(r["cliente"]["pasta"]).name if r["cliente"]["pasta"] else None, "aviso": r["aviso"], "videos": r["videos"],
            "moldes": [{k: m[k] for k in ("id", "nome", "duracao", "pronto", "erro", "usos")} for m in r["moldes"]]}


def receber_video(cliente, nome, tam, fluxo):
    """Um vídeo cru que veio do celular entra na pasta do cliente, sem gravar por cima de nada."""
    c = exigir("clientes", cliente)
    nome = Path(nome.replace("\\", "/")).name
    fim = Path(nome).suffix.lower()
    if fim not in VIDEOS:
        raise Erro("Escolha um arquivo de vídeo.")
    if not c["pasta"] or not Path(c["pasta"]).is_dir():
        p = estudio.entregas() / nome_limpo(c["nome"]) / "Vídeos crus"
        p.mkdir(parents=True, exist_ok=True)
        banco.mudar("clientes", c["id"], pasta=str(p))
        c["pasta"] = str(p)
    p = Path(c["pasta"])
    if not 0 < tam < shutil.disk_usage(p).free - 2_000_000_000:
        raise Erro("Não há espaço suficiente no PC para este vídeo.")
    parte = p / f"{secrets.token_hex(6)}.recebendo"
    try:
        with claude.acordado(), open(parte, "xb") as f:
            while tam > 0:
                b = fluxo.read(min(1 << 18, tam))
                if not b:
                    raise Erro("O envio parou no meio. Tente de novo.")
                f.write(b)
                tam -= len(b)
        a, n = p / f"{nome_limpo(Path(nome).stem, 100)}{fim}", 2
        while a.exists():
            a, n = p / f"{nome_limpo(Path(nome).stem, 100)} ({n}){fim}", n + 1
        parte.rename(a)
    finally:
        parte.unlink(missing_ok=True)
    return {"chave": next((v["chave"] for v in estudio.listar(str(p), c["id"]) if v["nome"] == a.name), None), "nome": a.name}


# ---------- conversa com a janela do Windows ----------
def nav_proximo(_):
    return {"pedido": nav.proximo()}


def nav_resposta(d):
    nav.responder(d.get("id"), bool(d.get("ok")), d.get("valor"))
    return {"ok": True}


def desligar(_):
    estudio.fechar()
    threading.Thread(target=ouvinte.fechar, daemon=True).start()  # pode estar no meio de uma fala: não espera
    threading.Timer(.3, os._exit, [0]).start()  # a fila está gravada e continua na próxima vez
    return {"ok": True}


GET = {"/api/estado": estado, "/api/fila": fila, "/api/leads": leads, "/api/lembretes": lembretes, "/api/dispositivos": ver_dispositivos, "/api/nav-proximo": nav_proximo}
POST = {"/api/" + n: f for n, f in {"cliente": ver_cliente, "salvar-cliente": salvar_cliente, "apagar-cliente": apagar_cliente, "escolher": escolher, "pasta": pasta, "salvar-molde": salvar_molde, "apagar-molde": apagar_molde, "recomecar-molde": recomecar_molde, "editar": editar, "ligar": ligar,
                                     "mover": mover, "parar": parar, "tentar": tentar, "tirar": tirar, "ajuste": ajuste, "abrir": abrir, "drive-enviar": drive_enviar, "drive-link": drive_link, "drive-registro": drive_registro, "drive-conectar": drive_conectar, "drive-sair": drive_sair, "ajustes": ajustes,
                                     "prospectar": prospectar, "parar-prospeccao": parar_prospeccao, "lead": salvar_lead, "lead-cliente": virar_cliente, "apagar-lead": apagar_lead, "importar": importar, "exportar": exportar, "instagram": instagram, "lembrete": salvar_lembrete, "apagar-lembrete": apagar_lembrete, "lembretes-varios": salvar_lembretes, "voz-preparar": voz_preparar, "voz-ouvir": voz_ouvir, "voz-entender": voz_entender, "avisos": avisos, "aviso-teste": aviso_teste, "dispositivo-novo": dispositivo_novo, "dispositivo-liberar": dispositivo_liberar, "dispositivo-cancelar": dispositivo_cancelar, "dispositivo-responder": dispositivo_responder, "dispositivo-tirar": dispositivo_tirar, "nav-resposta": nav_resposta, "desligar": desligar}.items()}
# o que o celular pode fazer: acompanhar, comandar a fila e cuidar das entregas. Ajustes, pastas, logins e prospecção ficam só no PC
CELULAR = {"/api/" + n: f for n, f in {"resumo": cel_resumo, "cliente": cel_cliente, "editar": editar, "ligar": ligar, "mover": mover, "parar": parar, "tentar": tentar, "tirar": tirar, "ajuste": ajuste, "lembrete": salvar_lembrete, "apagar-lembrete": apagar_lembrete}.items()}
TIPO = {".mp4": "video/mp4", ".jpg": "image/jpeg"}


class Pedido(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def responder(self, cod, corpo, tipo="application/json"):
        b = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(cod)
        for k, v in {"Content-Type": f"{tipo}; charset=utf-8", "Content-Length": len(b), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer",
                     "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"}.items():
            self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(b)

    def daqui(self):
        """Barra outros sites que tentem conversar com o app pelo navegador."""
        casas = {f"127.0.0.1:{PORTA}", f"localhost:{PORTA}"}
        origem = self.headers.get("Origin")
        return self.headers.get("Host") in casas and (not origem or origem in {f"http://{c}" for c in casas}) and self.headers.get("Sec-Fetch-Site") in (None, "same-origin", "none")

    def autorizado(self):
        return secrets.compare_digest(self.headers.get("X-Vulto") or "", SEGREDO)

    def executar(self, func, d):
        try:
            self.responder(200, func(d))
        except Erro as e:
            self.responder(400, {"erro": str(e)})
        except ConnectionError:
            pass
        except Exception as e:
            print("Erro interno:", type(e).__name__, e, file=sys.stderr, flush=True)
            self.responder(500, {"erro": "Algo deu errado dentro do app. O arquivo editors.log mostra o detalhe."})

    def oauth(self):
        """Volta do login no Google. O código "state" prova que o pedido saiu daqui."""
        try:
            drive.concluir(dict(parse_qsl(self.path.partition("?")[2])))
            t, x = "Google Drive conectado", "Pode fechar esta aba e voltar para o Vulto for Editors."
            estudio.acordar_envio.set()
        except Erro as e:
            t, x = "Não conectou", str(e)
        self.responder(200, f'<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><title>Vulto for Editors</title><link rel="stylesheet" href="/app.css"><main><h1>{t}</h1><p>{html.escape(x)}</p></main></html>'.encode(), "text/html")

    def achar(self, rota):
        """Só nomes conhecidos, nunca um caminho livre."""
        if m := re.fullmatch(r"/arquivo/molde/(\d{1,9})/(capa\.jpg|previa\.mp4)", rota):
            return estudio.molde(m[1]) / m[2]
        if m := re.fullmatch(r"/arquivo/mini/([0-9a-f]{24})\.jpg", rota):
            return estudio.mini(m[1])
        if m := re.fullmatch(r"/arquivo/capa/(\d{1,9})\.jpg", rota):
            return estudio.trab(m[1]) / "capa.jpg"
        if m := re.fullmatch(r"/arquivo/(pronto|antes)/(\d{1,9})\.mp4", rota):
            t = banco.uma("SELECT saida,saida_antes FROM trabalhos WHERE id=?", int(m[2]))
            c = t and t["saida" if m[1] == "pronto" else "saida_antes"]
            return Path(c) if c else None

    def arquivo(self, rota):
        a = self.achar(rota)
        if not a or not a.is_file():
            return self.responder(404, {"erro": "Arquivo não encontrado."})
        total = a.stat().st_size
        ini, fim, cod = 0, total - 1, 200
        r = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        if r and (r[1] or r[2]):  # o navegador pede pedaços para poder avançar o vídeo
            ini = int(r[1]) if r[1] else max(0, total - int(r[2]))
            fim = min(fim, int(r[2])) if r[1] and r[2] else fim
            cod = 206
            if ini > fim:
                self.send_response(416)
                self.send_header("Content-Range", f"bytes */{total}")
                self.send_header("Content-Length", "0")
                return self.end_headers()
        self.send_response(cod)
        for k, v in {"Content-Type": TIPO[a.suffix], "Content-Length": fim - ini + 1, "Accept-Ranges": "bytes", "Cache-Control": "no-cache", "Cross-Origin-Resource-Policy": "same-origin", **({"Content-Range": f"bytes {ini}-{fim}/{total}"} if cod == 206 else {})}.items():
            self.send_header(k, str(v))
        self.end_headers()
        try:
            with open(a, "rb") as f:
                f.seek(ini)
                resta = fim - ini + 1
                while resta > 0 and (b := f.read(min(1 << 18, resta))):
                    self.wfile.write(b)
                    resta -= len(b)
        except ConnectionError:
            pass

    def do_GET(self):
        rota = self.path.split("?")[0]
        if rota == "/oauth" and self.headers.get("Host") == f"127.0.0.1:{PORTA}":  # o Google redireciona de outro site para cá
            return self.oauth()
        if not self.daqui():
            return self.responder(403, {"erro": "Acesso negado."})
        if rota == "/":
            return self.responder(200, (AQUI / "web/index.html").read_text(encoding="utf-8").replace("__SENHA__", SEGREDO).encode(), "text/html")
        if rota in PAGINAS:
            nome, tipo = PAGINAS[rota]
            return self.responder(200, (AQUI / "web" / nome).read_bytes(), tipo)
        if rota.startswith("/arquivo/"):
            return self.arquivo(rota)
        if rota in GET:
            return self.executar(GET[rota], {}) if self.autorizado() else self.responder(403, {"erro": "Acesso negado."})
        self.responder(404, {"erro": "Não encontrado."})

    def do_POST(self):
        tam = max(0, int(self.headers.get("Content-Length") or 0))
        if not self.daqui() or not self.autorizado() or self.headers.get_content_type() != "application/json" or tam > {"/api/nav-resposta": 12_000_000, "/api/voz-ouvir": 3_000_000}.get(self.path, 60000):
            return self.responder(403, {"erro": "Acesso negado."})
        try:
            d = json.loads(self.rfile.read(tam))
        except ValueError:
            d = None
        if self.path not in POST or not isinstance(d, dict):
            return self.responder(404, {"erro": "Não encontrado."})
        self.executar(POST[self.path], d)


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False  # no Windows, True deixaria abrir dois ao mesmo tempo
    daemon_threads = True


class Corpo:
    """Lê o que foi enviado sabendo quanto falta."""

    def __init__(self, fluxo, falta):
        self.fluxo, self.falta = fluxo, falta

    def read(self, n):
        b = self.fluxo.read(min(n, self.falta))
        self.falta -= len(b)
        return b

    def esvaziar(self):
        """Fechar com pedido por ler cortaria a resposta no caminho. Só vale para restos pequenos."""
        if self.falta < 1 << 17:
            self.read(self.falta)


class PedidoCelular(Pedido):
    """Porta separada, cifrada, que só entende os pedidos do celular."""
    timeout = 60

    def aparelho(self):
        return aparelhos.quem(self.headers.get("X-Vulto-Aparelho") or "")

    def do_GET(self):
        rota = self.path.split("?")[0]
        if rota == "/oi":
            return self.responder(200, {"vulto": 1, "aceita": time.time() < aparelhos.ate})
        if not self.aparelho():
            return self.responder(401, {"erro": "Este celular não está mais conectado ao PC."})
        if rota.startswith("/arquivo/"):
            return self.arquivo(rota)
        self.responder(404, {"erro": "Não encontrado."})

    def do_POST(self):
        rota, _, busca = self.path.partition("?")
        tam = int(self.headers.get("Content-Length") or 0)
        parear = {"/parear/pedir": lambda d: aparelhos.pedir(txt(d, "nome", 60), txt(d, "compromisso", 64)), "/parear/mostrar": lambda d: aparelhos.mostrar(txt(d, "id", 40), txt(d, "segredo", 80)), "/parear/espera": lambda d: aparelhos.espera(txt(d, "id", 40), txt(d, "segredo", 80))}.get(rota)
        quem, corpo = None if parear else self.aparelho(), Corpo(self.rfile, max(0, tam))
        if not parear and not quem:
            corpo.esvaziar()
            return self.responder(401, {"erro": "Este celular não está mais conectado ao PC."})
        if quem and rota == "/enviar":
            q = dict(parse_qsl(busca))

            def receber(_):
                try:
                    return receber_video(int(q.get("cliente") or 0), q.get("nome") or "", tam, corpo)
                except Erro:
                    corpo.esvaziar()
                    raise
            return self.executar(receber, {})
        if tam > 60000:
            return self.responder(403, {"erro": "Acesso negado."})
        try:
            d = json.loads(corpo.read(tam) or b"{}")
        except ValueError:
            d = None
        if quem and rota == "/api/sair":
            aparelhos.tirar(quem["id"], avisar=False)
            return self.responder(200, {"ok": True})
        f = parear or CELULAR.get(rota)
        if not f or not isinstance(d, dict):
            return self.responder(404, {"erro": "Não encontrado."})
        self.executar(f, d)


class ServidorCelular(Servidor):
    def __init__(self, contexto):
        super().__init__(("127.0.0.1", D.DENTRO), PedidoCelular)
        self.contexto = contexto

    def finish_request(self, s, de):  # já na linha própria: um aperto de mão lento não segura os outros
        s.settimeout(30)
        with self.contexto.wrap_socket(s, server_side=True) as c:
            self.RequestHandlerClass(c, de, self)

    def handle_error(self, *_):
        if not isinstance(sys.exc_info()[1], OSError):  # quedas de conexão são normais no celular
            super().handle_error(*_)


aparelhos = D.Dispositivos(banco, DADOS, ServidorCelular)


def main():
    if "--registro" in sys.argv:
        sys.stdout = sys.stderr = open(DADOS / "editors.log", "a", encoding="utf-8", buffering=1)
    url, abrir_nav = f"http://127.0.0.1:{PORTA}/", "--sem-navegador" not in sys.argv
    try:
        s = Servidor(("127.0.0.1", PORTA), Pedido)
    except OSError:
        try:
            with urllib.request.urlopen(urllib.request.Request(url + "api/estado", headers={"X-Vulto": SEGREDO}), timeout=5):
                sys.exit("O Vulto for Editors já estava aberto.")
        except OSError:
            sys.exit(f"A porta {PORTA} está ocupada por outro programa. Feche-o e tente de novo.")
    print(f"{datetime.now():%d/%m %H:%M} aberto em {url}", flush=True)
    estudio.retomar()
    garimpo.retomar()
    for f in (estudio.trabalhar, estudio.enviador, estudio.adiantar, estudio.faxina):
        threading.Thread(target=f, daemon=True).start()
    try:
        aparelhos.acertar()
    except Erro as e:  # sem o celular, o resto do app funciona igual
        print("Celular:", e, flush=True)
    if abrir_nav:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
