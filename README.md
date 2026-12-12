---
title: Clonagem de Voz
emoji: 🎙️
colorFrom: green
colorTo: blue
sdk: docker
app_port: 8501
pinned: false
short_description: Clonagem de voz em português com XTTS-v2 e Streamlit
---

# Clonagem de Voz

Aplicação web em [Streamlit](https://streamlit.io) que clona uma voz a partir de uma amostra curta e lê um texto em português com essa voz, usando o modelo [XTTS-v2](https://huggingface.co/coqui/XTTS-v2) (biblioteca [coqui-tts](https://github.com/idiap/coqui-ai-TTS)).

Projeto da disciplina FIC - Introdução ao Aprendizado de Máquina (IFCE).

> O bloco YAML no topo deste arquivo é a configuração do Hugging Face Spaces.

## Como funciona

1. O usuário envia um arquivo de áudio (WAV, MP3, OGG, FLAC ou M4A) ou grava a voz pelo microfone.
2. A amostra é convertida para WAV mono a 22,05 kHz, os silêncios das pontas são removidos e ela é recortada em até 30 segundos.
3. O XTTS-v2 extrai as características da voz de referência (*speaker embedding*) e sintetiza o texto digitado em português.
4. O resultado pode ser ouvido no navegador e baixado em WAV.

Dicas para uma boa clonagem: de 6 a 30 segundos de fala natural, uma única pessoa falando, sem música nem ruído de fundo.

## Executar localmente

Requer Python 3.10 a 3.12 (recomendado: 3.11) e cerca de 4 GB de RAM livres.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Na primeira geração o modelo (cerca de 1,8 GB) é baixado automaticamente.

## Deploy no Hugging Face Spaces

O app é hospedado em um Space do Hugging Face com SDK Docker (CPU gratuita, 16 GB de RAM). O [Dockerfile](Dockerfile) instala as dependências e baixa o modelo durante o build.

O GitHub é a fonte do código: o workflow [sync-hf-space.yml](.github/workflows/sync-hf-space.yml) envia cada push da branch `main` para o Space.

Configuração inicial (uma vez):

1. Crie um Space em [huggingface.co/new-space](https://huggingface.co/new-space) com **SDK: Docker**, template **Blank** e hardware **CPU basic (free)**.
2. Crie um token de acesso com permissão **Write** em [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens).
3. No GitHub, em **Settings → Secrets and variables → Actions**:
   - crie o secret `HF_TOKEN` com o token;
   - crie a variável `HF_SPACE` com `<usuario-hf>/<nome-do-space>`.
4. Rode o workflow em **Actions → Sincronizar com Hugging Face Space → Run workflow** (ou faça um push na `main`).

### Por que não o Streamlit Community Cloud?

O plano gratuito do Streamlit Community Cloud tem cerca de 2,7 GB de RAM. O carregamento do XTTS-v2 ultrapassa esse limite e o app é encerrado.

### Limitações conhecidas

- A CPU gratuita é lenta para o XTTS-v2: cada geração leva de 30 segundos a alguns minutos.
- O texto é limitado a 500 caracteres para manter o tempo de resposta aceitável.
- Spaces gratuitos hibernam após um período sem uso; o primeiro acesso depois disso demora para iniciar.

## Licença e ética

O modelo XTTS-v2 é distribuído sob a [Coqui Public Model License](https://coqui.ai/cpml), que **não permite uso comercial**. Use a clonagem somente com a voz de quem autorizou explicitamente; o app exige essa confirmação antes de gerar o áudio.
