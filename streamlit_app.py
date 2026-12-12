"""Clonagem de voz com XTTS-v2 em uma interface Streamlit.

O usuário fornece uma amostra de voz (upload ou microfone) e um texto em
português. A síntese é feita pelo modelo XTTS-v2 rodando em Spaces públicos
do Hugging Face, chamados pela API HTTP do Gradio; o app em si fica leve o
bastante para o Streamlit Community Cloud.
"""

import json
import tempfile
import traceback
from pathlib import Path

import librosa
import requests
import soundfile as sf
import streamlit as st

# Spaces públicos com a mesma API do XTTS-v2, em ordem de preferência.
# Se o primeiro falhar (fora do ar, fila, cota), o app tenta o seguinte.
SPACES = [
    ("hasanbasbunar/Voice-Cloning-XTTS-v2", "https://hasanbasbunar-voice-cloning-xtts-v2.hf.space"),  # GPU
    ("JymNils/Voice-Cloning-XTTS-v2", "https://jymnils-voice-cloning-xtts-v2.hf.space"),  # CPU
]
API_NAME = "voice_clone_synthesis"
LANGUAGE = "Portuguese"
MAX_CHARS = 500
REF_SAMPLE_RATE = 22050
MAX_REF_SECONDS = 30
TIMEOUT = 600  # segundos para a síntese terminar

st.set_page_config(page_title="Clonagem de Voz", page_icon=":material/record_voice_over:")


def hf_headers() -> dict:
    """Usa o HF_TOKEN dos secrets, se houver, para ter mais cota de GPU nos Spaces."""
    try:
        token = st.secrets.get("HF_TOKEN", "")
    except FileNotFoundError:
        token = ""
    return {"Authorization": f"Bearer {token.strip()}"} if token else {}


def prepare_reference(audio_bytes: bytes, suffix: str, workdir: Path) -> Path:
    """Converte a amostra para WAV mono, recortando para no máximo MAX_REF_SECONDS."""
    raw_path = workdir / f"referencia_original{suffix}"
    raw_path.write_bytes(audio_bytes)

    samples, sr = librosa.load(raw_path, sr=REF_SAMPLE_RATE, mono=True, duration=MAX_REF_SECONDS)
    samples, _ = librosa.effects.trim(samples, top_db=30)
    if len(samples) < sr * 3:
        raise ValueError("A amostra de voz precisa ter pelo menos 3 segundos de fala.")

    ref_path = workdir / "referencia.wav"
    sf.write(ref_path, samples, sr)
    return ref_path


def synthesize_on_space(base_url: str, text: str, reference: Path) -> bytes:
    """Envia a amostra ao Space, pede a síntese e devolve o áudio gerado (MP3)."""
    headers = hf_headers()

    # 1. Envia a amostra para a área de upload do próprio Space
    with reference.open("rb") as f:
        resp = requests.post(f"{base_url}/gradio_api/upload", files={"files": f}, headers=headers, timeout=60)
    resp.raise_for_status()
    ref_url = f"{base_url}/gradio_api/file={resp.json()[0]}"

    # 2. Pede a síntese (mesma ordem de parâmetros da API do Space)
    payload = {"data": [
        text,
        ref_url,  # reference_audio_url
        None,  # example_audio_name: precisa ser vazio quando se usa a URL
        LANGUAGE,
        0.75,  # temperature
        1.0,  # speed
        True,  # do_sample
        5.0,  # repetition_penalty
        1.0,  # length_penalty
        30,  # gpt_cond_len
        50,  # top_k
        0.85,  # top_p
        True,  # remove_silence_enabled
        -45,  # silence_threshold
        300,  # min_silence_len
        100,  # keep_silence
        "Native XTTS splitting",
        250,  # max_chars_per_segment
        False,  # enable_preprocessing
    ]}
    resp = requests.post(f"{base_url}/gradio_api/call/{API_NAME}", json=payload, headers=headers, timeout=60)
    resp.raise_for_status()
    event_id = resp.json()["event_id"]

    # 3. Acompanha o resultado (Server-Sent Events) até concluir ou falhar
    event = None
    with requests.get(f"{base_url}/gradio_api/call/{API_NAME}/{event_id}", headers=headers,
                      stream=True, timeout=TIMEOUT) as stream:
        stream.raise_for_status()
        for line in stream.iter_lines(decode_unicode=True):
            if line.startswith("event:"):
                event = line.split(":", 1)[1].strip()
            elif line.startswith("data:") and event in ("complete", "error"):
                data = line.split(":", 1)[1].strip()
                if event == "error":
                    raise RuntimeError(f"o Space retornou erro: {data}")
                audio_url = json.loads(data)[0]["url"]
                break
        else:
            raise RuntimeError("a conexão terminou sem resultado")

    # 4. Baixa o áudio gerado
    resp = requests.get(audio_url, headers=headers, timeout=120)
    resp.raise_for_status()
    return resp.content


def synthesize(text: str, reference: Path) -> tuple[bytes, str]:
    """Tenta cada Space em ordem; devolve (áudio, nome do Space usado)."""
    failures = []
    for name, base_url in SPACES:
        try:
            return synthesize_on_space(base_url, text, reference), name
        except Exception as err:  # noqa: BLE001 - tenta o próximo Space
            failures.append(f"{name}: {err}")
    raise RuntimeError("Nenhum Space conseguiu gerar o áudio.\n" + "\n".join(failures))


# ---------------------------------------------------------------- Interface
st.title(":material/record_voice_over: Clonagem de Voz")
st.caption("Envie uma amostra de voz, digite um texto em português e ouça-o lido com a voz clonada (modelo XTTS-v2).")

# Os dois widgets são sempre renderizados (em abas) para que a estrutura da
# página não mude entre execuções.
with st.container(border=True):
    st.subheader("1. Voz de referência")
    tab_upload, tab_mic = st.tabs([":material/upload_file: Enviar arquivo", ":material/mic: Gravar no microfone"])
    with tab_upload:
        uploaded = st.file_uploader(
            "Arquivo de áudio (6 a 30 segundos de fala, sem música de fundo)",
            type=["wav", "mp3", "ogg", "flac", "m4a"],
        )
    with tab_mic:
        recorded = st.audio_input("Grave de 6 a 30 segundos de fala natural")

    # Se houver as duas, a gravação do microfone tem prioridade.
    voice_file = recorded if recorded is not None else uploaded
    origem = "gravação do microfone" if recorded is not None else "arquivo enviado" if uploaded else "nenhuma"
    st.caption(f"Amostra em uso: **{origem}**")

with st.container(border=True):
    st.subheader("2. Texto")
    text = st.text_area(
        "Texto a ser lido",
        placeholder="Digite aqui o texto que a voz clonada deve ler...",
        max_chars=MAX_CHARS,
        height=150,
        label_visibility="collapsed",
    )

consent = st.checkbox("Confirmo que a voz é minha ou que tenho autorização da pessoa para cloná-la.")

ready = bool(voice_file is not None and text.strip() and consent)
clicked = st.button("Gerar áudio", type="primary", icon=":material/graphic_eq:", disabled=not ready)

# A seção de resultado existe sempre; só o conteúdo dentro dela muda.
with st.container(border=True):
    st.subheader("3. Resultado")

    if clicked:
        for key in ("result", "error", "space"):
            st.session_state.pop(key, None)
        suffix = Path(getattr(voice_file, "name", "") or "audio.wav").suffix or ".wav"
        with tempfile.TemporaryDirectory() as tmp:
            try:
                with st.spinner("Sintetizando... normalmente leva de 10 segundos a 1 minuto."):
                    reference = prepare_reference(voice_file.getvalue(), suffix, Path(tmp))
                    st.session_state.result, st.session_state.space = synthesize(text.strip(), reference)
            except ValueError as err:
                st.session_state.error = (str(err), None)
            except Exception as err:  # noqa: BLE001 - mostra qualquer falha ao usuário
                st.session_state.error = (f"Não foi possível gerar o áudio: {err}", traceback.format_exc())

    if "error" in st.session_state:
        message, details = st.session_state.error
        st.error(message, icon=":material/error:")
        if details:
            with st.expander("Detalhes técnicos (traceback completo)"):
                st.code(details, language="text")
    elif "result" in st.session_state:
        st.audio(st.session_state.result, format="audio/mpeg")
        st.download_button(
            "Baixar MP3",
            data=st.session_state.result,
            file_name="voz_clonada.mp3",
            mime="audio/mpeg",
            icon=":material/download:",
        )
        st.caption(f"Gerado no Space `{st.session_state.space}`.")
    else:
        st.caption("O áudio gerado aparecerá aqui.")

st.divider()
st.caption(
    "A síntese usa o modelo [XTTS-v2](https://huggingface.co/coqui/XTTS-v2) (Coqui Public Model License, "
    "uso não comercial) em Spaces públicos do Hugging Face: a amostra de voz e o texto são enviados a esses "
    "serviços de terceiros. Use a clonagem de voz de forma ética e somente com consentimento."
)
