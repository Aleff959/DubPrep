# DubPrep

Preparador offline de roteiros e livros para **dublagem por IA** (VoiceStudio / TTS) em **Português Brasileiro (PT-BR)**.

## Principais recursos

- **Preservação de guias:** Mantém marcadores `#` e tags `[pause ...]` intactos.
- **Limpeza estrutural de PDF/OCR:** Remove notas de rodapé, sobrescritos, URLs, e-mails, sumários pontilhados e cabeçalhos repetidos.
- **Normalização para fala (PT-BR):**
  - Converte datas, horas, intervalos, moedas (`R$`, `US$`, `€`, `£`, `$`), `%`, `‰`, potências, frações, unidades e ordinais.
  - Converte números decimais com vírgula (`2,80` → `2 vírgula 80`).
  - Resolve numerais romanos por contexto (`Dom Pedro II` → `segundo`, `século XIX` → `dezenove`).
  - Expande abreviações, siglas soletradas vs. faladas, plurais e aplica glossário fonético (`regras_tts.json`).
  - Ajusta ortografia PT-PT → PT-BR e suaviza alongamentos extremos.
- **Dicionário OCR global PT-BR embutido:** `872` regras seguras aplicadas automaticamente como padrão base.
- **Dicionário / patches extra opcional (`.json`):** Permite carregar regras específicas para qualquer livro.
- **Segmentação inteligente:** Separa diálogos (`—`), une frases partidas e divide blocos longos respeitando o limite de caracteres.
- **Auditoria e corretor nativo:** Detecta alfabetos não PT-BR por bloco (`Pxxx`), verifica aspas/parênteses, repetições e usa o corretor ortográfico nativo do Windows (`pt-BR`).
- **Organização automática:** Entrega o arquivo final (`.txt` ou `.md`) dentro de `Versão final` e move a versão anterior para a pasta base.

## Uso

1. Baixe o `DubPrep.exe` na aba **Releases**.
2. Execute o aplicativo (não precisa instalar Python nem bibliotecas externas).
3. Escolha o arquivo de entrada, a pasta base de saída e clique em **▶ Gerar Roteiro Final (.TXT / .MD)**.
