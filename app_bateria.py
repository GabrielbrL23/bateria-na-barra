#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bateria na Barra — v2.0.1

Mostra a bateria dos perifericos sem fio na area de notificacao do
Windows (ao lado do relogio), um icone por dispositivo com a
porcentagem desenhada, e um painel com os detalhes e configuracoes:

  - Teclado Basike-309B (260D:0042): consulta Togran a cada 60 s.
  - Mouse Attack Shark X11 (1D57:FA60): escuta os quadros que o
    receptor transmite sozinho a cada ~2 s.
  - Headset Havit Fuxi H3 (040B:0897): ainda sem leitura conhecida;
    aparece como "?" cinza ate descobrirmos o caminho.

Atualizacao automatica: se "url_atualizacao" estiver preenchida no
config.json (ao lado deste arquivo), o app verifica ao abrir se ha
versao nova no endereco configurado (um versao.json publicado, por
exemplo, num repositorio do GitHub), baixa o app_bateria.py novo,
confere a assinatura SHA-256, guarda backup da versao anterior e
reinicia sozinho. Sem URL configurada, nada e baixado.

Uso no Windows:
    py -m pip install hidapi pystray pillow
    py app_bateria.py

Somente leitura de bateria; nenhum comando de configuracao e enviado
aos dispositivos.
"""

import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

import hid
import pystray
from PIL import Image, ImageDraw, ImageFont

VERSAO = "2.0.1"
MOUSE = (0x1D57, 0xFA60)
TECLADO = (0x260D, 0x0042)
INTERVALO_TECLADO = 60  # segundos entre consultas ao teclado
PASTA = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_CONFIG = os.path.join(PASTA, "config.json")

config = {
    "limite_alerta": 20,
    "iniciar_com_windows": False,
    "url_atualizacao": "",
}
status_atualizacao = "Atualizações automáticas desligadas (sem URL no config.json)."
painel_solicitado = threading.Event()


def carregar_config():
    try:
        with open(ARQUIVO_CONFIG, encoding="utf-8") as f:
            config.update(json.load(f))
    except (OSError, ValueError):
        pass


def salvar_config():
    try:
        with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except OSError:
        pass


class Estado:
    def __init__(self, nome, rotulo):
        self.nome = nome
        self.rotulo = rotulo  # letra pequena no icone: T, M, F
        self.porcentagem = None  # None = sem leitura
        self.carregando = False
        self.alertado = False
        self.icone = None


teclado = Estado("Teclado Basike-309B", "T")
mouse = Estado("Mouse Attack Shark X11", "M")
headset = Estado("Headset Havit Fuxi H3", "F")
DISPOSITIVOS = [teclado, mouse, headset]


def cor_do_nivel(pct):
    if pct is None:
        return (110, 110, 110)  # cinza: sem leitura
    if pct <= config["limite_alerta"]:
        return (220, 53, 53)  # vermelho
    if pct <= 40:
        return (240, 165, 0)  # ambar
    return (46, 160, 67)  # verde


def desenhar_icone(estado):
    """Icone 64x64: fundo arredondado colorido, % grande, letra do aparelho."""
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(img)
    desenho.rounded_rectangle([1, 1, 62, 62], radius=14, fill=cor_do_nivel(estado.porcentagem))
    texto = "?" if estado.porcentagem is None else str(estado.porcentagem)
    tamanho = 34 if len(texto) <= 2 else 26
    try:
        fonte = ImageFont.truetype("arialbd.ttf", tamanho)
        fonte_letra = ImageFont.truetype("arialbd.ttf", 16)
    except OSError:
        fonte = ImageFont.load_default()
        fonte_letra = fonte
    desenho.text((32, 27), texto, font=fonte, fill="white", anchor="mm")
    desenho.text((32, 52), estado.rotulo, font=fonte_letra, fill="white", anchor="mm")
    return img


def redesenhar(estado):
    if estado.icone is None:
        return
    estado.icone.icon = desenhar_icone(estado)
    if estado.porcentagem is None:
        estado.icone.title = f"{estado.nome}: sem leitura"
    else:
        extra = " (carregando)" if estado.carregando else ""
        estado.icone.title = f"{estado.nome}: {estado.porcentagem}%{extra}"


def atualizar(estado, porcentagem, carregando=False):
    estado.porcentagem = porcentagem
    estado.carregando = carregando
    redesenhar(estado)
    limite = config["limite_alerta"]
    if porcentagem is not None and porcentagem <= limite and not carregando:
        if not estado.alertado and estado.icone is not None:
            estado.alertado = True
            try:
                estado.icone.notify(
                    f"{estado.nome} esta com {porcentagem}% de bateria.",
                    "Bateria baixa",
                )
            except Exception:
                pass
    elif porcentagem is None or porcentagem > limite + 5 or carregando:
        estado.alertado = False


# ---------- Mouse: escuta continua dos quadros do receptor ----------

def abrir_colecao(vid, pid, usage_page, usage=None):
    for d in hid.enumerate(vid, pid):
        if d.get("usage_page") != usage_page:
            continue
        if usage is not None and d.get("usage") != usage:
            continue
        dev = hid.device()
        dev.open_path(d["path"])
        return dev
    return None


def vigiar_mouse():
    while True:
        try:
            dev = abrir_colecao(*MOUSE, usage_page=0x000A)
            if dev is None:
                atualizar(mouse, None)
                time.sleep(10)
                continue
            ultimo_quadro = time.time()
            while True:
                dados = dev.read(64, 1000)
                if dados and len(dados) >= 5 and dados[0] == 0x03 and dados[2] in (0x40, 0x41):
                    ultimo_quadro = time.time()
                    estado_byte, nivel = dados[3], dados[4]
                    if nivel <= 100:
                        atualizar(mouse, nivel, carregando=estado_byte == 3)
                elif time.time() - ultimo_quadro > 30:
                    # Mouse desligado ou dormindo: nao fingir leitura atual.
                    atualizar(mouse, None)
                    ultimo_quadro = time.time()
        except OSError:
            atualizar(mouse, None)
            time.sleep(5)


# ---------- Teclado: consulta Togran periodica ----------

def togran_query(dev, slot, tamanho, classe, comando):
    req = [0x0A, (slot << 4) & 0xFF, tamanho, classe, comando] + [0] * 60
    dev.send_feature_report(req)
    for _ in range(15):
        time.sleep(0.03)
        resp = dev.get_feature_report(0x0A, 65)
        if len(resp) >= 11 and (resp[1] & 0x0F) == 2 and resp[3] == classe and resp[4] == comando:
            return resp
    return None


def ler_teclado():
    """Devolve (porcentagem, carregando) ou None se nao conseguiu ler."""
    candidatos = [
        d["path"]
        for d in hid.enumerate(*TECLADO)
        if d.get("usage_page") == 0x000C and d.get("usage") == 0x0001
    ]
    for caminho in candidatos:
        dev = None
        try:
            dev = hid.device()
            dev.open_path(caminho)
            lista = togran_query(dev, slot=0, tamanho=6, classe=0x00, comando=0xA0)
            if lista is None:
                continue
            quantidade = lista[7]
            for slot in range(1, min(quantidade, 5) + 1):
                entrada = lista[8 + (slot - 1) * 3: 8 + slot * 3]
                if not entrada or entrada[0] == 0:
                    continue
                bat = togran_query(dev, slot=slot, tamanho=4, classe=0x07, comando=0x80)
                if bat is None:
                    continue
                status, nivel, maximo = bat[7], bat[8], bat[9] or 100
                if nivel <= maximo:
                    return (nivel * 100 // maximo, status == 1)
        except OSError:
            continue
        finally:
            if dev is not None:
                try:
                    dev.close()
                except Exception:
                    pass
    return None


def vigiar_teclado():
    while True:
        leitura = ler_teclado()
        if leitura is None:
            atualizar(teclado, None)
            time.sleep(15)
        else:
            atualizar(teclado, leitura[0], carregando=leitura[1])
            time.sleep(INTERVALO_TECLADO)


# ---------- Atualizacao automatica ----------

def comparar_versoes(a, b):
    """Compara '2.0.0' com '2.1.0': devolve -1, 0 ou 1."""
    pa = [int(x) for x in str(a).split(".")]
    pb = [int(x) for x in str(b).split(".")]
    pa += [0] * (len(pb) - len(pa))
    pb += [0] * (len(pa) - len(pb))
    return (pa > pb) - (pa < pb)


def baixar(url):
    if not url.startswith("https://"):
        raise ValueError("URL de atualização precisa ser https://")
    pedido = urllib.request.Request(url, headers={"User-Agent": "BateriaNaBarra"})
    with urllib.request.urlopen(pedido, timeout=20) as resposta:
        return resposta.read()


def verificar_atualizacao():
    """Verifica, baixa, confere e instala a versao nova, se houver.

    O endereco em config["url_atualizacao"] deve apontar para um
    versao.json no formato:
        {"versao": "2.1.0", "url": "https://.../app_bateria.py",
         "sha256": "<assinatura do arquivo>"}
    """
    global status_atualizacao
    url_manifesto = (config.get("url_atualizacao") or "").strip()
    if not url_manifesto:
        status_atualizacao = "Atualizações automáticas desligadas (sem URL no config.json)."
        return
    try:
        status_atualizacao = "Verificando atualizações..."
        manifesto = json.loads(baixar(url_manifesto).decode("utf-8"))
        nova = str(manifesto["versao"])
        if comparar_versoes(nova, VERSAO) <= 0:
            status_atualizacao = f"Você já está na versão mais nova ({VERSAO})."
            return
        status_atualizacao = f"Baixando a versão {nova}..."
        codigo = baixar(str(manifesto["url"]))
        assinatura = hashlib.sha256(codigo).hexdigest()
        if assinatura.lower() != str(manifesto["sha256"]).lower():
            status_atualizacao = "Atualização recusada: assinatura não confere."
            return
        compile(codigo.decode("utf-8"), "app_bateria.py", "exec")  # nao instala codigo quebrado
        caminho = os.path.abspath(__file__)
        with open(caminho + ".bak", "wb") as f:
            with open(caminho, "rb") as atual:
                f.write(atual.read())
        with open(caminho, "wb") as f:
            f.write(codigo)
        status_atualizacao = f"Versão {nova} instalada. Reiniciando..."
        for estado in DISPOSITIVOS:
            if estado.icone is not None:
                try:
                    estado.icone.notify(
                        f"Bateria na Barra atualizado para a versão {nova}.",
                        "Atualização instalada",
                    )
                except Exception:
                    pass
                break
        time.sleep(2)
        subprocess.Popen([sys.executable, caminho])
        os._exit(0)
    except Exception as e:
        status_atualizacao = f"Não consegui verificar atualizações: {e}"


# ---------- Iniciar com o Windows ----------

def aplicar_iniciar_com_windows(ativar):
    try:
        import winreg
    except ImportError:
        return False
    chave = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, chave, 0, winreg.KEY_SET_VALUE) as k:
            if ativar:
                pythonw = sys.executable.replace("python.exe", "pythonw.exe")
                comando = f'"{pythonw}" "{os.path.abspath(__file__)}"'
                winreg.SetValueEx(k, "BateriaNaBarra", 0, winreg.REG_SZ, comando)
            else:
                try:
                    winreg.DeleteValue(k, "BateriaNaBarra")
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False


# ---------- Painel (interface) ----------

def criar_painel():
    import tkinter as tk

    raiz = tk.Tk()
    raiz.title(f"Bateria na Barra — v{VERSAO}")
    raiz.configure(bg="#1e1e1e")
    raiz.geometry("380x520")
    raiz.resizable(False, False)
    raiz.protocol("WM_DELETE_WINDOW", raiz.withdraw)  # fechar esconde; sai pelo icone

    tk.Label(raiz, text="Bateria na Barra", font=("Segoe UI", 16, "bold"),
             bg="#1e1e1e", fg="white").pack(pady=(14, 2))
    tk.Label(raiz, text=f"versão {VERSAO}", font=("Segoe UI", 9),
             bg="#1e1e1e", fg="#999999").pack(pady=(0, 10))

    rotulos = {}
    for estado in DISPOSITIVOS:
        quadro = tk.Frame(raiz, bg="#2a2a2a")
        quadro.pack(fill="x", padx=16, pady=5)
        tk.Label(quadro, text=estado.nome, font=("Segoe UI", 11),
                 bg="#2a2a2a", fg="white").pack(side="left", padx=12, pady=10)
        rotulo = tk.Label(quadro, text="—", font=("Segoe UI", 18, "bold"),
                          bg="#2a2a2a", fg="#999999")
        rotulo.pack(side="right", padx=12)
        rotulos[estado.rotulo] = rotulo

    # Configuracoes
    tk.Label(raiz, text="Configurações", font=("Segoe UI", 12, "bold"),
             bg="#1e1e1e", fg="white").pack(pady=(16, 4))

    linha_limite = tk.Frame(raiz, bg="#1e1e1e")
    linha_limite.pack(fill="x", padx=16)
    tk.Label(linha_limite, text="Alertar abaixo de:", font=("Segoe UI", 10),
             bg="#1e1e1e", fg="white").pack(side="left")
    var_limite = tk.IntVar(value=config["limite_alerta"])
    tk.Scale(linha_limite, from_=5, to=50, orient="horizontal", variable=var_limite,
             bg="#1e1e1e", fg="white", highlightthickness=0, length=140).pack(side="right")

    var_iniciar = tk.BooleanVar(value=config["iniciar_com_windows"])
    tk.Checkbutton(raiz, text="Iniciar com o Windows", variable=var_iniciar,
                   font=("Segoe UI", 10), bg="#1e1e1e", fg="white",
                   selectcolor="#2a2a2a", activebackground="#1e1e1e",
                   activeforeground="white").pack(anchor="w", padx=16, pady=4)

    tk.Label(raiz, text="URL de atualização (versao.json):", font=("Segoe UI", 10),
             bg="#1e1e1e", fg="white").pack(anchor="w", padx=16)
    var_url = tk.StringVar(value=config["url_atualizacao"])
    tk.Entry(raiz, textvariable=var_url, font=("Segoe UI", 9),
             bg="#2a2a2a", fg="white", insertbackground="white").pack(
                 fill="x", padx=16, pady=2)

    rotulo_status = tk.Label(raiz, text=status_atualizacao, font=("Segoe UI", 9),
                             bg="#1e1e1e", fg="#999999", wraplength=348, justify="left")
    rotulo_status.pack(anchor="w", padx=16, pady=(8, 2))

    def salvar():
        config["limite_alerta"] = int(var_limite.get())
        config["iniciar_com_windows"] = bool(var_iniciar.get())
        config["url_atualizacao"] = var_url.get().strip()
        salvar_config()
        aplicar_iniciar_com_windows(config["iniciar_com_windows"])
        for estado in DISPOSITIVOS:
            redesenhar(estado)

    def atualizar_agora():
        salvar()
        threading.Thread(target=verificar_atualizacao, daemon=True).start()

    linha_botoes = tk.Frame(raiz, bg="#1e1e1e")
    linha_botoes.pack(pady=10)
    tk.Button(linha_botoes, text="Salvar configurações", command=salvar,
              font=("Segoe UI", 10)).pack(side="left", padx=6)
    tk.Button(linha_botoes, text="Verificar atualizações", command=atualizar_agora,
              font=("Segoe UI", 10)).pack(side="left", padx=6)

    contador = [0]

    def refrescar():
        for estado in DISPOSITIVOS:
            rotulo = rotulos[estado.rotulo]
            if estado.porcentagem is None:
                rotulo.config(text="sem leitura", font=("Segoe UI", 12, "bold"), fg="#999999")
            else:
                extra = " ⚡" if estado.carregando else ""
                r, g, b = cor_do_nivel(estado.porcentagem)
                rotulo.config(text=f"{estado.porcentagem}%{extra}",
                              font=("Segoe UI", 18, "bold"), fg=f"#{r:02x}{g:02x}{b:02x}")
        rotulo_status.config(text=status_atualizacao)
        if painel_solicitado.is_set():
            painel_solicitado.clear()
            raiz.deiconify()
            raiz.lift()
        contador[0] += 1
        if contador[0] % 3 == 0:
            # Redesenha os icones: a primeira leitura pode chegar antes de
            # o Windows registrar o icone, e a atualizacao se perderia.
            for estado in DISPOSITIVOS:
                redesenhar(estado)
        raiz.after(1000, refrescar)

    raiz.after(1000, refrescar)
    raiz.withdraw()  # comeca escondido; abre pelo icone da bandeja
    return raiz


# ---------- Bandeja e entrada ----------

def abrir_painel(_icone=None, _item=None):
    painel_solicitado.set()


def sair(_icone=None, _item=None):
    for estado in DISPOSITIVOS:
        if estado.icone is not None:
            estado.icone.stop()
    os._exit(0)


def ja_esta_rodando():
    """True se outra copia do app ja esta aberta (evita icones duplicados
    ao clicar no atalho da area de trabalho com o app ja rodando)."""
    if sys.platform != "win32":
        return False
    import ctypes

    ctypes.windll.kernel32.CreateMutexW(None, False, "BateriaNaBarraMutex")
    return ctypes.windll.kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS


def main():
    if ja_esta_rodando():
        print("Bateria na Barra ja esta rodando (olhe os icones ao lado do relogio).")
        return
    carregar_config()
    menu = pystray.Menu(
        pystray.MenuItem("Abrir painel", abrir_painel, default=True),
        pystray.MenuItem(
            "Verificar atualizações",
            lambda _i, _it: threading.Thread(
                target=verificar_atualizacao, daemon=True).start(),
        ),
        pystray.MenuItem("Sair", sair),
    )
    for estado in DISPOSITIVOS:
        estado.icone = pystray.Icon(
            estado.rotulo,
            desenhar_icone(estado),
            f"{estado.nome}: lendo...",
            menu,
        )
        estado.icone.run_detached()
    threading.Thread(target=vigiar_mouse, daemon=True).start()
    threading.Thread(target=vigiar_teclado, daemon=True).start()
    threading.Thread(target=verificar_atualizacao, daemon=True).start()
    print(f"Bateria na Barra v{VERSAO} rodando. Clique num icone para abrir o painel.")
    painel = criar_painel()
    painel.mainloop()


if __name__ == "__main__":
    main()
