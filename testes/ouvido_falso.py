"""Finge ser o reconhecimento de fala: a "gravação" já é o texto. Um som de verdade vira uma frase pronta."""
import base64, json, sys
for linha in sys.stdin:
    b = base64.b64decode(json.loads(linha)["som"])
    try: t = b.decode()
    except UnicodeDecodeError: t = "Sexta entrego dois vídeos do Joey, dia 5 de janeiro o reels da Dana e tem a capa do Luke, sem dia ainda."
    print(json.dumps({"erro": "ruim"} if t == "ESTRAGADO" else {"texto": t}), flush=True)
