# Vulto for Editors

Aplicativo de Windows para editores de vídeo que atendem clientes de fora. Tudo roda no próprio computador.

## O que faz

- **Edição em fila:** cada cliente guarda os seus moldes. Você escolhe o molde e os vídeos, e o app edita um por vez usando o Claude Code.
- **Ajustes:** peça mudanças em um vídeo pronto. Dá para refazer só o trecho alterado.
- **Entrega:** salva na pasta do cliente e, se quiser, no Google Drive.
- **Prospecção:** procura possíveis clientes no Instagram e organiza os contatos.
- **Calendário:** datas de entrega, inclusive por voz, com aviso antes do dia.
- **Celular:** o app de Android acompanha a fila e manda vídeos para o PC.

## O que precisa

Windows 11, Python 3.12, FFmpeg, Node.js, Claude Code com conta ativa e a skill `vortex-edicao`, que não faz parte deste repositório.

## Rodar

```
python servidor.py
```

## Testar

```
python -B testes/teste.py fila
python -B testes/teste.py resto
```

## Montar o instalador

```
python aplicativo/montar.py PASTA_DO_WEBVIEW2 CAMINHO_DO_ISCC.exe
```

Os dados do app ficam em `~/.vulto-editors`, fora desta pasta. Nunca coloque essa pasta no repositório.
