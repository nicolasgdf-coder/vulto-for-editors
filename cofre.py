"""Guarda chaves criptografadas pelo Windows (DPAPI). Só este usuário do Windows consegue abrir."""
import ctypes
from ctypes import wintypes


class _Blob(ctypes.Structure):
    _fields_ = [("tam", wintypes.DWORD), ("dados", ctypes.POINTER(ctypes.c_char))]


def _dpapi(nome, entrada):
    buf = ctypes.create_string_buffer(entrada, len(entrada))
    ent, sai = _Blob(len(entrada), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), _Blob()
    func = getattr(ctypes.windll.crypt32, nome)
    # 1 = nunca abrir janela
    if not func(ctypes.byref(ent), None, None, None, None, 1, ctypes.byref(sai)):
        raise OSError("O Windows não conseguiu abrir o cofre de chaves.")
    try:
        return ctypes.string_at(sai.dados, sai.tam)
    finally:
        livre = ctypes.windll.kernel32.LocalFree
        livre.argtypes = [ctypes.c_void_p]
        livre(ctypes.cast(sai.dados, ctypes.c_void_p))


class Cofre:
    def __init__(self, pasta):
        self.pasta = pasta / "cofre"

    def _arq(self, nome):
        return self.pasta / f"{nome}.bin"

    def tem(self, nome):
        return self._arq(nome).exists()

    def ler(self, nome):
        return _dpapi("CryptUnprotectData", self._arq(nome).read_bytes()).decode() if self.tem(nome) else None

    def guardar(self, nome, valor):
        self.pasta.mkdir(parents=True, exist_ok=True)
        tmp = self._arq(nome).with_suffix(".tmp")
        tmp.write_bytes(_dpapi("CryptProtectData", valor.encode()))
        tmp.replace(self._arq(nome))

    def apagar(self, nome):
        self._arq(nome).unlink(missing_ok=True)
