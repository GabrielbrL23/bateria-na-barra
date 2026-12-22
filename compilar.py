#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Compila o BatteryBar.exe portatil (um arquivo so, sem console).

Uso, na pasta do projeto, no Windows:
    py compilar.py

Gera dist/BatteryBar.exe com a logo do programa como icone.
Quem baixar o .exe nao precisa de Python nem de biblioteca nenhuma.
"""

import os
import subprocess
import sys

PASTA = os.path.dirname(os.path.abspath(__file__))


def main():
    subprocess.check_call(
        [sys.executable, "-m", "pip", "install", "--upgrade",
         "pyinstaller", "hidapi", "pystray", "pillow"])
    subprocess.check_call(
        [sys.executable, "-m", "PyInstaller",
         "--onefile", "--windowed", "--clean", "--noconfirm",
         "--name", "BatteryBar",
         "--icon", os.path.join(PASTA, "batterybar.ico"),
         "--collect-all", "hid",
         os.path.join(PASTA, "app_bateria.py")],
        cwd=PASTA)
    exe = os.path.join(PASTA, "dist", "BatteryBar.exe")
    print()
    print("Pronto:", exe)
    print("Tamanho: %.1f MB" % (os.path.getsize(exe) / 1_000_000))


if __name__ == "__main__":
    main()
