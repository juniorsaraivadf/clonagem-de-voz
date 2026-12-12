"""Clonagem de voz com XTTS-v2 (Coqui TTS) em uma interface Streamlit.

O usuário fornece uma amostra de voz (upload ou microfone) e um texto em
português; o modelo XTTS-v2 sintetiza o texto imitando a voz de referência.
"""

import os
import tempfile
import traceback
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

    # Se houver as duas, a gravação mais recente do microfone tem prioridade.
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
        st.session_state.pop("result", None)
        st.session_state.pop("error", None)
        suffix = Path(getattr(voice_file, "name", "") or "audio.wav").suffix or ".wav"
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp)
            try:
                with st.spinner("Sintetizando... em CPU isso pode levar de 30 segundos a alguns minutos."):
                    reference = prepare_reference(voice_file.getvalue(), suffix, workdir)
                    st.session_state.result = synthesize(text.strip(), reference, workdir)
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
        st.audio(st.session_state.result, format="audio/wav")
        st.download_button(
            "Baixar WAV",
            data=st.session_state.result,
            file_name="voz_clonada.wav",
            mime="audio/wav",
            icon=":material/download:",
        )
    else:
        st.caption("O áudio gerado aparecerá aqui.")

st.divider()
st.caption(
    "Modelo: [XTTS-v2](https://huggingface.co/coqui/XTTS-v2), sob a Coqui Public Model License "
    "(uso não comercial). Use a clonagem de voz de forma ética e somente com consentimento."
)
