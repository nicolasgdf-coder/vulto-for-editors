"""Mostra as telas do celular no navegador, com um PC de mentira. Uso: celular_tela.py PASTA_WEB [porta] [pasta de capas]"""
import http.server, json, sys, time
from pathlib import Path

WEB, CAPAS = Path(sys.argv[1]), Path(sys.argv[3]) if len(sys.argv) > 3 else None
agora = time.time()
t = lambda i, nome, status, **k: {"id": i, "nome": nome, "cliente": "Joey Exemplo", "molde": "Talking head", "status": status, "duracao": 42, "versao": 1, "ajuste": None, "etapa": None, "detalhe": None, "erro": None, "tem_antes": True, "existe": True, "pronto_em": agora - 7200 * i, "iniciado_em": agora - 300, "resumo": {"resumo": "Tirei as pausas e coloquei legenda.", "conferir": ["O nome da marca aos 4 s"]}, **k}
DADOS = {"pc": "MEU-PC", "ligada": True, "volta": 0, "espera": None, "agora": agora, "clientes": [{"id": 1, "nome": "Joey Exemplo", "moldes": 2}, {"id": 2, "nome": "Dana Exemplo", "moldes": 0}],
         "lembretes": [{"id": 1, "chave": None, "dia": time.strftime("%Y-%m-%d"), "texto": "Entregar 2 vídeos do Joey", "feito": 0}],
         "itens": [t(5, "IMG_4021", "editando", etapa="render", pct=40, detalhe="Gerando o vídeo, 40%"), t(6, "IMG_4022", "na_fila"), t(7, "IMG_4023", "na_fila", versao=2, ajuste="legenda mais embaixo"), t(8, "IMG_4024", "erro", erro="O vídeo original não está mais na pasta."), t(1, "IMG_4030", "pronto"), t(2, "IMG_4031", "pronto"), t(3, "IMG_4032", "pronto")]}
CLIENTE = {"id": 1, "pasta": "Brutos do Joey", "aviso": None, "moldes": [{"id": 1, "nome": "Talking head rápido", "pronto": 1, "erro": None}, {"id": 2, "nome": "Calmo com legenda", "pronto": 1, "erro": None}], "videos": [{"chave": str(n), "nome": f"IMG_50{n}.mp4", "em": agora - 4000 * n, "situacao": "pronto" if n == 12 else None} for n in range(10, 14)]}
PONTE = """<script>const D0=%s,C0=%s;let ligado=!location.search.includes('novo');window.PC={conectado:()=>ligado,filme:()=>'',esquecer(){ligado=false},insistir(){},ler:k=>localStorage[k]||'null',guardar(k,v){localStorage[k]=v},pararEnvio(){},
pedir(id,rota){window.pedidos=(window.pedidos||[]).concat(rota);const fora=location.search.includes('fora');if(window.sobe)D0.itens[0].pct=Math.min(100,D0.itens[0].pct+7);setTimeout(()=>deVolta(id,fora?0:200,fora?'O PC está desligado.':JSON.stringify(rota==='resumo'?D0:rota==='cliente'?C0:{id:99,n:1})),60)},
procurar(id){setTimeout(()=>deVolta(id,200,'{"achados":[]}'),300)},parear(){},esperar(){},enviar(id){setTimeout(()=>andou('IMG_1.mp4',35,1,2),100);setTimeout(()=>deVolta(id,200,'{"chaves":["10"],"aviso":""}'),2500)}}</script>""" % (json.dumps(DADOS), json.dumps(CLIENTE))


class T(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        c = self.path.split("?")[0]
        if c.startswith("/arquivo/"):
            fs = sorted(CAPAS.glob("*.jpg")) if CAPAS else []
            b, tipo = (fs[sum(map(ord, c)) % len(fs)].read_bytes(), "image/jpeg") if fs else (b"", "")
        else:
            a = WEB / (c.strip("/") or "index.html")
            b, tipo = a.read_bytes() if a.is_file() else b"", {"html": "text/html", "css": "text/css"}.get(a.suffix[1:], "text/javascript")
            if a.name == "index.html":
                b = b.replace(b'<script src="/app.js">', PONTE.encode() + b'<script src="/app.js">')
        self.send_response(200 if b else 404)
        self.send_header("Content-Type", tipo + ("; charset=utf-8" if tipo.startswith("text") else ""))
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2]) if len(sys.argv) > 2 else 8797), T).serve_forever()
