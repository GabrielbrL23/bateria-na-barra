# Bateria na Barra — interface e atualização automática

## O que a v2.0.0 traz

- **Painel**: clique num ícone da bandeja (ou botão direito → Abrir painel)
  para ver teclado, mouse e fone com a porcentagem grande e colorida.
  Fechar o painel só esconde; para sair de vez, botão direito → Sair.
- **Configurações** (salvas em `config.json`, ao lado do app):
  limite do alerta de bateria baixa, iniciar com o Windows e a URL de
  atualização.
- **Atualização automática**: ao abrir (e pelo botão "Verificar
  atualizações"), o app consulta um `versao.json` publicado na internet.
  Se houver versão nova, baixa o `app_bateria.py`, confere a assinatura
  SHA-256, guarda backup da versão anterior (`app_bateria.py.bak`) e
  reinicia sozinho. Sem URL configurada, nada é baixado.

## Para ligar a atualização automática (uma vez só)

O app precisa de um lugar público para buscar as versões. O caminho
mais simples é um repositório público no GitHub:

1. Criar conta no GitHub (se ainda não tiver) e um repositório público
   chamado, por exemplo, `bateria-na-barra`.
2. Subir para ele dois arquivos: `app_bateria.py` e `versao.json`
   (o `versao.json` é gerado pelo `gerar_versao.py`, abaixo).
3. No painel do app, colar a URL do `versao.json` no formato:
   `https://raw.githubusercontent.com/SEU-USUARIO/bateria-na-barra/main/versao.json`
4. Salvar configurações. Pronto: daí em diante, cada versão nova
   publicada no repositório chega sozinha no PC.

## Para publicar uma versão nova

1. Alterar o `app_bateria.py` e subir o número em `VERSAO = "x.y.z"`.
2. Rodar: `py gerar_versao.py https://raw.githubusercontent.com/SEU-USUARIO/bateria-na-barra/main`
   (isso regenera o `versao.json` com a nova versão e assinatura).
3. Subir `app_bateria.py` e `versao.json` atualizados para o repositório.
4. Na próxima abertura, o app no PC detecta, baixa, confere e reinicia.

## Segurança

- Só baixa de endereços `https://`.
- Só instala se a assinatura SHA-256 do arquivo baixado bater com a do
  `versao.json` e se o código compilar sem erro.
- Mantém `app_bateria.py.bak` com a versão anterior.
- O repositório é público: não colocar nada pessoal nele (o código não
  contém dados pessoais; o `config.json` fica só no PC).
