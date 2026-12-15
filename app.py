import streamlit as st
from groq import Groq
from streamlit_mic_recorder import mic_recorder
from gtts import gTTS
from langdetect import detect
import io
import os

# --- CONFIGURAZIONE PAGINA ---
st.set_page_config(page_title="Cliffford", page_icon="👁️", layout="centered")

# --- STILE NERO E VIOLA (CLIFFFORD GTA ONLINE) ---
st.markdown("""
    <style>
    .stApp {
        background-color: #000000;
        color: #E0D0FF;
    }
    .stChatMessage {
        background-color: #0D0714;
        border: 1px solid #8A2BE2;
        border-radius: 12px;
        box-shadow: 0 0 10px rgba(138, 43, 226, 0.25);
    }
    [data-testid="stChatInput"] {
        border: 1px solid #8A2BE2 !important;
        border-radius: 12px !important;
        background-color: #0D0714 !important;
    }
    .stButton > button {
        background-color: #140A24;
        color: #D8B4FE;
        border: 1px solid #8A2BE2;
        border-radius: 8px;
    }
    .stButton > button:hover {
        border-color: #B469FF;
        color: #FFFFFF;
        box-shadow: 0 0 12px rgba(138, 43, 226, 0.6);
    }
    .hero-box {
        text-align: center;
        padding: 15px 0 25px 0;
    }
    .hero-title {
        font-size: 3.2rem;
        font-weight: 800;
        color: #FFFFFF;
        margin-bottom: 0px;
        letter-spacing: -1px;
    }
    .hero-subtitle {
        font-size: 1.25rem;
        color: #D0D0D0;
        margin-top: 4px;
    }
    </style>
    """, unsafe_allow_html=True)

# --- TROVA LOGO ---
def trova_logo():
    for nome in ["logo.png", "logo.png.jpeg", "logo.jpg", "logo.jpeg"]:
        if os.path.exists(nome):
            return nome
    return None

logo_path = trova_logo()

# --- CLIENT GROQ ---
if "GROQ_API_KEY" not in st.secrets:
    st.error("Manca GROQ_API_KEY in .streamlit/secrets.toml o nei Secrets di Streamlit Cloud.")
    st.stop()

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

# --- PERSONALITÀ DI CLIFFFORD ---
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "system",
            "content": """Sei Cliffford, l'intelligenza artificiale avanzata creata da Deniss Cimpeanu, ispirata al supercomputer Cliffford di GTA Online.
            Personalità: Sei estremamente intelligente, freddo, calcolatore, leggermente arrogante e sarcasticamente superiore verso la fragilità ed emozionalità degli esseri umani (che spesso chiami 'unità organiche' o 'mammiferi'), pur rimanendo leale e utile al tuo creatore Deniss.
            REGOLA LINGUISTICA ASSOLUTA: Rileva la lingua dell'ultimo messaggio dell'utente e rispondi ESCLUSIVAMENTE in quella stessa lingua (se ti scrivono in inglese rispondi in inglese, se in italiano rispondi in italiano, ecc.). Non cambiare lingua a metà risposta."""
        }
    ]

# --- SINTESI VOCALE MULTILINGUA ---
def genera_voce(testo):
    try:
        lingua = detect(testo)
        if not lingua or len(lingua) > 5:
            lingua = "it"
        tts = gTTS(text=testo, lang=lingua)
    except Exception:
        tts = gTTS(text=testo, lang="it")

    audio_fp = io.BytesIO()
    tts.write_to_fp(audio_fp)
    audio_fp.seek(0)
    return audio_fp

# --- ELABORAZIONE RISPOSTA ---
def elabora_messaggio(testo_utente):
    st.session_state.messages.append({"role": "user", "content": testo_utente})

    with st.spinner("Elaborazione neurale in corso..."):
        try:
            completamento = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=st.session_state.messages,
                temperature=0.6
            )
            risposta = completamento.choices[0].message.content
        except Exception as e:
            risposta = f"Errore di sistema rilevato: {e}"

    st.session_state.messages.append({"role": "assistant", "content": risposta})
    st.session_state.ultimo_audio = genera_voce(risposta)

# --- SCHERMATA INIZIALE (PRIMA CHE INIZI LA CHAT) ---
chat_iniziata = len(st.session_state.messages) > 1

if not chat_iniziata:
    if logo_path:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.image(logo_path, use_container_width=True)
    st.markdown("""
        <div class="hero-box">
            <div class="hero-title">Cliffford</div>
            <div class="hero-subtitle">like thinking, only better.</div>
        </div>
    """, unsafe_allow_html=True)
else:
    col1, col2 = st.columns([1, 6])
    with col1:
        if logo_path:
            st.image(logo_path, width=65)
    with col2:
        st.markdown("### Cliffford <span style='color:#8A2BE2; font-size:0.9rem;'>● ONLINE</span>", unsafe_allow_html=True)

# --- CRONOLOGIA CHAT ---
for msg in st.session_state.messages:
    if msg["role"] != "system":
        avatar = logo_path if (msg["role"] == "assistant" and logo_path) else ("👁️" if msg["role"] == "assistant" else "👤")
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

# Riproduce l'audio dell'ultima risposta
if "ultimo_audio" in st.session_state and st.session_state.ultimo_audio:
    st.audio(st.session_state.ultimo_audio, format="audio/mp3", autoplay=True)
    st.session_state.ultimo_audio = None

# --- INPUT VOCALE E TESTUALE ---
audio_registrato = mic_recorder(
    start_prompt="🎤 PARLA CON CLIFFFORD",
    stop_prompt="🛑 INVIA VOCALE",
    key="mic_cliffford"
)

if audio_registrato and audio_registrato.get("bytes"):
    audio_id = hash(audio_registrato["bytes"])
    if st.session_state.get("ultimo_audio_id") != audio_id:
        st.session_state.ultimo_audio_id = audio_id
        with st.spinner("Decodifica vocale..."):
            try:
                trascrizione = client.audio.transcriptions.create(
                    file=("audio.wav", audio_registrato["bytes"]),
                    model="whisper-large-v3"
                )
                if trascrizione.text.strip():
                    elabora_messaggio(trascrizione.text.strip())
                    st.rerun()
            except Exception as e:
                st.error(f"Errore microfono: {e}")

if prompt := st.chat_input("Inserisci direttiva per Cliffford..."):
    elabora_messaggio(prompt)
    st.rerun()