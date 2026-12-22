#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera o versao-exe.json assinado, que o BatteryBar.exe consulta.

Uso (na pasta do projeto, com dist/BatteryBar.exe compilado):
    py gerar_versao_exe.py

A URL aponta para o anexo da release v<VERSAO> no GitHub. Assina o
manifesto com chave_assinatura.key (nunca vai ao GitHub).
"""

import hashlib
import json
import os
import re
import sys

PASTA = os.path.dirname(os.path.abspath(__file__))


def main():
    codigo_app = open(os.path.join(PASTA, "app_bateria.py"), "rb").read()
    versao = re.search(rb'VERSAO\s*=\s*"([^"]+)"', codigo_app).group(1).decode()
    exe = os.path.join(PASTA, "dist", "BatteryBar.exe")
    if not os.path.exists(exe):
        print("dist/BatteryBar.exe nao encontrado; compile antes (py compilar.py)")
        sys.exit(1)
    dados = open(exe, "rb").read()
    manifesto = {
        "versao": versao,
        "url": ("https://github.com/GabrielbrL23/bateria-na-barra"
                f"/releases/download/v{versao}/BatteryBar.exe"),
        "sha256": hashlib.sha256(dados).hexdigest(),
    }
    from ed25519 import publickey, signature
    sk = open(os.path.join(PASTA, "chave_assinatura.key"), "rb").read()
    mensagem = "{}|{}|{}".format(
        manifesto["versao"], manifesto["url"], manifesto["sha256"]
    ).encode("utf-8")
    manifesto["assinatura"] = signature(mensagem, sk, publickey(sk)).hex()
    with open(os.path.join(PASTA, "versao-exe.json"), "w", encoding="utf-8") as f:
        json.dump(manifesto, f, indent=2)
    print(json.dumps(manifesto, indent=2))


if __name__ == "__main__":
    main()
