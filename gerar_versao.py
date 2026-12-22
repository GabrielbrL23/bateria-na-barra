#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera o versao.json que o app consulta para se atualizar sozinho.

Uso (na pasta do projeto, a cada nova versao publicada):
    py gerar_versao.py https://raw.githubusercontent.com/SEU-USUARIO/bateria-na-barra/main

Ele le a VERSAO de dentro do app_bateria.py, calcula a assinatura
SHA-256 do arquivo e escreve versao.json apontando para
<endereco-base>/app_bateria.py. Depois e so subir os dois arquivos
(app_bateria.py e versao.json) para o repositorio.
"""

import hashlib
import json
import os
import re
import sys

PASTA = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(PASTA, "app_bateria.py")


def main():
    if len(sys.argv) < 2:
        print("Uso: py gerar_versao.py <endereco-base-do-repositorio>")
        print("Ex.: py gerar_versao.py https://raw.githubusercontent.com/usuario/bateria-na-barra/main")
        sys.exit(1)
    base = sys.argv[1].rstrip("/")
    with open(APP, "rb") as f:
        codigo = f.read()
    achado = re.search(rb'VERSAO\s*=\s*"([^"]+)"', codigo)
    if not achado:
        print("Nao encontrei VERSAO no app_bateria.py")
        sys.exit(1)
    manifesto = {
        "versao": achado.group(1).decode(),
        "url": f"{base}/app_bateria.py",
        "sha256": hashlib.sha256(codigo).hexdigest(),
    }
    with open(os.path.join(PASTA, "versao.json"), "w", encoding="utf-8") as f:
        json.dump(manifesto, f, indent=2)
    print("versao.json gerado:")
    print(json.dumps(manifesto, indent=2))
    print(f"\nURL para colar no painel do app: {base}/versao.json")


if __name__ == "__main__":
    main()
