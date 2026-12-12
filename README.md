# Clonagem de Voz

Aplicação web em [Streamlit](https://streamlit.io) que clona uma voz a partir de uma amostra curta e lê um texto em português com essa voz, usando o modelo [XTTS-v2](https://huggingface.co/coqui/XTTS-v2).

Projeto da disciplina FIC - Introdução ao Aprendizado de Máquina (IFCE).

**Acesse o app:** https://clonagem-de-voz-q5vbdgkhwnqygoegh4o64u.streamlit.app

[![Abrir no Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://clonagem-de-voz-q5vbdgkhwnqygoegh4o64u.streamlit.app)

## Como funciona

1. O usuário envia um arquivo de áudio (WAV, MP3, OGG, FLAC ou M4A) ou grava a voz pelo microfone.
2. O app converte a amostra para WAV mono a 22,05 kHz, remove os silêncios das pontas e recorta em até 30 segundos.
3. A amostra e o texto são enviados a um Space público do Hugging Face que executa o XTTS-v2. O modelo extrai as características da voz de referência (*speaker embedding*) e sintetiza o texto em português.
4. O resultado (MP3) pode ser ouvido no navegador e baixado.

Dicas para uma boa clonagem: de 6 a 30 segundos de fala natural, uma única pessoa falando, sem música nem ruído de fundo.

### Por que a síntese roda em um Space externo?

O XTTS-v2 precisa de mais de 3 GB de RAM para carregar, acima dos cerca de 2,7 GB do plano gratuito do Streamlit Community Cloud. Por isso o app chama, pela API HTTP do Gradio, Spaces públicos que já executam o modelo:

| Ordem | Space | Hardware |
|---|---|---|
| 1 | [hasanbasbunar/Voice-Cloning-XTTS-v2](https://huggingface.co/spaces/hasanbasbunar/Voice-Cloning-XTTS-v2) | GPU (ZeroGPU) |
| 2 | [JymNils/Voice-Cloning-XTTS-v2](https://huggingface.co/spaces/JymNils/Voice-Cloning-XTTS-v2) | CPU |

Se o primeiro falhar, o app tenta o segundo automaticamente. A lista fica na constante `SPACES` em [streamlit_app.py](streamlit_app.py).

## Executar localmente

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux/macOS
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Para ler MP3 e M4A é preciso ter o `ffmpeg` instalado.

## Deploy no Streamlit Community Cloud

1. Acesse [share.streamlit.io](https://share.streamlit.io) e conecte sua conta do GitHub.
2. Clique em **Create app**, escolha este repositório, a branch `main` e o arquivo `streamlit_app.py`.
3. Em **Advanced settings**, selecione **Python 3.11**.
4. (Opcional) Em **Secrets**, adicione `HF_TOKEN = "hf_..."`: com um token do Hugging Face, as chamadas ao Space com GPU contam na sua cota, que é maior que a de usuários anônimos.
5. Clique em **Deploy**.

## Limitações

- O app depende de Spaces de terceiros, que podem ficar fora do ar, ter fila ou mudar a API.
- O Space com GPU tem cota diária de uso; quando ela acaba, o app usa o Space com CPU, que é mais lento.
- O texto é limitado a 500 caracteres.

## Licença, privacidade e ética

O modelo XTTS-v2 é distribuído sob a [Coqui Public Model License](https://coqui.ai/cpml), que **não permite uso comercial**. A amostra de voz e o texto são enviados aos Spaces listados acima. Use a clonagem somente com a voz de quem autorizou explicitamente; o app exige essa confirmação antes de gerar o áudio.

## Autor

- **Junior Saraiva**: [@juniorsaraivadf](https://github.com/juniorsaraivadf)

Projeto desenvolvido na disciplina FIC - Introdução ao Aprendizado de Máquina do IFCE.
