"""Monta o programa e o instalador. Uso: python montar.py PASTA_DO_WEBVIEW2 [ISCC.exe]"""
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CODIGO, SAIDA = AQUI.parent, AQUI / "montado"
wv = Path(sys.argv[1])
shutil.rmtree(SAIDA, ignore_errors=True)
SAIDA.mkdir()
dlls = [wv / "lib/net462/Microsoft.Web.WebView2.Core.dll", wv / "lib/net462/Microsoft.Web.WebView2.WinForms.dll"]
for a in (*dlls, wv / "runtimes/win-x64/native/WebView2Loader.dll"):
    shutil.copy2(a, SAIDA)
shutil.copy2(wv / "LICENSE.txt", SAIDA / "WebView2-LICENSE.txt")
shutil.copy2(AQUI / "editors.png", SAIDA)  # ícone dos avisos
csc = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
avisos = [csc.parent / f"{n}.dll" for n in ("System.Runtime", "System.Runtime.WindowsRuntime", "System.Runtime.InteropServices.WindowsRuntime")] + [Path(r"C:\Windows\System32\WinMetadata") / f"Windows.{n}.winmd" for n in ("UI", "Data", "Foundation")]
subprocess.run([csc, "/nologo", "/optimize", "/target:winexe", "/platform:x64", "/codepage:65001", f"/out:{SAIDA / 'Vulto for Editors.exe'}", f"/win32icon:{AQUI / 'editors.ico'}", f"/win32manifest:{AQUI / 'VultoEditors.manifest'}",
                "/r:System.Windows.Forms.dll", "/r:System.Drawing.dll", "/r:System.Web.Extensions.dll", *(f"/r:{SAIDA / d.name}" for d in dlls), *(f"/r:{a}" for a in avisos), AQUI / "VultoEditors.cs"], check=True)
# só o programa: nenhum dado, chave ou vídeo entra
prog = SAIDA / "programa"
(prog / "web").mkdir(parents=True)
for a in ("banco", "claude", "cofre", "dispositivos", "drive", "edicao", "ferramentas", "ouvir", "prospeccao", "seletor", "servidor", "voz"):
    shutil.copy2(CODIGO / f"{a}.py", prog)
for a in ("app.css", "app.js", "index.html"):
    shutil.copy2(CODIGO / "web" / a, prog / "web")
if len(sys.argv) > 2:
    subprocess.run([sys.argv[2], "/Qp", AQUI / "instalador.iss"], check=True)
print("pronto", *(p.name for p in SAIDA.iterdir()))
