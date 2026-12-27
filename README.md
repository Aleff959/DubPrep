# DubPrep

Preparador offline de livros e roteiros para **dublagem por IA** (VoiceStudio / TTS) em **Português Brasileiro (PT-BR)**.

## Principais recursos

- **Interface enxuta e amigável:** foco no essencial (arquivo de entrada, pasta de destino e formato `.md` ou `.txt`), com todas as **Opções avançadas** recolhíveis.
- **Preservação de guias de dublagem:** mantém marcadores `#` e tags `[pause ...]`, `[voice ...]`, `[style ...]`, `[speed ...]` intactos.
- **Limpeza estrutural de PDF/OCR:** remove notas de rodapé, sobrescritos, URLs, e-mails, sumários pontilhados e cabeçalhos/rodapés repetidos.
- **Normalização para fala (PT-BR):**
  - Converte datas, horas, intervalos, moedas (`R$`, `US$`, `€`, `£`, `$`), `%`, `‰`, potências, frações, unidades e ordinais.
  - Converte números decimais com vírgula (`2,80` → `2 vírgula 80`).
  - Resolve numerais romanos por contexto (`Dom Pedro II` → `segundo`, `século XIX` → `dezenove`).
  - Expande abreviações, siglas soletradas vs. faladas, plurais e aplica glossário fonético (`regras_tts.json`).
  - Ajusta ortografia PT-PT → PT-BR e suaviza alongamentos extremos.
- **Dicionário OCR global PT-BR embutido:** aplicado automaticamente como padrão base, com suporte a dicionário extra opcional (`.json`).
- **Segmentação inteligente:** separa diálogos (`—`), une frases partidas e divide blocos longos respeitando o limite de caracteres.
- **Auditoria e fluxo de Pendências IA:** usa o corretor nativo do Windows (`pt-BR`), exporta `Pendencias_IA.json` com contexto (`antes`/`palavra`/`depois`) e reimporta correções em `correcoes_contexto.json`.
- **Comparativo com PDF (HTML):** gera relatório visual para comparar o texto original com o roteiro final.
- **Organização automática:** mantém apenas o arquivo mais recente em `Versão final/` e move versões anteriores para `Versões anteriores/`.

## Como usar

1. Baixe o `DubPrep.exe` na aba **Releases**.
2. Execute o aplicativo (não precisa instalar Python nem bibliotecas externas).
3. Escolha o **Arquivo do livro ou roteiro** (`.txt`, `.md` ou `.pdf`).
4. Confirme a **Pasta de destino** e o formato (`.MD` ou `.TXT`).
5. Clique em **Preparar Roteiro**.
6. Se houver pendências sinalizadas, abra **Pendências IA**, revise com a IA de sua preferência usando o prompt gerado e clique em **Importar IA**.

## Estrutura do projeto

- `dubprep_ui.py` — Interface gráfica principal (Tkinter).
- `dubprep_app.py` — Motor offline de processamento, auditoria e comparativo HTML.
- `build.py` — Script de build automatizado (PyInstaller) e controle de compilação.
- `gerar_dicionario_ocr.py` / `gerar_dicionario_ocr_expandido.py` — Geradores do dicionário OCR PT-BR.
- `AGENTS.md` — Guia técnico para assistentes de IA e colaboradores.

## Compilar a partir do código-fonte

```bash
python dubprep_ui.py
python build.py
```

O executável final será gerado em `dist/DubPrep.exe` (e copiado para a pasta de destino configurada no `build.py`).
