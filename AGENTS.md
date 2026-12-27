# AGENTS.md — Guia do Projeto DubPrep

Este arquivo orienta assistentes de IA e colaboradores sobre a arquitetura, convenções e fluxo de trabalho do **DubPrep**.

## Visão Geral

O **DubPrep** é um aplicativo desktop Windows (100% offline) para preparar livros e roteiros (`.txt`, `.md`, `.pdf`) para **dublagem por IA** em **Português Brasileiro (PT-BR)**, no formato compatível com **VoiceStudio / TTS**.

- **Versão atual:** `1.0.0`
- **Repositório:** `https://github.com/Aleff959/DubPrep`
- **Empacotamento:** executável único autossuficiente (`DubPrep.exe`) via PyInstaller.

## Estrutura do Repositório

| Arquivo | Função |
| --- | --- |
| `dubprep_ui.py` | **Ponto de entrada da interface gráfica (Tkinter).** Interface enxuta em português com opções avançadas recolhíveis. Reaproveita o motor de `dubprep_app.py`. |
| `dubprep_app.py` | **Motor offline completo** (pipeline de 50 regras em 7 fases): extração de PDF/TXT/MD, limpeza estrutural, normalização PT-BR, dicionário OCR, corretor nativo do Windows, segmentação de blocos, auditoria, exportação/importação de pendências para IA e comparativo HTML com PDF. |
| `build.py` | Script automatizado de build via PyInstaller. Compacta a build anterior em `builds/`, incrementa o número de compilação em `version_state.json`, sincroniza `APP_VERSION` e `APP_BUILD` em `dubprep_app.py`, compila `dubprep_ui.py` como `DubPrep.exe` e gera `update_manifest.json`. |
| `version_state.json` | Estado atual de versão e número de compilação (`version`, `build`, `last_version_bump_date`). |
| `gerar_dicionario_ocr.py` | Gera o dicionário OCR base em PT-BR (`dicionario_ocr_ptbr.json`). |
| `gerar_dicionario_ocr_expandido.py` | Expande o dicionário OCR com variações seguras de erro de digitalização. |
| `Modelfile` | Modelo auxiliar opcional para uso local com Ollama (quando aplicável). |
| `README.md` | Documentação voltada para usuários finais. |

## Padrão de Saída (VoiceStudio / TTS)

Ao preparar um livro ou roteiro, o DubPrep gera arquivos `.md` ou `.txt` seguindo este formato:

- **Cabeçalhos de capítulo:**
  ```markdown
  # Capítulo 1 — Título do Capítulo

  Capítulo 1. Título do Capítulo. [pause 1s]
  ```
- **Tags protegidas (nunca alterar nem remover):** `[pause ...]`, `[voice ...]`, `[style ...]`, `[speed ...]`.
- **Divisores de cena:** convertidos para `[pause 1.5s]`.
- **Fluxo de leitura:** sem notas de rodapé, marcadores sobrescritos (`[a]`, `[1]`), URLs, e-mails, sumários pontilhados ou cabeçalhos/rodapés repetidos.
- **Blocos:** frases partidas são unidas e blocos longos são quebrados respeitando o limite configurável de caracteres (padrão `780`).

## Fluxo de Trabalho com Pendências para IA

1. Durante o processamento, a auditoria utiliza o corretor nativo do Windows (`pt-BR`) para sinalizar palavras suspeitas que não foram resolvidas automaticamente.
2. O app exporta `Pendencias_IA.json` (com trecho `antes`, `palavra`, `depois`, `contexto` e `sugestoes_windows`) e `Pendencias_IA_prompt.txt` na pasta `Pendências IA/` do livro.
3. O usuário envia o JSON para uma IA de sua preferência usando o prompt gerado; a IA preenche apenas o campo `correcao` (`""` apaga ruído de OCR, `null` ignora).
4. Pelo botão **Importar IA**, o app lê o JSON de volta e grava as correções em `correcoes_contexto.json`, aplicando-as **apenas no contexto correspondente** na próxima geração.

## Estrutura de Pastas Geradas por Livro

Dentro da pasta de destino configurada pelo usuário:

```text
<pasta_destino>/
├── Armazenamento dos arquivos/
│   └── <nome_do_livro>/
│       ├── Versão final/          # Sempre contém apenas a versão mais recente
│       ├── Versões anteriores/    # Histórico automático com timestamp
│       └── Pendências IA/         # Pendencias_IA.json e Pendencias_IA_prompt.txt
├── regras_tts.json                # Glossário fonético e regras de siglas/TTS
├── dicionario_ocr_ptbr.json       # Dicionário OCR global PT-BR
└── correcoes_contexto.json        # Correções de contexto importadas da IA
```

## Como Executar e Compilar

```bash
# Executar em desenvolvimento
python dubprep_ui.py

# Compilar DubPrep.exe (mantém a versão atual e incrementa Comp. X)
python build.py

# Compilar com incremento de versão (patch | minor | major)
python build.py --bump patch
```

## Convenções Importantes

- **Interface e código em Português (PT-BR):** manter mensagens, botões e logs claros e concisos.
- **Sem menções a versões antigas ou codinomes:** o aplicativo é apenas **DubPrep**.
- **Versionamento:** manter a versão em `1.0.0` (incrementando apenas `Comp. X`) até que o usuário peça explicitamente um novo release.
- **Preservação de dados:** ao reprocessar um livro, mover automaticamente o arquivo anterior de `Versão final/` para `Versões anteriores/`.
- **Caminhos longos no Windows:** evitar nomes de arquivo excessivamente longos para não atingir o limite `MAX_PATH` (260 caracteres).
