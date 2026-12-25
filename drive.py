"""Google Drive pelo caminho oficial (OAuth para programas de computador). A senha é digitada só no site do Google.

Permissão pedida: drive.file. O app só enxerga e mexe nos arquivos que ele mesmo criou."""
import base64
import hashlib
import json
import mimetypes
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import winreg
from pathlib import Path

from claude import Erro

TESTE = os.environ.get("VULTO_ED_GOOGLE")  # endereço falso, só nos testes
ENTRAR = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN = f"{TESTE}/token" if TESTE else "https://oauth2.googleapis.com/token"
REVOGAR = f"{TESTE}/revoke" if TESTE else "https://oauth2.googleapis.com/revoke"
API = f"{TESTE}/drive/v3" if TESTE else "https://www.googleapis.com/drive/v3"
SUBIR = f"{TESTE}/upload/drive/v3" if TESTE else "https://www.googleapis.com/upload/drive/v3"
ESCOPO = "https://www.googleapis.com/auth/drive.file"
PASTA = "application/vnd.google-apps.folder"
PEDACO = 8 * 1024 * 1024
RAIZ = "Vulto for Editors"


class Desconectado(Erro):
    pass


class SemRede(Erro):
    """A internet caiu: vale tentar de novo sozinho."""


def http(metodo, url, corpo=None, cab=None, limite=60):
    req = urllib.request.Request(url, corpo, cab or {}, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=limite) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def lido(b):
    try:
        d = json.loads(b or b"{}")
        return d if isinstance(d, dict) else {}
    except ValueError:
        return {}


def motivo(b):
    e = lido(b).get("error", {})
    if isinstance(e, str):
        return e
    nomes = [x.get("reason") for x in e.get("errors", []) + e.get("details", []) if isinstance(x, dict) and x.get("reason")]
    return nomes[0] if nomes else e.get("status", "")


def recusa(cod, b):
    m = motivo(b)
    if m in ("accessNotConfigured", "SERVICE_DISABLED"):
        return Erro("Falta ativar o Google Drive no seu registro do Google. Em Ajustes, faça o passo 2. Se acabou de ativar, espere uns minutos.")
    if m in ("storageQuotaExceeded",):
        return Erro("Seu Google Drive está cheio. Libere espaço e tente de novo.")
    return Erro(f"O Google Drive recusou o pedido (código {cod}{': ' + m if m else ''}).")


def downloads():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            return Path(os.path.expandvars(winreg.QueryValueEx(k, "{374DE290-123F-4565-9164-39C4925E467B}")[0]))
    except OSError:
        return Path.home() / "Downloads"


class Drive:
    def __init__(self, banco, cofre, volta):
        self.banco, self.cofre, self.volta = banco, cofre, volta
        self.pedidos, self.curto, self.vez = {}, (None, 0), threading.Lock()

    # ---------- registro do aplicativo ----------
    def cliente(self):
        return json.loads(self.cofre.ler("cliente") or "null")

    def achado(self):
        """Arquivo que o Google baixou (o mesmo do Vulto serve). Só olha o nome; só lê quando a pessoa clica em usar."""
        ls = []
        for a in downloads().glob("client_secret*.json"):
            try:
                if a.stat().st_size < 20000:
                    ls.append((max(a.stat().st_mtime, a.stat().st_ctime), a))
            except OSError:
                pass
        return max(ls) if ls else None

    def usar_achado(self):
        a = self.achado()
        if not a:
            raise Erro("Não achei o arquivo do Google na pasta Downloads. Baixe de novo ou escolha o arquivo.")
        self.guardar_cliente(a[1].read_text(encoding="utf-8-sig"))

    def guardar_cliente(self, texto):
        try:
            d = json.loads(texto)
            if "web" in d:
                raise Erro('Esse arquivo é do tipo "Aplicativo da Web". Crie outro do tipo "App para computador".')
            d = d.get("installed") or d
            cid, seg, projeto = str(d.get("client_id") or ""), str(d.get("client_secret") or ""), str(d.get("project_id") or "")
        except (ValueError, AttributeError):
            cid = seg = projeto = ""
        if not re.fullmatch(r"[\w-]+\.apps\.googleusercontent\.com", cid) or not re.fullmatch(r"[\w-]{0,120}", seg):
            raise Erro("Não reconheci esse arquivo. Use o JSON que o Google baixou, sem mudar nada nele.")
        self.cofre.guardar("cliente", json.dumps({"id": cid, "segredo": seg, "projeto": projeto if re.fullmatch(r"[\w:.-]{1,80}", projeto) else ""}))

    def ativar(self):
        c = self.cliente()
        return c and "https://console.cloud.google.com/flows/enableapi?" + urllib.parse.urlencode({"apiid": "drive.googleapis.com", "project": c.get("projeto") or c["id"].split("-")[0]})

    # ---------- entrar e sair ----------
    def conectado(self):
        return self.cofre.tem("drive")

    def iniciar(self):
        c = self.cliente()
        if not c:
            raise Erro("Antes, registre o app no Google (passo 1).")
        estado, prova = secrets.token_urlsafe(24), secrets.token_urlsafe(64)
        self.pedidos = {estado: (prova, time.time() + 900)}
        desafio = base64.urlsafe_b64encode(hashlib.sha256(prova.encode()).digest()).rstrip(b"=").decode()
        return ENTRAR + "?" + urllib.parse.urlencode({"client_id": c["id"], "redirect_uri": self.volta, "response_type": "code", "scope": ESCOPO, "state": estado, "code_challenge": desafio,
                                                      "code_challenge_method": "S256", "access_type": "offline", "prompt": "consent select_account"})

    def _token(self, **p):
        c = self.cliente() or {}
        corpo = {"client_id": c.get("id", ""), **({"client_secret": c["segredo"]} if c.get("segredo") else {}), **p}
        try:
            cod, _, b = http("POST", TOKEN, urllib.parse.urlencode(corpo).encode(), {"Content-Type": "application/x-www-form-urlencoded"}, 30)
        except OSError:
            raise SemRede("Não consegui falar com o Google. Confira a internet.") from None
        return cod, lido(b)

    def concluir(self, q):
        prova, ate = self.pedidos.pop(q.get("state", ""), (None, 0))
        if not prova or ate < time.time():
            raise Erro("Esse pedido de login expirou. Volte ao app e clique em Conectar de novo.")
        if q.get("error") or not q.get("code"):
            raise Erro("O login foi cancelado. Nada foi conectado.")
        cod, d = self._token(grant_type="authorization_code", code=q["code"], code_verifier=prova, redirect_uri=self.volta)
        if cod != 200 or not d.get("refresh_token"):
            raise Erro(f"O Google não aceitou o login ({d.get('error', cod)}). Tente de novo.")
        if ESCOPO not in d.get("scope", "").split():
            raise Erro("Faltou marcar a permissão do Google Drive. Conecte de novo e deixe a caixa marcada.")
        self.cofre.guardar("drive", d["refresh_token"])
        self.curto = (d["access_token"], time.time() + int(d.get("expires_in", 3600)) - 120)
        try:
            quem = self.pedir("GET", "about", fields="user(emailAddress)").get("user", {}).get("emailAddress", "")
        except Erro:
            quem = ""
        self.banco.guardar("drive_conta", quem)
        self.banco.rodar("DELETE FROM config WHERE nome LIKE 'pasta_%'")
        self.banco.rodar("UPDATE clientes SET drive_pasta=NULL")

    def token(self):
        with self.vez:
            if self.curto[0] and self.curto[1] > time.time():
                return self.curto[0]
            longo = self.cofre.ler("drive")
            if not longo:
                raise Desconectado("O Google Drive não está conectado. Conecte em Ajustes.")
            cod, d = self._token(grant_type="refresh_token", refresh_token=longo)
            if cod != 200:
                if d.get("error") in ("invalid_grant", "invalid_client", "unauthorized_client"):
                    self.cofre.apagar("drive")
                    raise Desconectado("O login do Google Drive venceu. Conecte de novo em Ajustes.")
                raise Erro("O Google não renovou o login agora. Tente de novo.")
            self.curto = (d["access_token"], time.time() + int(d.get("expires_in", 3600)) - 120)
            return d["access_token"]

    def sair(self):
        t = self.cofre.ler("drive")
        if t:
            try:
                http("POST", REVOGAR, urllib.parse.urlencode({"token": t}).encode(), {"Content-Type": "application/x-www-form-urlencoded"}, 20)
            except OSError:
                pass
        self.cofre.apagar("drive")
        self.curto = (None, 0)
        self.banco.guardar("drive_conta", "")

    # ---------- pedidos ----------
    def pedir(self, metodo, rota, corpo=None, falta_ok=False, **p):
        cab = {"Authorization": f"Bearer {self.token()}", **({"Content-Type": "application/json; charset=UTF-8"} if corpo is not None else {})}
        try:
            cod, _, b = http(metodo, f"{API}/{rota}?{urllib.parse.urlencode(p)}", json.dumps(corpo).encode() if corpo is not None else None, cab)
        except OSError:
            raise SemRede("Não consegui falar com o Google Drive. Confira a internet.") from None
        if cod == 404 and falta_ok:
            return None
        if cod >= 300:
            raise recusa(cod, b)
        return lido(b)

    def viva(self, i):
        d = i and self.pedir("GET", f"files/{i}", falta_ok=True, fields="id,trashed")
        return bool(d and not d.get("trashed"))

    def pasta(self, nome, guardada=None, mae=None):
        """Reaproveita a pasta de antes; se a pessoa apagou, cria outra."""
        if self.viva(guardada):
            return guardada
        return self.pedir("POST", "files", {"name": nome, "mimeType": PASTA, **({"parents": [mae]} if mae else {})}, fields="id")["id"]

    def raiz(self):
        i = self.pasta(RAIZ, self.banco.config("pasta_raiz"))
        self.banco.guardar("pasta_raiz", i)
        return i

    def do_cliente(self, c):
        i = self.pasta(c["nome"], c["drive_pasta"], self.raiz())
        self.banco.mudar("clientes", c["id"], drive_pasta=i)
        return i

    def enviar(self, arq, nome, mae, antigo=None, andamento=lambda p: None):
        """Envio em pedaços, que aguenta internet instável. Com "antigo", troca o conteúdo e o link do cliente continua o mesmo."""
        arq = Path(arq)
        total, tipo = arq.stat().st_size, mimetypes.guess_type(arq.name)[0] or "video/mp4"
        trocar = self.viva(antigo)
        url = f"{SUBIR}/files{'/' + antigo if trocar else ''}?uploadType=resumable&fields=id,webViewLink"
        meta = json.dumps({"name": nome} if trocar else {"name": nome, "parents": [mae]}).encode()
        try:
            cod, cab, b = http("PATCH" if trocar else "POST", url, meta, {"Authorization": f"Bearer {self.token()}", "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Type": tipo, "X-Upload-Content-Length": str(total)})
        except OSError:
            raise SemRede("Não consegui falar com o Google Drive. Confira a internet.") from None
        if cod >= 300 or not cab.get("Location"):
            raise recusa(cod, b)
        destino, ini, falhas = cab["Location"], 0, 0
        with open(arq, "rb") as f:
            while True:
                f.seek(ini)
                parte = f.read(PEDACO)
                fim = ini + len(parte) - 1
                try:
                    cod, cab, b = http("PUT", destino, parte, {"Content-Range": f"bytes {ini}-{fim}/{total}", "Content-Type": tipo}, 300)
                except OSError:
                    cod = 0
                if cod in (200, 201):
                    andamento(100)
                    return lido(b)
                if cod == 308:
                    r = re.search(r"-(\d+)$", cab.get("Range") or "")
                    ini, falhas = int(r[1]) + 1 if r else 0, 0
                    andamento(int(ini * 100 / total))
                    continue
                falhas += 1
                if falhas > 6 or (cod and cod < 500 and cod != 429):
                    raise recusa(cod, b) if cod else SemRede("A internet caiu durante o envio. Clique em Enviar de novo.")
                time.sleep(min(60, 2 ** falhas))
                try:  # pergunta ao Google até onde chegou
                    cod, cab, b = http("PUT", destino, b"", {"Content-Range": f"bytes */{total}"})
                    if cod in (200, 201):
                        return lido(b)
                    r = re.search(r"-(\d+)$", cab.get("Range") or "")
                    ini = int(r[1]) + 1 if r else 0
                except OSError:
                    pass

    def liberar(self, i):
        """Qualquer pessoa com o link pode VER (não editar). Só acontece quando a pessoa clica para copiar o link."""
        self.pedir("POST", f"files/{i}/permissions", {"role": "reader", "type": "anyone"}, fields="id")
        return self.pedir("GET", f"files/{i}", fields="webViewLink")["webViewLink"]

    def planilha(self, nome, csv):
        """Envia um CSV que o Google transforma em planilha."""
        mae = self.pasta("Prospecção", self.banco.config("pasta_prospeccao"), self.raiz())
        self.banco.guardar("pasta_prospeccao", mae)
        lim = secrets.token_hex(16)
        corpo = (f"--{lim}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps({'name': nome, 'mimeType': 'application/vnd.google-apps.spreadsheet', 'parents': [mae]})}\r\n"
                 f"--{lim}\r\nContent-Type: text/csv; charset=UTF-8\r\n\r\n").encode() + csv + f"\r\n--{lim}--".encode()
        try:
            cod, _, b = http("POST", f"{SUBIR}/files?uploadType=multipart&fields=id,webViewLink", corpo, {"Authorization": f"Bearer {self.token()}", "Content-Type": f"multipart/related; boundary={lim}"}, 120)
        except OSError:
            raise SemRede("Não consegui falar com o Google Drive. Confira a internet.") from None
        if cod >= 300:
            raise recusa(cod, b)
        return lido(b)["webViewLink"]
