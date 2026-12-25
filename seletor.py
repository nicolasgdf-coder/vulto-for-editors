"""Janela do Windows para escolher pasta ou arquivo. Uso: seletor.py pasta|video|foto|csv|json [pasta inicial]"""
import ctypes
import sys
import tkinter as tk
from tkinter import filedialog

sys.stdout.reconfigure(encoding="utf-8")
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except OSError:
    pass
TIPOS = {"video": ("Escolha o vídeo", [("Vídeos", "*.mp4 *.mov *.m4v *.mkv *.webm *.avi")]), "csv": ("Escolha a planilha", [("Planilha CSV", "*.csv")]), "json": ("Escolha o arquivo do Google", [("JSON", "*.json")])}
j = tk.Tk()
j.withdraw()
j.attributes("-topmost", True)
j.update()
j.focus_force()
inicio = {"initialdir": sys.argv[2]} if len(sys.argv) > 2 else {}
if sys.argv[1] == "pasta":
    print(filedialog.askdirectory(parent=j, title="Escolha a pasta", mustexist=True, **inicio) or "")
else:
    t, f = TIPOS[sys.argv[1]]
    print(filedialog.askopenfilename(parent=j, title=t, filetypes=f, **inicio) or "")
