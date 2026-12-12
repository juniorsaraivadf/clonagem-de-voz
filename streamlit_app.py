"""Clonagem de voz com XTTS-v2 (Coqui TTS) em uma interface Streamlit.

O usuário fornece uma amostra de voz (upload ou microfone) e um texto em
português; o modelo XTTS-v2 sintetiza o texto imitando a voz de referência.
"""

import os
import tempfile
from pathlib import Path

# Aceita a licença do modelo (Coqui Public Model License, uso não comercial)
# para evitar o prompt interativo no primeiro download.
os.environ.setdefault("COQUI_TOS_AGREED", "1")

import librosa
import soundfile as sf
import streamlit as st

MODEL_NAME = "tts_models/multilingual/multi-dataset/xtts_v2"
LANGUAGE = "pt"
MAX_CHARS = 500
REF_SAMPLE_RATE = 22050
MAX_REF_SECONDS = 30

st.set_page_config(page_title="Clonagem de Voz", page_icon=":material/record_voice_over:")


@st.cache_resource(show_spinner="Carregando o modelo XTTS-v2 (o primeiro carregamento pode levar alguns minutos)...")
def load_model():
    """Carrega o XTTS-v2 uma única vez e compartilha entre as sessões."""
    import torch
    from TTS.api import TTS

    device = "cuda" if torch.cuda.is_available() else "cpu"
    return TTS(MODEL_NAME).to(device)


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


def synthesize(text: str, reference: Path, workdir: Path) -> bytes:
    """Gera o áudio do texto com a voz clonada e devolve os bytes do WAV."""
    tts = load_model()
    out_path = workdir / "saida.wav"
    tts.tts_to_file(
        text=text,
        speaker_wav=str(reference),
        language=LANGUAGE,
        file_path=str(out_path),
        split_sentences=True,
    )
    return out_path.read_bytes()


# ---------------------------------------------------------------- Interface
st.title(":material/record_voice_over: Clonagem de Voz")
st.caption("Envie uma amostra de voz, digite um texto em português e ouça-o lido com a voz clonada (modelo XTTS-v2).")

with st.container(border=True):
    st.subheader("1. Voz de referência")
    source = st.segmented_control(
        "Origem da amostra",
        options=["Enviar arquivo", "Gravar no microfone"],
        default="Enviar arquivo",
        label_visibility="collapsed",
    )

    if source == "Gravar no microfone":
        voice_file = st.audio_input("Grave de 6 a 30 segundos de fala natural")
    else:
        voice_file = st.file_uploader(
            "Arquivo de áudio (6 a 30 segundos de fala, sem música de fundo)",
            type=["wav", "mp3", "ogg", "flac", "m4a"],
        )

    if voice_file is not None:
        st.audio(voice_file)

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

ready = voice_file is not None and text.strip() and consent
if st.button("Gerar áudio", type="primary", icon=":material/graphic_eq:", disabled=not ready):
    suffix = Path(getattr(voice_file, "name", "") or "audio.wav").suffix or ".wav"
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        try:
            reference = prepare_reference(voice_file.getvalue(), suffix, workdir)
            with st.spinner("Sintetizando... em CPU isso pode levar de 30 segundos a alguns minutos."):
                st.session_state.result = synthesize(text.strip(), reference, workdir)
        except ValueError as err:
            st.error(str(err), icon=":material/error:")
        except Exception as err:  # noqa: BLE001 - mostra qualquer falha ao usuário
            st.error(f"Não foi possível gerar o áudio: {err}", icon=":material/error:")
            with st.expander("Detalhes técnicos (traceback completo)"):
                st.exception(err)

if "result" in st.session_state:
    with st.container(border=True):
        st.subheader("3. Resultado")
        st.audio(st.session_state.result, format="audio/wav")
        st.download_button(
            "Baixar WAV",
            data=st.session_state.result,
            file_name="voz_clonada.wav",
            mime="audio/wav",
            icon=":material/download:",
        )

st.divider()
st.caption(
    "Modelo: [XTTS-v2](https://huggingface.co/coqui/XTTS-v2), sob a Coqui Public Model License "
    "(uso não comercial). Use a clonagem de voz de forma ética e somente com consentimento."
)
