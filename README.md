# Clonagem de Voz

Aplicação web em [Streamlit](https://streamlit.io) que clona uma voz a partir de uma amostra curta e lê um texto em português com essa voz, usando o modelo [XTTS-v2](https://huggingface.co/coqui/XTTS-v2) (biblioteca [coqui-tts](https://github.com/idiap/coqui-ai-TTS)).

Projeto da disciplina FIC - Introdução ao Aprendizado de Máquina (IFCE).

## Como funciona

1. O usuário envia um arquivo de áudio (WAV, MP3, OGG, FLAC ou M4A) ou grava a voz pelo microfone.
2. A amostra é convertida para WAV mono a 22,05 kHz, os silêncios das pontas são removidos e ela é recortada em até 30 segundos.
3. O XTTS-v2 extrai as características da voz de referência (*speaker embedding*) e sintetiza o texto digitado em português.
4. O resultado pode ser ouvido no navegador e baixado em WAV.

Dicas para uma boa clonagem: de 6 a 30 segundos de fala natural, uma única pessoa falando, sem música nem ruído de fundo.

## Executar localmente

Requer Python 3.10 a 3.12 (recomendado: 3.11).

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Na primeira geração o modelo (cerca de 1,8 GB) é baixado automaticamente.

## Deploy no Streamlit Community Cloud

1. Acesse [share.streamlit.io](https://share.streamlit.io) e conecte sua conta do GitHub.
2. Clique em **Create app**, escolha este repositório, a branch `main` e o arquivo `streamlit_app.py`.
3. Em **Advanced settings**, selecione **Python 3.11**.
4. Clique em **Deploy**.

### Limitações conhecidas

- O plano gratuito roda só em CPU e tem cerca de 2,7 GB de RAM. O XTTS-v2 fica perto desse limite: a síntese leva de 30 segundos a alguns minutos, e o app pode reiniciar por falta de memória.
- O texto é limitado a 500 caracteres para manter o tempo de resposta aceitável.

## Licença e ética

O modelo XTTS-v2 é distribuído sob a [Coqui Public Model License](https://coqui.ai/cpml), que **não permite uso comercial**. Use a clonagem somente com a voz de quem autorizou explicitamente; o app exige essa confirmação antes de gerar o áudio.
