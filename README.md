<p align="center">
  <img src="batterybar-logo.png" width="128" alt="Logo do BatteryBar">
</p>

<h1 align="center">BatteryBar</h1>

<p align="center">
  A porcentagem da bateria dos seus periféricos sem fio, direto na barra
  de tarefas do Windows — sem abrir o software de cada marca.
</p>

<p align="center">
  <img src="painel-principal.png" width="360" alt="Tela principal do BatteryBar">
  <img src="painel-configuracoes.png" width="360" alt="Tela de configurações do BatteryBar">
</p>

## O que ele faz

- **Um ícone por dispositivo** na área de notificação (ao lado do
  relógio), com a porcentagem desenhada e cores por nível: verde,
  âmbar e vermelho.
- **Painel** ao clicar num ícone: logo da marca, modelo, porcentagem
  grande e barra de bateria de cada periférico.
- **Alerta de bateria baixa** por notificação do Windows quando um
  dispositivo cruza o limite que você escolher — com som opcional,
  repetição programável e ícone piscando em alerta.
- **Aviso de carga completa** quando um dispositivo chega a 100%
  carregando.
- **Tela de configurações** na própria janela, cada opção com um
  "?" que explica o que ela faz ao passar o mouse.
- **Inicia com o Windows** (opcional) e cria atalho na área de
  trabalho com a logo do programa.
- **Atualização automática assinada** (veja a seção de segurança).
- **Leve em segundo plano**: parado, fica praticamente em 0% de CPU;
  só redesenha ícone quando a porcentagem muda e consulta o teclado
  uma vez por minuto.

## Dispositivos testados

Testados de verdade, nos receptores 2.4 GHz, um por um:

| Dispositivo | Receptor | Resultado |
|---|---|---|
| Teclado Basike BA-KEY309B | `260d:0042` (Dareu/Togran) | ✅ **Funcionou** — a porcentagem é lida por consulta HID (feature report Togran) a cada 60 s, incluindo indicação de carregamento |
| Mouse Attack Shark X11 | `1d57:fa60` | ✅ **Funcionou** — o receptor transmite quadros de status a cada ~2 s com a porcentagem e o estado (na bateria, carregando, cheio) |
| Headset Havit Fuxi H3 | `040b:0897` (XiiSound) | ❌ **Não funcionou** — esse receptor não expõe a bateria no modo 2.4 GHz: ele não transmite a porcentagem, não responde a leitura direta e nem o software oficial da Havit mostra a bateria dessa plataforma. O fone aparece no painel como "sem leitura" |

O programa **só lê** a bateria: nenhum comando de configuração é
enviado aos dispositivos.

## Instalação

Baixe o **`BatteryBar.exe`** na
[página de releases](https://github.com/GabrielbrL23/bateria-na-barra/releases)
e abra. Só isso: é um executável portátil de um arquivo só — não
precisa instalar nada, nem Python. Requer Windows 10/11.

Na primeira abertura ele cria o atalho **BatteryBar** na área de
trabalho. No painel, marque **Iniciar com o Windows** para ele abrir
sozinho ao ligar o PC. As atualizações chegam sozinhas, assinadas
digitalmente (veja a seção de segurança).

> Como o executável não tem assinatura comercial de código, o Windows
> SmartScreen pode mostrar um aviso na primeira abertura ("O Windows
> protegeu o seu PC"). Clique em **Mais informações → Executar assim
> mesmo**. O código-fonte completo está neste repositório.

<details>
<summary>Rodar pelo código-fonte (opcional)</summary>

Requer Python 3.12+:

```powershell
winget install -e --id Python.Python.3.12
py -m pip install hidapi pystray pillow
py app_bateria.py
```

Para compilar o executável portátil: `py compilar.py`
(gera `dist/BatteryBar.exe`).
</details>

## Atualização automática e segurança

O app verifica novas versões neste repositório e se atualiza sozinho,
com as seguintes proteções:

- Só baixa de `raw.githubusercontent.com/GabrielbrL23/bateria-na-barra`,
  sempre via HTTPS, com limite de tamanho.
- Cada versão publicada tem um manifesto (`versao.json`) **assinado
  digitalmente (Ed25519)**. O app traz a chave pública embutida e
  **recusa qualquer atualização sem assinatura válida** — ou seja,
  mesmo que alguém invada este repositório, sem a chave privada (que
  nunca fica no GitHub) não consegue fazer o app instalar código
  malicioso.
- O arquivo baixado ainda é conferido por SHA-256 contra o manifesto
  assinado, testado quanto à sintaxe antes de instalar, e a versão
  anterior fica guardada em `app_bateria.py.bak`.

## Como funciona por dentro

Um único arquivo Python (`app_bateria.py`): `hidapi` para falar com os
receptores, `pystray` + Pillow para os ícones da bandeja e `tkinter`
para o painel. As logos das marcas e a logo do programa vão embutidas
no próprio arquivo, para a atualização continuar sendo um arquivo só.

Para publicar uma nova versão: ajuste `VERSAO` no app, rode
`py gerar_versao.py https://raw.githubusercontent.com/GabrielbrL23/bateria-na-barra/main`
(assina o manifesto com a chave privada local) e suba
`app_bateria.py` + `versao.json`.

## Licença

[MIT](LICENSE) — use, modifique e compartilhe à vontade, mantendo o
aviso de copyright.
