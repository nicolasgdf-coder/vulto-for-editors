"""Transcreve um vídeo palavra por palavra. Roda com o Python da skill vortex-edicao: ouvir.py MIDIA PASTA IDIOMA SKILL"""
import json
import os
import sys
import wave
from pathlib import Path


def modelo(nome):
    """O mesmo Whisper, sem o trabalho repetido: dá as mesmas palavras e os mesmos tempos em menos da metade do tempo."""
    import torch
    import whisper
    import whisper.timing as W
    from whisper.model import ModelDimensions, Whisper
    arq = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "whisper" / Path(whisper._MODELS[nome]).name
    try:  # carrega direto do arquivo, sem conferir 1,6 GB de novo e sem sortear valores que serão trocados
        c = torch.load(arq, map_location="cpu", weights_only=True, mmap=True)
        for k in (torch.nn.Linear, torch.nn.LayerNorm, torch.nn.Embedding, torch.nn.modules.conv._ConvNd):
            k.reset_parameters = lambda self: None
        m = Whisper(ModelDimensions(**c["dims"]))
        m.load_state_dict(c["model_state_dict"])
        m.set_alignment_heads(whisper._ALIGNMENT_HEADS[nome])
    except Exception as e:  # arquivo que falta ou versão diferente: o caminho normal, mais lento
        print("Carregando do jeito normal:", type(e).__name__, file=sys.stderr)
        m = whisper.load_model(nome)
    ouvido, visto = m.encoder.forward, {}

    def ouvir(x):  # o Whisper ouve cada trecho duas vezes, uma para as palavras e outra para os tempos
        if visto and visto["x"].shape == x.shape and torch.equal(visto["x"], x):
            return visto["y"]
        visto.update(x=x.clone(), y=ouvido(x))
        return visto["y"]
    m.encoder.forward = ouvir
    for n in ("dtw_cpu", "backtrace"):  # compilar demora mais do que a própria conta
        f = getattr(W, n, None)
        if hasattr(f, "py_func"):
            setattr(W, n, f.py_func)
    return m


def pausas(voz, pal):
    """Onde a voz some entre uma palavra e outra, pelo som de verdade: é por aqui que se corta sem comer nada."""
    import numpy as np
    with wave.open(str(voz)) as w:
        sr, x = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    p = sr // 100  # 10 ms
    x = x[:len(x) // p * p].reshape(-1, p)
    if not len(x):
        return "(sem som)\n"
    db = 20 * np.log10(np.sqrt((x ** 2).mean(1)) + 1e-6)
    fala, chao = np.percentile(db, 85), np.percentile(db, 5)
    corte = max(chao + 6, min(fala - 26, -34))
    quieto, ls, i = db < corte, [], 0
    while i < len(quieto):
        j = i
        while j < len(quieto) and quieto[j]:
            j += 1
        if j - i >= 12:
            a, b = i / 100, j / 100
            antes = next((q["w"] for q in reversed(pal) if (q["t"] + q["f"]) / 2 <= (a + b) / 2), "(começo)")
            depois = next((q["w"] for q in pal if (q["t"] + q["f"]) / 2 > (a + b) / 2), "(fim)")
            ls.append(f"{a:.2f} a {b:.2f}  ({b - a:.2f} s)  entre “{antes}” e “{depois}”")
        i = max(j, i + 1)
    return "\n".join(ls) + "\n" if ls else "(nenhuma pausa)\n"


def main():
    midia, pasta, idioma, skill = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    sys.path.insert(0, skill)
    import transcrever as T
    pasta.mkdir(parents=True, exist_ok=True)
    voz = pasta / "voz.wav"
    T.normaliza_voz(midia, voz)
    if T.chave_elevenlabs():
        pal = T.transcreve(voz, pasta, idioma or "en")
    else:
        with wave.open(str(voz)) as w:
            dur = w.getnframes() / w.getframerate()
        # o modelo maior acerta melhor o tempo das palavras; em vídeo longo ele demoraria demais
        r = modelo("large-v3-turbo" if dur <= 420 else "small").transcribe(str(voz), language=idioma or None, word_timestamps=True, fp16=False)
        pal = [{"w": x["word"].strip(), "t": round(float(x["start"]), 3), "f": round(float(x["end"]), 3)} for s in r["segments"] for x in s.get("words", []) if x["word"].strip()]
    (pasta / "palavras.json").write_text(json.dumps(pal, ensure_ascii=False), encoding="utf-8")
    (pasta / "roteiro.txt").write_text(T.roteiro(pal) if pal else "(sem fala)\n", encoding="utf-8")
    (pasta / "pausas.txt").write_text(pausas(voz, pal), encoding="utf-8")


if __name__ == "__main__":
    main()
