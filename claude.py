"""Quem pensa e quem edita: o Claude Code instalado no computador, com o login da própria pessoa."""
import base64
import ctypes
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from contextlib import contextmanager
from ctypes import wintypes
from pathlib import Path

SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Erro(Exception):
    """Erro com texto pronto para a pessoa ler."""


class Limite(Erro):
    """O plano do Claude chegou ao limite. "volta" é quando libera."""

    def __init__(self, volta=None):
        self.volta = volta or time.time() + 1800
        super().__init__("O limite de uso do Claude foi atingido.")


class Espera(Erro):
    """Problema passageiro, que não é do vídeo: ele continua na fila e o app tenta de novo sozinho."""

    def __init__(self, motivo, texto):
        self.motivo = motivo  # internet, login ou claude
        super().__init__(texto)


class SemConversa(Erro):
    """A conversa guardada não serve mais (apagada pelo Claude Code ou grande demais): dá para seguir numa nova."""


class Parado(Erro):
    pass


# ---------- programas abertos pelo app ----------
class _Basico(ctypes.Structure):
    _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("LimitFlags", wintypes.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("e", wintypes.DWORD), ("f", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("g", wintypes.DWORD)]


class _Limites(ctypes.Structure):
    _fields_ = [("basico", _Basico), ("io", ctypes.c_uint64 * 6), ("memoria", ctypes.c_size_t * 4)]


_k = ctypes.WinDLL("kernel32", use_last_error=True)
_k.CreateJobObjectW.restype = wintypes.HANDLE
_k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
_k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
_k.AssignProcessToJobObject.argtypes = _k.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
_k.CloseHandle.argtypes = [wintypes.HANDLE]


class Grupo:
    """Tudo que uma edição abre (Claude, ffmpeg, navegador do render) e os filhos deles.

    Fecha junto: ao parar, ao terminar e até se o app cair. Roda abaixo do normal, para o computador continuar leve."""
    CALMO, SOBRA = 0x4000, 0x40  # abaixo do normal; só o que sobra do processador

    def __init__(self, prioridade=CALMO):
        self.h, self.morto = _k.CreateJobObjectW(None, None), False
        self.prioridade(prioridade)

    def prioridade(self, p):
        x = _Limites()
        x.basico.LimitFlags, x.basico.PriorityClass = 0x2000 | 0x20, p  # fecha com o app | prioridade
        _k.SetInformationJobObject(self.h, 9, ctypes.byref(x), ctypes.sizeof(x))

    def por(self, p):
        _k.AssignProcessToJobObject(self.h, int(p._handle))
        if self.morto:  # pediram para parar bem na hora em que ele nascia
            _k.TerminateJobObject(self.h, 1)
        return p

    def matar(self):
        self.morto = True
        _k.TerminateJobObject(self.h, 1)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.matar()
        _k.CloseHandle(self.h)


def rodar(cmd, limite=600, grupo=None, **k):
    """Roda um programa até o fim. Devolve o que ele escreveu ou explica a falha."""
    p = subprocess.Popen([str(x) for x in cmd], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", creationflags=SEM_JANELA, **k)
    if grupo:
        grupo.por(p)
    try:
        sai, erro = p.communicate(timeout=limite)
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        raise
    if p.returncode:
        raise OSError((erro or sai or "").strip()[-400:])
    return subprocess.CompletedProcess(cmd, 0, sai, erro)


@contextmanager
def acordado():
    """Enquanto trabalha, o Windows pode apagar a tela, mas não dormir: na bateria ele dormia em 10 minutos e parava a fila."""
    _k.SetThreadExecutionState(0x80000001)
    try:
        yield
    finally:
        _k.SetThreadExecutionState(0x80000000)


def tem_internet():
    try:
        socket.create_connection(("api.anthropic.com", 443), 6).close()
        return True
    except OSError:
        return False


def caminho():
    if os.environ.get("VULTO_ED_CLAUDE"):  # testes
        return os.environ["VULTO_ED_CLAUDE"]
    p = Path.home() / ".local/bin/claude.exe"
    return str(p) if p.exists() else shutil.which("claude")


def ambiente():
    # sem chave de API no ambiente: usa só a assinatura, nunca cobrança por uso
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(("ANTHROPIC_", "CLAUDE"))}


def _comando(*mais):
    exe = caminho()
    if not exe:
        raise Erro("Não encontrei o Claude Code neste computador.")
    base = ["python", exe] if exe.endswith(".py") else [exe]
    return [*base, "-p", "--strict-mcp-config", "--setting-sources", "", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", *mais]


def _mensagem(texto, imagens=()):
    partes = [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64.b64encode(i).decode()}} for i in imagens]
    return json.dumps({"type": "user", "message": {"role": "user", "content": [*partes, {"type": "text", "text": texto}]}}) + "\n"


def _linhas(fluxo):
    for l in fluxo:
        try:
            d = json.loads(l)
        except ValueError:
            continue
        if isinstance(d, dict):
            yield d


def _falhou(fim, erro, volta):
    motivo = f"{fim.get('result', '')} {erro} {' '.join(map(str, fim.get('errors') or []))}"
    tem = lambda x: re.search(x, motivo, re.I)
    if volta or tem(r"(hit|reached) your [\w\s-]{0,30}limit|usage limit|limit reached|out of (extra )?usage"):
        raise Limite(volta)
    if tem(r"no conversation found|prompt is too long|context (window|limit|length)|input length and"):
        raise SemConversa("A conversa desta edição não pôde continuar.")
    if tem(r"/login|not logged in|log ?in (again|to)|authenticat|oauth|invalid api key|\b401\b"):
        raise Espera("login", "O Claude Code saiu da sua conta. Abra o Claude no computador e entre de novo.")
    if tem(r"connection error|unable to connect|fetch failed|ENOTFOUND|ECONN|ETIMEDOUT|EAI_AGAIN|network|socket hang up") or not tem_internet():
        raise Espera("internet", "Sem internet.")
    if tem(r"overloaded|rate.?limit|\b(429|500|502|503|504|529)\b"):
        raise Espera("claude", "O Claude está sobrecarregado agora.")
    raise Erro("O Claude não respondeu direito. Tente de novo.")


def _limite(d):
    i = d.get("rate_limit_info") or {}
    return i.get("resetsAt") if d.get("type") == "rate_limit_event" and i.get("status") == "rejected" else None


def perguntar(texto, imagens=(), modelo="sonnet", limite=300):
    """Pergunta curta, sem nenhuma ferramenta: ele não lê nem mexe em nada do computador."""
    try:
        r = subprocess.run(_comando("--model", modelo, "--tools", "", "--no-session-persistence"), input=_mensagem(texto, imagens), capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=ambiente(), cwd=tempfile.gettempdir(), timeout=limite, creationflags=SEM_JANELA)
    except subprocess.TimeoutExpired:
        raise Erro("O Claude demorou demais. Tente de novo.") from None
    fim, volta = {}, None
    for d in _linhas(r.stdout.splitlines()):
        volta = _limite(d) or volta
        if d.get("type") == "result":
            fim = d
    if r.returncode or fim.get("is_error") or "result" not in fim:
        _falhou(fim, r.stderr, volta)
    return fim["result"].strip()


def pedir_json(texto, **k):
    """Pergunta e devolve o JSON da resposta. Se vier torto, tenta mais uma vez."""
    for _ in range(2):
        m = re.search(r"\{.*\}", perguntar(texto, **k), re.S)
        try:
            return json.loads(m[0])
        except (TypeError, ValueError):
            continue
    raise Erro("O Claude respondeu num formato inesperado. Tente de novo.")


def limpo(v):
    """Dados de terceiros, em texto que não consegue fechar a marcação <dados>."""
    return json.dumps(v, ensure_ascii=False).replace("<", "‹")


class Editor:
    """Uma sessão do Claude que edita um vídeo dentro da pasta do trabalho.

    Roda no modo "auto" do Claude Code: um verificador de segurança olha cada ação antes, e o que ele barrar é negado,
    porque não há ninguém para responder. Nunca usa o modo sem permissões."""

    def editar(self, pasta, texto, modelo, sessao, regras, leitura, ao_evento, grupo, limite=5400, imagens=(), ambiente_mais=None):
        cmd = _comando("--model", modelo, "--permission-mode", "auto", "--permission-prompts", "none", "--tools", "Bash,Read,Write,Edit,Glob,Grep",
                       "--append-system-prompt", regras, "--add-dir", *map(str, leitura), *(["--resume", sessao] if sessao else []))
        venceu, fim, volta = threading.Event(), {}, None
        with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as erros:
            p = grupo.por(subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=erros, text=True, encoding="utf-8", errors="replace", env={**ambiente(), **(ambiente_mais or {})}, cwd=str(pasta), creationflags=SEM_JANELA))
            relogio = threading.Timer(limite, lambda: (venceu.set(), grupo.matar()))
            relogio.daemon = True
            relogio.start()
            try:
                p.stdin.write(_mensagem(texto, imagens))
                p.stdin.close()
                for d in _linhas(p.stdout):
                    volta = _limite(d) or volta
                    ao_evento(d)
                    if d.get("type") == "result":  # acabou aqui, mesmo que algum programa esquecido por ele ainda segure a saída
                        fim = d
                        break
                p.wait(20)
            except (OSError, ValueError, subprocess.TimeoutExpired):
                pass
            finally:
                relogio.cancel()
                if p.poll() is None:
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True, creationflags=SEM_JANELA)
            erros.seek(0)
            if venceu.is_set():
                raise Erro(f"A edição passou de {limite // 60} minutos e foi parada. Tente de novo com um vídeo mais curto.")
            if fim.get("is_error") or "result" not in fim:
                _falhou(fim, erros.read()[-2000:], volta)
        return fim
