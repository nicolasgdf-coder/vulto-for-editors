"""Uma edição de verdade, com o Claude de verdade, direto pelo motor do app. Uso: real.py MOLDE.mp4 PASTA/BRUTO.mp4"""
import sys, time, threading
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import servidor as s
s.estudio.retomar()  # como o app faz ao abrir: cria o comando vulto
for f in (s.estudio.trabalhar, s.estudio.adiantar): threading.Thread(target=f, daemon=True).start()
b = s.banco
c = b.uma("SELECT id FROM clientes WHERE nome='Cliente de teste'")
c = c["id"] if c else s.salvar_cliente({"nome": "Cliente de teste", "arroba": "exemplo", "fuso": "America/New_York", "idioma": "en", "obs": ""})["id"]
ref, bruto = sys.argv[1], Path(sys.argv[2])
pasta = str(bruto.parent)
m = b.uma("SELECT id FROM moldes WHERE cliente_id=?", c)
m = m["id"] if m else s.salvar_molde({"cliente": c, "nome": "Talking head rápido", "notas": "", "arquivo": ref})["id"]
while not b.uma("SELECT pronto FROM moldes WHERE id=?", m)["pronto"]: time.sleep(1)
v = [x for x in s.pasta({"id": c, "pasta": pasta})["videos"] if x["nome"] == bruto.name][0]
s.editar({"cliente": c, "molde": m, "videos": [v["chave"]], "obs": "", "antes": True})
t0, antes = time.time(), None
while True:
    t = b.uma("SELECT status,etapa,detalhe,erro,saida FROM trabalhos ORDER BY id DESC LIMIT 1")
    if t != antes: print(f"{(time.time()-t0)/60:5.1f} min", t, flush=True); antes = t
    if t["status"] in ("pronto", "erro"): break
    time.sleep(2)
