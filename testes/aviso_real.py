"""Aviso de verdade no aplicativo compilado: uma entrega para amanhã, com dados de teste, vira notificação do Windows. Uso: aviso_real.py PASTA EXE"""
import os, shutil, sqlite3, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path

from api import Api

dados, exe = Path(sys.argv[1]).resolve() / "dados-aviso", str(Path(sys.argv[2]).resolve())
shutil.rmtree(dados, ignore_errors=True)
amb = {**os.environ, "VULTO_ED_DADOS": str(dados), "VULTO_ED_PORTA": "8797", "VULTO_ED_CLAUDE": str(Path(__file__).with_name("claude_falso.py"))}
subprocess.Popen([exe, "--escondido"], env=amb)
for _ in range(100):
    try:
        a = Api(8797, dados)
        a("fila")
        break
    except (OSError, ValueError):
        time.sleep(.3)
a("ajustes", {"aviso_hora": "00:00"})
a("lembrete", {"dia": f"{datetime.now() + timedelta(days=1):%Y-%m-%d}", "texto": "TESTE do aviso, pode fechar"})
with sqlite3.connect(dados / "editors.db") as c:
    c.execute("UPDATE lembretes SET criado_em=criado_em-500000")
time.sleep(9)
print("avisado:", sqlite3.connect(dados / "editors.db").execute("SELECT avisado FROM lembretes").fetchone()[0], flush=True)
subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(Path(__file__).with_name("avisos.ps1"))])
subprocess.run([exe, "--sair"], env=amb)
