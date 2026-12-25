"""Desenha o ícone: o mesmo V do Vulto, em prata sobre preto. Uso: icone.py saida.ico (precisa do Pillow)"""
import sys
from PIL import Image, ImageChops, ImageDraw, ImageFilter

N = 1024
base = Image.new("RGBA", (N, N), (0, 0, 0, 0))
fundo = Image.linear_gradient("L").resize((N, N))
cores = Image.merge("RGBA", [fundo.point(lambda v, a=a, b=b: int(a + (b - a) * v / 255)) for a, b in ((44, 10), (44, 10), (50, 12))] + [Image.new("L", (N, N), 255)])
forma = Image.new("L", (N, N), 0)
ImageDraw.Draw(forma).rounded_rectangle((32, 32, 992, 992), 220, fill=255)
base.paste(cores, (0, 0), forma)
ImageDraw.Draw(base).rounded_rectangle((38, 38, 986, 986), 214, outline="#5b5b66", width=12)
v = Image.new("L", (N, N), 0)
ImageDraw.Draw(v).polygon([(32 * x, 32 * y - 8) for x, y in ((5.2, 7), (11.6, 7), (16, 19.4), (20.4, 7), (26.8, 7), (18.9, 26.5), (13.1, 26.5))], fill=255)
# prata: faixas claras e escuras na diagonal
rampa = Image.new("L", (N, 1))
pontos = [(0, 255), (.36, 178), (.5, 246), (.64, 200), (1, 104)]
for x in range(N):
    t = x / (N - 1)
    a, b = next(((p, q) for p, q in zip(pontos, pontos[1:]) if p[0] <= t <= q[0]))
    rampa.putpixel((x, 0), int(a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])))
prata = rampa.resize((N * 2, N * 2)).rotate(-52, Image.BICUBIC).crop((N // 2, N // 2, N // 2 + N, N // 2 + N))
sombra = Image.new("RGBA", (N, N), (0, 0, 0, 0))
sombra.putalpha(ImageChops.offset(v, 0, 16).filter(ImageFilter.GaussianBlur(18)).point(lambda x: int(x * .7)))
base.alpha_composite(sombra)
base.paste(Image.merge("RGBA", (prata, prata, prata.point(lambda x: min(255, x + 7)), Image.new("L", (N, N), 255))), (0, 0), v)
im = base.resize((256, 256), Image.LANCZOS)
im.save(sys.argv[1], sizes=[(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 128, 256)])
im.save(sys.argv[1][:-3] + "png")
