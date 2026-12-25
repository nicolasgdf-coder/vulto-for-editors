"""Liga o app inteiro com dados de mentira, para olhar as telas. Uso: ligar.py PASTA [porta]"""
import os
import runpy
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent)]
import google_falso  # noqa: E402

os.environ.update(VULTO_ED_DADOS=sys.argv[1], VULTO_ED_PORTA=sys.argv[2] if len(sys.argv) > 2 else "8791", VULTO_ED_CLAUDE=str(AQUI / "claude_falso.py"), VULTO_ED_SEM_FIREWALL="1", VULTO_ED_PORTA_CEL=os.environ.get("VULTO_ED_PORTA_CEL", "8795"), VULTO_ED_OUVIDO=str(AQUI / "ouvido_falso.py"), VULTO_ED_GOOGLE=google_falso.ligar(), FALSO_PASSO=os.environ.get("FALSO_PASSO", "9"))
sys.argv = ["servidor.py", "--sem-navegador"]
runpy.run_path(str(AQUI.parent / "servidor.py"), run_name="__main__")
