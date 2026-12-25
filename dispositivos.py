"""Celulares ligados ao PC. A conversa é direta, cifrada e só dentro da rede da pessoa: nenhum servidor no meio, nenhum login.
Um celular só entra se a pessoa clicar em "Conectar novo dispositivo" aqui no PC e aprovar vendo o mesmo número nas duas telas."""
import ctypes
import hashlib
import ipaddress
import os
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
from pathlib import Path

from claude import SEM_JANELA, Erro

PORTA = int(os.environ.get("VULTO_ED_PORTA_CEL") or 8767)  # quem escuta aqui é o Vulto for Editors.exe, o único que fala com a rede
DENTRO = PORTA + 1  # ele repassa, ainda cifrado, para esta porta, que só existe dentro do PC
EXE = os.environ.get("VULTO_ED_EXE")
REGRA = "Vulto for Editors (celular)"
CASA = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
PRIVADA = ipaddress.ip_network("100.64.0.0/10")  # faixa das redes privadas pessoais, como o Tailscale
REDES = [ipaddress.ip_network(x) for x in (*CASA, "127.0.0.0/8")] + [PRIVADA]
ESPERA = 180  # segundos em que o PC aceita pedido de um celular novo
DESPEDIDA = 3600  # por quanto tempo ainda responde "não está mais conectado" a quem foi tirado


def resumo(t):
    return hashlib.sha256(t.encode()).hexdigest()


def numero(digital, segredo, sorteio):
    """O mesmo número nas duas telas prova que não há ninguém no meio: ele depende da identidade deste PC."""
    return f"{int(resumo(digital + segredo + sorteio)[:12], 16) % 1_000_000:06d}"


def enderecos():
    """IPs deste PC, da rede de casa primeiro."""
    try:
        ips = {x[4][0] for x in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    except OSError:
        ips = set()
    bons = [i for i in ips if any(ipaddress.ip_address(i) in r for r in REDES) and not i.startswith("127.")]
    return sorted(bons, key=lambda i: (ipaddress.ip_address(i) in PRIVADA, not i.startswith("192.168."), i))


class Dispositivos:
    def __init__(self, banco, dados, criar):
        """criar(contexto_ssl) devolve o servidor que atende os celulares."""
        self.olhado = 0
        self.banco, self.dados, self.criar = banco, dados, criar
        self.trava, self.servidor, self.ate, self.pedido, self.liberado = threading.RLock(), None, 0, None, False
        self.tirados = {}

    # ---------- identidade deste PC ----------
    def certificado(self):
        a = self.dados / "celular.pem"
        if not a.exists():
            git = shutil.which("git")
            onde = [Path(git).parents[1] / "usr/bin/openssl.exe", Path(git).parents[1] / "mingw64/bin/openssl.exe", Path(git).parents[2] / "usr/bin/openssl.exe"] if git else []
            exe = next((str(x) for x in onde if x.exists()), None) or shutil.which("openssl")
            if not exe:
                raise Erro("Falta o Git para Windows, que cria a chave de segurança deste PC.")
            novo, chave = a.with_suffix(".novo"), a.with_suffix(".chave")
            r = subprocess.run([exe, "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes", "-days", "7300", "-subj", "/CN=Vulto for Editors", "-keyout", chave, "-out", novo], capture_output=True, creationflags=SEM_JANELA, env={**os.environ, "MSYS_NO_PATHCONV": "1"})
            if r.returncode:
                raise Erro("Não consegui criar a chave de segurança deste PC.")
            novo.write_text(chave.read_text() + novo.read_text())
            chave.unlink()
            novo.replace(a)
        return a

    def digital(self):
        texto = self.certificado().read_text()
        return hashlib.sha256(ssl.PEM_cert_to_DER_cert(texto[texto.index("-----BEGIN CERTIFICATE"):])).hexdigest()

    # ---------- ligar e desligar ----------
    def firewall(self, pedir=False):
        """O Windows barra conexões de fora. A regra libera só o Vulto for Editors.exe, só nesta porta e só para a rede da pessoa."""
        if self.liberado or os.environ.get("VULTO_ED_SEM_FIREWALL"):
            self.liberado = True
            return True
        if not EXE:
            if pedir:
                raise Erro("Abra o Vulto pelo atalho para conectar um celular.")
            return False

        def tem():
            r = subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", f"name={REGRA}", "verbose"], capture_output=True, creationflags=SEM_JANELA)
            return r.returncode == 0 and EXE.lower() in r.stdout.decode("oem", "replace").lower()
        if pedir or time.time() - self.olhado > 60:
            self.olhado, self.liberado = time.time(), tem()
        if self.liberado or not pedir:
            return self.liberado
        args = f'advfirewall firewall add rule name="{REGRA}" dir=in action=allow protocol=TCP localport={PORTA} program="{EXE}" remoteip=LocalSubnet,{PRIVADA} profile=any'
        u = ctypes.windll.user32
        u.GetForegroundWindow.restype = ctypes.c_void_p
        ctypes.windll.shell32.ShellExecuteW(ctypes.c_void_p(u.GetForegroundWindow()), "runas", "netsh", args, None, 0)  # aqui o Windows pergunta para a pessoa
        for _ in range(20):
            if tem():
                self.liberado = True
                return True
            time.sleep(.3)
        raise Erro("O Windows não liberou a conexão. Clique de novo e escolha Sim na pergunta dele.")

    def aberta(self):
        """O programa de Windows pergunta sempre: é para receber celulares agora?"""
        return bool(self.servidor) and self.firewall()

    def acertar(self):
        """Só fica escutando quando há um celular conectado ou esperando para conectar."""
        with self.trava:
            quer = bool(self.banco.uma("SELECT 1 FROM aparelhos LIMIT 1")) or time.time() < max([self.ate, *self.tirados.values()])
            if quer and not self.servidor:
                c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                c.minimum_version = ssl.TLSVersion.TLSv1_2
                c.load_cert_chain(self.certificado())
                try:
                    self.servidor = self.criar(c)
                except OSError:
                    raise Erro(f"A porta {DENTRO} está ocupada por outro programa.") from None
                threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
            elif not quer and self.servidor:
                s, self.servidor = self.servidor, None
                threading.Thread(target=lambda: (s.shutdown(), s.server_close()), daemon=True).start()

    # ---------- telas do PC ----------
    def ver(self):
        with self.trava:
            if self.ate and time.time() > self.ate:
                self.cancelar()
            p = self.pedido
            return {"aparelhos": self.banco.linhas("SELECT id,nome,criado_em,visto_em FROM aparelhos ORDER BY id"), "falta": max(0, int(self.ate - time.time())), "enderecos": enderecos(), "liberado": self.firewall(),
                    "pedido": {"nome": p["nome"], "numero": p["numero"]} if p and p["estado"] == "esperando" else None}

    def novo(self):
        self.firewall(pedir=True)
        with self.trava:
            self.ate, self.pedido = time.time() + ESPERA, None
            try:
                self.acertar()
            except Erro:
                self.ate = 0
                raise
            self.depois(ESPERA + 1)  # fecha a porta mesmo se a tela já não estiver aberta

    def cancelar(self):
        with self.trava:
            self.ate = 0
            if self.pedido and self.pedido["estado"] != "aceito":
                self.pedido = None
            self.acertar()

    def responder(self, aceitar, num):
        with self.trava:
            p = self.pedido
            if not p or p["estado"] != "esperando" or p["numero"] != num:
                raise Erro("Esse pedido não vale mais. Tente conectar de novo pelo celular.")
            if not aceitar:
                p["estado"] = "recusado"
                return
            p["chave"] = secrets.token_urlsafe(32)
            p["estado"] = "aceito"
            self.banco.inserir("aparelhos", nome=p["nome"], chave=resumo(p["chave"]), criado_em=time.time(), visto_em=time.time())
            self.ate = 0

    def tirar(self, i, avisar=True):
        with self.trava:
            a = self.banco.uma("SELECT chave FROM aparelhos WHERE id=?", i)
            self.banco.rodar("DELETE FROM aparelhos WHERE id=?", i)
            if a and avisar:  # sem esta despedida, o celular acharia que o PC só está desligado
                self.tirados[a["chave"]] = time.time() + DESPEDIDA
            self.depois(DESPEDIDA + 1 if avisar else 1)

    def depois(self, s):
        t = threading.Timer(s, self.acertar)
        t.daemon = True
        t.start()

    # ---------- o que o celular pede ----------
    def pedir(self, nome, compromisso):
        with self.trava:
            if time.time() > self.ate:
                raise Erro("No PC, clique em Conectar novo dispositivo.")
            p = self.pedido
            if p and p["estado"] == "esperando" and time.time() - p["em"] < 90:
                raise Erro("Outro celular já está esperando a sua resposta no PC.")
            if len(compromisso) != 64:
                raise Erro("Pedido inválido.")
            self.pedido = {"id": secrets.token_hex(8), "nome": " ".join(nome.split())[:40] or "Celular", "compromisso": compromisso, "sorteio": secrets.token_hex(16), "estado": "novo", "numero": None, "chave": None, "em": time.time()}
            return {"id": self.pedido["id"], "sorteio": self.pedido["sorteio"]}

    def _meu(self, i, segredo):
        p = self.pedido
        if not p or not secrets.compare_digest(p["id"], i) or not secrets.compare_digest(p["compromisso"], resumo(segredo)):
            raise Erro("Esse pedido não vale mais. Toque em Conectar de novo.")
        return p

    def mostrar(self, i, segredo):
        with self.trava:
            p = self._meu(i, segredo)
            if p["estado"] == "novo":
                p["numero"], p["estado"] = numero(self.digital(), segredo, p["sorteio"]), "esperando"
            return {"ok": True}

    def espera(self, i, segredo):
        with self.trava:
            p = self._meu(i, segredo)
            return {"estado": p["estado"], "chave": p["chave"]}

    def quem(self, chave):
        a = chave and self.banco.uma("SELECT id,nome,visto_em FROM aparelhos WHERE chave=?", resumo(chave))
        if chave and not a and self.tirados.pop(resumo(chave), None):
            self.depois(1)  # já soube: se não houver mais ninguém, a porta fecha
        if a and time.time() - (a["visto_em"] or 0) > 20:
            self.banco.mudar("aparelhos", a["id"], visto_em=time.time())
        return a

