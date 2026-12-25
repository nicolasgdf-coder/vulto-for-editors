"""O comando "vulto", que o Claude usa dentro da pasta de um trabalho: cortar, fotos e render.

Faz de uma vez, e sempre igual, o que antes ele montava na mão a cada vídeo: cortes sem estalo, fotos para conferir, render com o
HyperFrames, som em -14 LUFS e a conferência do arquivo. Também refaz só um trecho, para um ajuste pequeno não gerar tudo de novo."""
import array
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import wave
from pathlib import Path

CASA = next((p for p in (Path.cwd(), *Path.cwd().parents) if (p / "PEDIDO.md").exists()), Path.cwd())
PROJ = CASA / "projeto"
TMP = CASA / "tmp"
HDR = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
FONTE = "fontfile='C\\:/Windows/Fonts/arialbd.ttf'"


class Falha(Exception):
    pass


def ff(*c, limite=3600):
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *map(str, c)], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limite, stdin=subprocess.DEVNULL)
    if r.returncode:
        raise Falha("ffmpeg: " + r.stderr.strip()[-900:])
    return r.stderr


def olhar(a, *campos, fluxo="v:0", contar=False):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", fluxo, *(["-count_packets"] if contar else []), "-show_entries", "stream=" + ",".join(campos), "-of", "json", str(a)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (json.loads(r.stdout or "{}").get("streams") or [{}])[0]


def quadros(a):
    return int(olhar(a, "nb_read_packets", contar=True).get("nb_read_packets") or 0)


def andamento(pct, texto):
    """O aplicativo mostra isto na tela enquanto trabalha."""
    try:
        (CASA / "andamento.json").write_text(json.dumps({"pct": pct, "texto": texto, "em": time.time()}), encoding="utf-8")
    except OSError:
        pass


def dados():
    d = json.loads((CASA / "analise/dados.json").read_text(encoding="utf-8"))
    d["bruto"] = next(CASA.glob("bruto.*"))
    d["fps_final"] = d.get("fps_final") or (24 if d["fps"] <= 24.5 else 25 if d["fps"] <= 25.5 else 30)
    return d


def opcoes(args, *nomes):
    o, soltos, i = {}, [], 0
    while i < len(args):
        if args[i].startswith("--"):
            n = args[i][2:]
            if n not in nomes:
                raise Falha(f"opção desconhecida: --{n}. As que existem: {', '.join('--' + x for x in nomes)}")
            o[n] = args[i + 1] if i + 1 < len(args) else ""
            i += 2
        else:
            soltos += re.split(r"[,\s]+", args[i])
            i += 1
    return o, [x for x in soltos if x]


# ---------- cortar ----------
def ler_cortes(fps, total):
    """cortes.json: os pedaços do bruto que FICAM, em segundos. Devolve em quadros exatos."""
    try:
        d = json.loads((CASA / "cortes.json").read_text(encoding="utf-8"))
        d = d.get("manter") if isinstance(d, dict) else d
        ls = [(max(0, round(float(a) * fps)), min(total, round(float(b) * fps))) for a, b in d]
    except (OSError, ValueError, TypeError, AttributeError):
        raise Falha('grave antes ../cortes.json com os pedaços do bruto que ficam, em segundos: {"manter": [[0, 5.7], [5.97, 10.1]]}') from None
    if not ls or any(b <= a for a, b in ls) or any(x[1] > y[0] for x, y in zip(ls, ls[1:])):
        raise Falha("os pedaços de cortes.json precisam estar em ordem, sem se sobrepor e com fim depois do começo")
    return ls


def filtro_video(d, ls, fps, tam):
    w, h = tam
    fica = "+".join(f"between(n,{a},{b - 1})" for a, b in ls)
    return (HDR + "," if d.get("hdr") else "") + f"fps={fps},select='{fica}',setpts=N/{fps}/TB,scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1"


def filtro_som(ls, fps, entrada, atraso=0.0):
    """Cada emenda ganha 12 ms de subida e descida: sem estalo e sem comer sílaba."""
    p = []
    for i, (a, b) in enumerate(ls):
        ini, fim = max(0, a / fps - atraso), b / fps - atraso
        n = (b - a) / fps
        p.append(f"[{entrada}]atrim={ini:.5f}:{fim:.5f},asetpts=PTS-STARTPTS,apad=whole_dur={n:.5f},atrim=0:{n:.5f},afade=t=in:d=0.012,afade=t=out:st={max(0, n - .012):.5f}:d=0.012[s{i}]")
    return ";".join(p) + ";" + "".join(f"[s{i}]" for i in range(len(ls))) + f"concat=n={len(ls)}:v=0:a=1"


def cortar(args):
    o, _ = opcoes(args, "cor", "tamanho", "fps", "voz")
    d = dados()
    fps = int(o.get("fps") or d["fps_final"])
    tam = tuple(map(int, (o.get("tamanho") or ("1080x1920" if d.get("em_pe", d["altura"] >= d["largura"]) else "1920x1080")).lower().split("x")))
    ls = ler_cortes(fps, max(1, math.floor(d["duracao"] * fps)))
    n = sum(b - a for a, b in ls)
    andamento(None, "Cortando o vídeo")
    m = PROJ / "media"
    m.mkdir(parents=True, exist_ok=True)
    voz, cor = CASA / "analise/voz.wav", (o.get("cor") or "").strip(" ,")
    cmd = ["-i", d["bruto"], *(["-i", voz] if voz.exists() else []), "-filter_complex", f"[0:v]{filtro_video(d, ls, fps, tam)}{',' + cor if cor else ''},format=yuv420p[v]" + (f";{filtro_som(ls, fps, '1:a', d.get('atraso_som') or 0)}{',' + o['voz'].strip(' ,') if o.get('voz') else ''},aresample=48000[a]" if voz.exists() else ""),
           "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-g", fps // 2, "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", m / "base.parte.mp4"]
    ff(*cmd, *(["-map", "[a]", "-ac", "1", m / "voz.parte.wav"] if voz.exists() else []))
    tem = quadros(m / "base.parte.mp4")
    (m / "base.parte.mp4").replace(m / "base.mp4")
    if voz.exists():
        (m / "voz.parte.wav").replace(m / "voz.wav")
    pal = json.loads((CASA / "analise/palavras.json").read_text(encoding="utf-8")) if voz.exists() else []
    novo, somem, base = [], [], [sum(y - x for x, y in ls[:i]) for i in range(len(ls))]
    for p in pal:  # o fim de uma palavra costuma vir esticado por cima da pausa: vale o pedaço onde ela mais aparece
        fica, i = max((min(p["f"], b / fps) - max(p["t"], a / fps), -i) for i, (a, b) in enumerate(ls))
        if fica < min(.2, .25 * (p["f"] - p["t"])):
            somem.append(p["w"])
            continue
        a, b = ls[-i]
        novo.append({"w": p["w"], "t": round(max(p["t"], a / fps) - a / fps + base[-i] / fps, 3), "f": round(min(p["f"], b / fps) - a / fps + base[-i] / fps, 3)})
    (CASA / "tempos.json").write_text(json.dumps(novo, ensure_ascii=False), encoding="utf-8")
    print(f"pronto: media/base.mp4 ({tam[0]}x{tam[1]}, {fps} fps, {tem} quadros){' e media/voz.wav' if voz.exists() else ''}")
    print(f"DURACAO: {n / fps:.3f} s ({n} quadros). O bruto tinha {d['duracao']} s." + (f" ATENÇÃO: esperava {n} quadros." if abs(tem - n) > 1 else ""))
    if somem:
        print("Palavras que saíram nos cortes: " + " ".join(somem))
    print("tempos.json: cada palavra já no tempo do vídeo cortado:")
    linha = []
    for p in novo:
        linha.append(f"{p['t']:.2f} {p['w']}")
        if len(linha) == 12 or p["w"][-1:] in ".?!":
            print("  " + " | ".join(linha))
            linha = []
    if linha:
        print("  " + " | ".join(linha))


def antes(_):
    """O bruto com os mesmos cortes, sem cor nem efeito. Quem chama é o aplicativo."""
    d = dados()
    base = PROJ / "media/base.mp4"
    v = olhar(base, "width", "height") if base.exists() else {}
    fps = fps_projeto()
    tam = (v["width"], v["height"]) if v.get("width") else ((1080, 1920) if d["altura"] >= d["largura"] else (1920, 1080))
    ls = ler_cortes(fps, max(1, math.floor(d["duracao"] * fps)))
    s = d.get("som")
    ff("-i", d["bruto"], "-filter_complex", f"[0:v]{filtro_video(d, ls, fps, tam)},format=yuv420p[v]" + (f";{filtro_som(ls, fps, '0:a')},aresample=48000[a]" if s else ""), "-map", "[v]", *(["-map", "[a]", "-c:a", "aac", "-b:a", "256k"] if s else []),
       "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-movflags", "+faststart", CASA / "antes.parte.mp4")
    (CASA / "antes.parte.mp4").replace(CASA / "antes.mp4")


# ---------- HyperFrames ----------
def hyperframes():
    """Chama direto o que já está no computador. Pelo npx, cada comando perdia uns 14 segundos procurando versão nova."""
    ls = []
    for c in (Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "npm-cache/_npx").glob("*/node_modules/hyperframes/dist/cli.js"):
        try:
            v = json.loads((c.parents[1] / "package.json").read_text(encoding="utf-8"))["version"]
            ls.append((tuple(int(x) for x in re.findall(r"\d+", v)[:3]), c))
        except (OSError, ValueError, KeyError):
            pass
    node, npx = shutil.which("node"), shutil.which("npx.cmd") or shutil.which("npx")
    if ls and node:
        return [node, str(max(ls)[1])]
    if not npx:
        raise Falha("não achei o Node.js neste computador")
    return [npx, "-y", "hyperframes"]


def amb():
    return {**os.environ, "HYPERFRAMES_SKIP_SKILLS": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1", "HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_EXTRACT_CACHE_DIR": str(CASA / "quadros")}


def hf(*c, limite=3600, ao=lambda d: None):
    p = subprocess.Popen([*hyperframes(), *map(str, c)], cwd=PROJ, env=amb(), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    txt = []
    for l in p.stdout:
        if m := re.search(r"@hf-progress (\{.*\})", l):
            try:
                ao(json.loads(m[1]))
            except ValueError:
                pass
        else:
            txt.append(l)
    return p.wait(), "".join(txt)


def folha(fotos, tempos, saida, colunas=6, largura=300):
    """Uma imagem só, com o segundo escrito em cada foto."""
    lista = saida.with_suffix(".txt")
    n = len(fotos)
    for i, (f, t) in enumerate(zip(fotos, tempos)):
        ff("-i", f, "-vf", f"scale={largura}:-2,drawtext={FONTE}:text='{t:.2f} s':fontsize=24:fontcolor=yellow:box=1:boxcolor=black@0.7:x=6:y=6", "-frames:v", "1", "-q:v", "3", TMP / f"_f{i:03d}.jpg")
    colunas = min(colunas, n)
    ff("-i", TMP / "_f%03d.jpg", "-vf", f"tile={colunas}x{math.ceil(n / colunas)}:padding=6:color=white", "-frames:v", "1", "-q:v", "3", saida)
    for x in TMP.glob("_f*.jpg"):
        x.unlink()
    lista.unlink(missing_ok=True)
    return saida


def tempos_de(soltos, dur, n):
    ts = sorted({round(min(max(0.0, float(x)), dur - .04), 3) for x in soltos}) if soltos else []
    return ts or [round(dur * (i + .5) / n, 3) for i in range(n)]


def fotos(args):
    _, soltos = opcoes(args)
    _, fps, n = acertar()
    TMP.mkdir(exist_ok=True)
    ts = tempos_de(soltos, n / fps, 10)
    andamento(None, "Tirando fotos para conferir")
    cod, t = hf("lint", ".")
    erros = [l for l in t.splitlines() if re.match(r"\s*(✗|✖|×|⚠)", l)]
    print("lint: " + (re.search(r"\d+ error\(s\), \d+ warning\(s\)", t) or ["sem resposta"])[0])
    print("\n".join(l.strip()[:300] for l in erros[:12]))
    pasta = TMP / "fotos"
    shutil.rmtree(pasta, ignore_errors=True)
    cod, t = hf("snapshot", ".", "--at", ",".join(map(str, ts)), "--no-end", "-o", pasta)
    achadas = {round(float(m[1]), 3): f for f in pasta.glob("*.png") if (m := re.search(r"at-([\d.]+)s\.png$", f.name))}
    if cod or not achadas:
        raise Falha("as fotos não saíram:\n" + t[-1500:])
    ts = sorted(achadas)
    print(f"olhe {folha([achadas[x] for x in ts], ts, TMP / 'fotos.jpg').relative_to(CASA).as_posix()} (cada foto inteira está em tmp/fotos/)")


def acertar():
    """Lê a duração do index.html e tira a sobra que fazia sair um quadro preto a mais no fim."""
    a = PROJ / "index.html"
    if not a.exists():
        raise Falha("falta o projeto/index.html. Rode o build.py antes.")
    t = a.read_text(encoding="utf-8")
    raiz = re.search(r"<[^>]*data-composition-id[^>]*>", t)
    m = raiz and re.search(r'data-duration="([\d.]+)"', raiz[0])
    if not m:
        raise Falha('o elemento principal do index.html precisa de data-duration="segundos"')
    fps = fps_projeto()
    n = max(1, round(float(m[1]) * fps))
    certo = f"{math.floor((n / fps - .0005) * 1000) / 1000:.3f}"
    if m[1] != certo:
        a.write_text(t.replace(f'data-duration="{m[1]}"', f'data-duration="{certo}"'), encoding="utf-8")
    return t, fps, n


def fps_projeto():
    r = olhar(PROJ / "media/base.mp4", "avg_frame_rate").get("avg_frame_rate") if (PROJ / "media/base.mp4").exists() else None
    if r and r != "0/0":
        a, _, b = r.partition("/")
        return round(int(a) / int(b or 1))
    return dados()["fps_final"]


# ---------- render ----------
def marca():
    """O que, se mudar, obriga a refazer o vídeo inteiro."""
    a = PROJ / "media/base.mp4"
    return hashlib.sha256(a.read_bytes()).hexdigest() if a.exists() else ""


def renderizar(saida, fps, de=None, ate=None):
    def ao(d):
        if d.get("code") == "capture" and d.get("total"):
            andamento(round(100 * d.get("done", 0) / d["total"]), "Gerando o vídeo")
        elif d.get("code") == "encode":
            andamento(100, "Fechando o arquivo")
    saida.unlink(missing_ok=True)
    cod, t = hf("render", ".", "--fps", fps, "-w", min(4, os.cpu_count() or 4), "--keyframe-interval", "1", *(["--start", de, "--end", ate] if de is not None else []), "-o", saida, ao=ao)
    if cod or not saida.exists() or saida.stat().st_size < 10000:
        raise Falha("o render falhou:\n" + "\n".join(l for l in t.splitlines() if "█" not in l and "░" not in l)[-1800:])


def chaves(a):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts_time,flags", "-of", "csv=p=0", str(a)], capture_output=True, text=True)
    return sorted(float(l.split(",")[0]) for l in r.stdout.splitlines() if ",K" in l)


def som(a, destino):
    ff("-i", a, "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", destino)
    with wave.open(str(destino)) as w:
        x = array.array("h")
        x.frombytes(w.readframes(w.getnframes()))
    return x


def emendar(inteiro, novo, fps, ini, fim, n, saida):
    """Troca só os quadros de ini a fim. A imagem do resto é copiada sem perder qualidade."""
    partes, corte = [], [str(x / fps) for x in (ini, fim) if 0 < x < n]
    for x in TMP.glob("_p*.mp4"):
        x.unlink()
    ff("-i", inteiro, "-map", "0:v", "-c", "copy", "-f", "segment", "-segment_times", ",".join(corte), "-reset_timestamps", "1", TMP / "_p%d.mp4")
    velhas = sorted(TMP.glob("_p*.mp4"))
    ff("-i", novo, "-map", "0:v", "-c", "copy", TMP / "_novo.mp4")
    if ini > 0:
        partes.append(velhas[0])
    partes.append(TMP / "_novo.mp4")
    if fim < n:
        partes.append(velhas[-1])
    (TMP / "_lista.txt").write_text("".join(f"file '{p.as_posix()}'\n" for p in partes), encoding="utf-8")
    ff("-f", "concat", "-safe", "0", "-i", TMP / "_lista.txt", "-c", "copy", TMP / "_video.mp4")
    if quadros(TMP / "_video.mp4") != n or ff("-i", TMP / "_video.mp4", "-f", "null", "-").strip():
        raise ValueError("a emenda não ficou perfeita")
    x, y = som(inteiro, TMP / "_a.wav"), som(novo, TMP / "_b.wav")
    a, b = round(ini / fps * 48000) * 2, round(fim / fps * 48000) * 2
    y = (y + array.array("h", bytes(2 * max(0, b - a - len(y)))))[:b - a]
    z, k = x[:a] + y + x[b:], 480
    for p, (de, para) in ((a, (x, y)), (b, (y, x))):  # 10 ms de passagem em cada emenda
        for i in range(k) if 0 < p < len(x) - 2 * k else ():
            f = (i + 1) / (k + 1)
            for c in (0, 1):
                j = p + 2 * i + c
                fora = x[j] if p == a else (y[len(y) - 1 - c] if len(y) > 1 else 0)
                z[j] = round(z[j] * f + fora * (1 - f)) if p == a else z[j]
    with wave.open(str(TMP / "_som.wav"), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(48000)
        w.writeframes(z.tobytes())
    ff("-i", TMP / "_video.mp4", "-i", TMP / "_som.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", saida)


def volume(a):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(a), "-vn", "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL)
    try:
        return json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    except ValueError:
        return None


def masterizar(de, para, n, fps):
    """-14 LUFS em duas passadas, sem mexer na imagem."""
    tem_som = bool(olhar(de, "codec_name", fluxo="a:0"))
    j = volume(de) if tem_som else None
    if j and float(j["input_i"]) > -60:
        af = f"loudnorm=I=-14:TP=-1:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true"
        a = ["-map", "0:a:0", "-af", af, "-c:a", "aac", "-b:a", "320k", "-ar", "48000"]
    else:
        a = ["-map", "0:a:0", "-c:a", "copy"] if tem_som else []
    ff("-i", de, "-map", "0:v:0", *a, "-c:v", "copy", "-frames:v", n, "-t", f"{n / fps:.4f}", "-movflags", "+faststart", para)


def render(args):
    o, soltos = opcoes(args, "de", "ate")
    _, fps, n = acertar()
    TMP.mkdir(exist_ok=True)
    guarda = PROJ / "renders"
    guarda.mkdir(exist_ok=True)
    inteiro, nota, m = guarda / "inteiro.mp4", guarda / "inteiro.json", marca()
    antes = json.loads(nota.read_text(encoding="utf-8")) if nota.exists() and inteiro.exists() else {}
    t0, feito = time.time(), False
    if "de" in o or "ate" in o:
        if antes != {"base": m, "quadros": n, "fps": fps}:
            print("A base, a duração ou o render anterior mudou: vou gerar o vídeo inteiro.")
        else:
            ks = chaves(inteiro)
            a, b = float(o.get("de") or 0), float(o.get("ate") or n / fps)
            ini = round(max([k for k in ks if k <= a + .001] or [0]) * fps)
            fim = round(min([k for k in ks if k >= b - .001] or [n / fps]) * fps)
            if 0 <= ini < fim <= n and fim - ini < n * .75:
                print(f"Refazendo só de {ini / fps:.2f} a {fim / fps:.2f} s.")
                try:
                    renderizar(TMP / "trecho.mp4", fps, f"{ini / fps:.4f}", f"{fim / fps:.4f}")
                    if quadros(TMP / "trecho.mp4") != fim - ini:
                        raise ValueError("o trecho saiu com outra duração")
                    emendar(inteiro, TMP / "trecho.mp4", fps, ini, fim, n, TMP / "_emenda.mp4")
                    (TMP / "_emenda.mp4").replace(inteiro)
                    feito = True
                except ValueError as e:
                    print(f"Não deu para refazer só o trecho ({e}). Vou gerar o vídeo inteiro.")
            else:
                print("O trecho é quase o vídeo todo: vou gerar inteiro.")
    if not feito:
        renderizar(guarda / "novo.mp4", fps)
        (guarda / "novo.mp4").replace(inteiro)
        nota.write_text(json.dumps({"base": m, "quadros": n, "fps": fps}), encoding="utf-8")
    andamento(100, "Acertando o som")
    masterizar(inteiro, CASA / "final.parte.mp4", n, fps)
    final = CASA / "final.mp4"
    (CASA / "final.parte.mp4").replace(final)
    problemas = []
    tem = quadros(final)
    if tem != n:
        problemas.append(f"saíram {tem} quadros, o esperado era {n}")
    preto = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(final), "-an", "-vf", "scale=160:-2,blackdetect=d=0.04:pix_th=0.06", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    for x in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", preto):
        problemas.append(f"tela preta de {float(x[0]):.2f} a {float(x[1]):.2f} s")
    v = volume(final)
    ts = tempos_de(soltos, n / fps, 12)
    TMP.mkdir(exist_ok=True)
    fs = []
    for i, t in enumerate(ts):
        ff("-ss", max(0, t - .001), "-i", final, "-frames:v", "1", TMP / f"_c{i}.png")
        fs.append(TMP / f"_c{i}.png")
    folha(fs, ts, TMP / "conferir.jpg")
    for x in [*TMP.glob("_*"), TMP / "trecho.mp4"]:
        x.unlink(missing_ok=True)
    print(f"final.mp4 pronto em {time.time() - t0:.0f} s: {n / fps:.2f} s, {tem} quadros a {fps} fps, " + (f"som em {float(v['input_i']):.1f} LUFS." if v else "sem som."))
    print("PROBLEMAS: " + "; ".join(problemas) if problemas else "Conferido: duração certa, sem tela preta.")
    print("olhe tmp/conferir.jpg")


COMANDOS = {"antes": antes, "cortar": cortar, "fotos": fotos, "render": render}


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) < 2 or sys.argv[1] not in COMANDOS:
        sys.exit("uso: vulto cortar [--cor FILTROS] | vulto fotos 0.5 2 3.5 | vulto render [--de S --ate S] [segundos para conferir]")
    try:
        COMANDOS[sys.argv[1]](sys.argv[2:])
    except (Falha, OSError, subprocess.TimeoutExpired, StopIteration, ValueError) as e:
        print(f"NÃO DEU CERTO: {e or type(e).__name__}")
        sys.exit(1)
    finally:
        if sys.argv[1] != "antes":
            (CASA / "andamento.json").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
