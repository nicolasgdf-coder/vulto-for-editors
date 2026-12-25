"""Finge ser o Claude Code nos testes: não usa internet nem o plano. O texto do pedido escolhe o que acontece."""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stdin.reconfigure(encoding="utf-8")
args = sys.argv[1:]
msg = json.loads(sys.stdin.readline())["message"]["content"]
texto = msg[-1]["text"]
imagens = sum(x["type"] == "image" for x in msg)
sessao = args[args.index("--resume") + 1] if "--resume" in args else f"sessao-{os.getpid()}"
PASSO = float(os.environ.get("FALSO_PASSO", ".6"))


def sai(d):
    print(json.dumps(d, ensure_ascii=False), flush=True)


def fim(t, erro=False):
    sai({"type": "result", "subtype": "success", "is_error": erro, "result": t, "session_id": sessao})
    sys.exit(1 if erro else 0)


sai({"type": "system", "subtype": "init", "session_id": sessao})
if args[args.index("--tools") + 1] == "":
    if '"termos"' in texto:
        fim('{"termos": ["reformer pilates teacher", "mat pilates coach"]}')
    if '"lembretes"' in texto:
        if "SEM-CLAUDE" in texto:
            fim("Internal error", True)
        d1, d2 = re.findall(r"sexta=(\S+)", texto)[1], re.findall(r"terça=(\S+)", texto)[1]
        fim("Aqui está:\n" + json.dumps({"lembretes": [] if "nada" in texto.split("<dados>")[-1] else [{"dia": d1, "texto": "Entregar 2 vídeos do Joey", "duvida": "Entendi sexta da semana que vem."}, {"dia": d2, "texto": "Entregar o reels da Dana", "duvida": ""}, {"dia": "sem dia", "texto": "Entregar a capa do Luke"}, {"dia": d1, "texto": " "}]}, ensure_ascii=False))
    dados = json.loads(re.search(r"<dados>(.*)</dados>", texto, re.S)[1])
    notas = [(3, 3, 2, 1), (2, 2, 1, 1), (3, 2, 2, 2), (1, 1, 1, 1)]
    ps = []
    for x in dados:
        e, t, f, a = notas[x["n"] % 4]
        ps.append({"n": x["n"], "fora": "página que reposta outros" if "repost" in x["header"].lower() else "", "edicao": e, "ticket": t, "fala": f, "alcance": a, "motivo": "Fala bem para a câmera, mas os Reels saem sem legenda nem corte.", "sinal": "Conta situada nos Estados Unidos", "nicho": "Pilates",
                   "nome": x["perfil"].split(".")[0].title(), "dm": f"Hey {x['perfil'].split('.')[0].title()}! Loved your tip about posture. Do you edit your videos yourself?"})
    fim(json.dumps({"perfis": ps}, ensure_ascii=False))

assert "bypassPermissions" not in " ".join(args) and args[args.index("--permission-mode") + 1] == "auto"
pedido = Path("PEDIDO.md").read_text(encoding="utf-8")
tudo = texto + pedido
with open("sessoes.txt", "a", encoding="utf-8") as f:
    f.write(f"{sessao} {'continuou' if '--resume' in args else 'nova'} {'AJUSTE' if 'pediu este ajuste' in texto else 'normal'}\n")
if "TESTE-LIMITE" in tudo and not Path("ja-limitou").exists():
    Path("ja-limitou").touch()
    sai({"type": "rate_limit_event", "rate_limit_info": {"status": "rejected", "resetsAt": time.time() - 28}})
    fim("You've hit your limit", True)
if "TESTE-ERRO" in tudo and not Path("ja-errou").exists():
    Path("ja-errou").touch()
    fim("Internal error", True)
if "TESTE-REDE" in tudo and not Path("ja-caiu").exists():
    Path("ja-caiu").touch()
    fim("API Error: Connection error.", True)
if "--resume" in args and "TESTE-SUMIU" in tudo:
    fim("No conversation found with session ID: x", True)
if "TESTE-VAZIO" in tudo:
    fim("não consegui renderizar")
for e, t in (("referencia", "olhando o ritmo e a legenda do molde"), ("cortes", "tirando pausas e repetições"), ("motions", "montando legendas e telas"), ("render", "gerando o vídeo"), ("conferir", "olhando quadro por quadro")):
    sai({"type": "assistant", "message": {"content": [{"type": "text", "text": f"Vamos lá.\nETAPA: {e} - {t}"}]}})
    time.sleep(PASSO)
bruto = next(Path().glob("bruto.*"))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(bruto), "-t", "3", "-vf", "eq=contrast=1.15:saturation=1.3", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "final.mp4"], check=True)
if "antes.mp4" in pedido:
    Path("cortes.json").write_text('{"manter": [[0, 1], [1.5, 3]]}')
Path("projeto").mkdir(exist_ok=True)
Path("projeto/build.py").write_text("# projeto de teste", encoding="utf-8")
Path("resumo.json").write_text(json.dumps({"resumo": "Tirei as pausas, coloquei legenda palavra por palavra no estilo do molde e três telas sobre o assunto.", "conferir": ["O nome da marca aos 4 s", "Se o zoom dos 9 s ficou do seu gosto"]}, ensure_ascii=False), encoding="utf-8")
fim("Pronto.")
