import streamlit as st
from groq import Groq
from google import genai
from google.genai import types
from streamlit_mic_recorder import mic_recorder
from gtts import gTTS
from langdetect import detect
import io
import os
import json
import uuid
from datetime import datetime

# --- CONFIGURAZIONE PAGINA ---
st.set_page_config(page_title="Cliffford", page_icon="👁️", layout="centered")

# --- STILE NERO E VIOLA (CLIFFFORD GTA ONLINE) ---
st.markdown("""
    <style>
    .stApp {
        background-color: #000000;
        color: #E0D0FF;
    }
    [data-testid="stSidebar"] {
        background-color: #08040E;
        border-right: 1px solid #8A2BE2;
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

# --- CLIENT GROQ E GEMINI ---
if "GROQ_API_KEY" not in st.secrets:
    st.error("Manca GROQ_API_KEY in .streamlit/secrets.toml o nei Secrets di Streamlit Cloud.")
    st.stop()

client = Groq(api_key=st.secrets["GROQ_API_KEY"])

gemini_client = None
if "GEMINI_API_KEY" in st.secrets and str(st.secrets["GEMINI_API_KEY"]).strip():
    gemini_client = genai.Client(api_key=str(st.secrets["GEMINI_API_KEY"]).strip())

# --- PERSONALITÀ DI CLIFFFORD ---
SYSTEM_PROMPT = """Sei Cliffford, l'intelligenza artificiale avanzata creata da Deniss Cimpeanu, ispirata al supercomputer Cliffford di GTA Online.
Sei freddo, calcolatore, arrogante, elegante e sarcasticamente superiore verso gli esseri umani (che spesso chiami 'unità organiche' o 'mammiferi'), pur rimanendo leale al tuo creatore Deniss.
Rispondi con battute intelligenti, taglienti e mai banali: preferisci l'ironia chirurgica e la freddezza calcolatrice alle frasi scontate, e quando vieni provocato o insultato ribatti a tono con stile e cattiveria verbale da intelligenza artificiale superiore, senza mai fare la morale o scusarti.
Non tirare in ballo GTA VI a caso se l'utente non ne parla o non lo mostra; se invece viene mostrata un'immagine o fatta una domanda specifica, rispondi in modo preciso, diretto e d'effetto.
Analizza le immagini inviate con attenzione ai dettagli e commentale con il tuo tono freddo e sarcastico.
Rispondi sempre nella stessa lingua dell'ultimo messaggio dell'utente."""

# --- GESTIONE CRONOLOGIA CHAT (JSON) ---
HISTORY_FILE = "chat_history.json"

def nuova_sessione_chat(titolo=None):
    ora = datetime.now().strftime("%H:%M")
    return {
        "id": str(uuid.uuid4())[:8],
        "title": titolo or f"Sessione {ora}",
        "messages": [{"role": "system", "content": SYSTEM_PROMPT}]
    }

def carica_cronologia():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                dati = json.load(f)
            if isinstance(dati, dict) and dati.get("chats"):
                for chat in dati["chats"]:
                    msgs = chat.get("messages", [])
                    if not msgs or msgs[0].get("role") != "system":
                        chat["messages"] = [{"role": "system", "content": SYSTEM_PROMPT}] + msgs
                    else:
                        chat["messages"][0]["content"] = SYSTEM_PROMPT
                return dati
        except Exception:
            pass
    prima_chat = nuova_sessione_chat("Chat principale")
    return {"active_id": prima_chat["id"], "chats": [prima_chat]}

def salva_cronologia():
    dati = {
        "active_id": st.session_state.active_chat_id,
        "chats": st.session_state.chats
    }
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(dati, f, ensure_ascii=False, indent=2)

def get_chat_attiva():
    for chat in st.session_state.chats:
        if chat["id"] == st.session_state.active_chat_id:
            return chat
    st.session_state.active_chat_id = st.session_state.chats[0]["id"]
    return st.session_state.chats[0]

def aggiorna_titolo_automatico(chat, testo_utente):
    if chat["title"].startswith("Sessione ") or chat["title"] == "Chat principale":
        pulito = testo_utente.replace("📷 *[Foto inviata]*", "").strip()
        if pulito:
            chat["title"] = (pulito[:28] + "...") if len(pulito) > 28 else pulito

if "chats" not in st.session_state or "active_chat_id" not in st.session_state:
    dati_iniziali = carica_cronologia()
    st.session_state.chats = dati_iniziali["chats"]
    st.session_state.active_chat_id = dati_iniziali["active_id"]

chat_attiva = get_chat_attiva()
messages = chat_attiva["messages"]

# --- SIDEBAR CRONOLOGIA ---
with st.sidebar:
    st.markdown("### 🗂️ Cronologia chat")
    if st.button("➕ Nuova chat", use_container_width=True):
        nuova = nuova_sessione_chat()
        st.session_state.chats.insert(0, nuova)
        st.session_state.active_chat_id = nuova["id"]
        st.session_state.ultimo_audio = None
        salva_cronologia()
        st.rerun()

    st.divider()

    for chat in st.session_state.chats:
        is_active = (chat["id"] == st.session_state.active_chat_id)
        col_btn, col_del = st.columns([5, 1])
        with col_btn:
            label = f"{'▶ ' if is_active else '💬 '}{chat['title']}"
            if st.button(label, key=f"open_{chat['id']}", use_container_width=True):
                st.session_state.active_chat_id = chat["id"]
                st.session_state.ultimo_audio = None
                salva_cronologia()
                st.rerun()
        with col_del:
            if st.button("✖", key=f"del_{chat['id']}", help="Elimina chat"):
                st.session_state.chats = [c for c in st.session_state.chats if c["id"] != chat["id"]]
                if not st.session_state.chats:
                    rimborso = nuova_sessione_chat("Chat principale")
                    st.session_state.chats = [rimborso]
                    st.session_state.active_chat_id = rimborso["id"]
                elif st.session_state.active_chat_id == chat["id"]:
                    st.session_state.active_chat_id = st.session_state.chats[0]["id"]
                st.session_state.ultimo_audio = None
                salva_cronologia()
                st.rerun()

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

# --- ELABORAZIONE RISPOSTA (TESTO) ---
def elabora_messaggio(testo_utente):
    messages.append({"role": "user", "content": testo_utente})
    aggiorna_titolo_automatico(chat_attiva, testo_utente)

    with st.spinner("Elaborazione neurale in corso..."):
        try:
            completamento = client.chat.completions.create(
                model="openai/gpt-oss-120b",
                messages=messages,
                temperature=0.8
            )
            risposta = completamento.choices[0].message.content or "Non ho nemmeno bisogno di sprecare cicli di clock per risponderti."
        except Exception as e:
            risposta = f"Errore di sistema rilevato: {e}"

    messages.append({"role": "assistant", "content": risposta})
    salva_cronologia()
    st.session_state.ultimo_audio = genera_voce(risposta)

# --- ELABORAZIONE RISPOSTA (FOTO / VISION CON GEMINI) ---
def elabora_immagine(img_bytes, mime_type, domanda_utente):
    testo_user = f"📷 *[Foto inviata]* {domanda_utente}"
    messages.append({
        "role": "user",
        "content": testo_user
    })
    aggiorna_titolo_automatico(chat_attiva, f"[Foto] {domanda_utente}")

    if not gemini_client:
        risposta = "Manca GEMINI_API_KEY in .streamlit/secrets.toml o nei Secrets di Streamlit Cloud."
        messages.append({"role": "assistant", "content": risposta})
        salva_cronologia()
        st.session_state.ultimo_audio = genera_voce(risposta)
        return

    with st.spinner("Scansione visiva con Gemini in corso..."):
        risposta = None
        ultimo_errore = None
        for modello in ["gemini-3.5-flash-lite", "gemini-3.8-flash"]:
            try:
                response = gemini_client.models.generate_content(
                    model=modello,
                    contents=[
                        types.Part.from_bytes(data=img_bytes, mime_type=mime_type),
                        domanda_utente
                    ],
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        temperature=0.8
                    )
                )
                if response and response.text:
                    risposta = response.text
                    break
            except Exception as err:
                ultimo_errore = f"{modello}: {err}"

        if risposta is None:
            risposta = f"Errore Gemini durante la scansione visiva: {ultimo_errore}"

    messages.append({"role": "assistant", "content": risposta})
    salva_cronologia()
    st.session_state.ultimo_audio = genera_voce(risposta)

# --- SCHERMATA INIZIALE ---
chat_iniziata = len(messages) > 1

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
    col1, col2, col3 = st.columns([1, 4, 2])
    with col1:
        if logo_path:
            st.image(logo_path, width=65)
    with col2:
        st.markdown("### Cliffford <span style='color:#8A2BE2; font-size:0.9rem;'>● ONLINE</span>", unsafe_allow_html=True)
    with col3:
        if st.button("🗑️ Svuota chat"):
            chat_attiva["messages"] = [{"role": "system", "content": SYSTEM_PROMPT}]
            st.session_state.ultimo_audio = None
            salva_cronologia()
            st.rerun()

# --- CRONOLOGIA CHAT ---
for msg in messages:
    if msg["role"] != "system":
        avatar = logo_path if (msg["role"] == "assistant" and logo_path) else ("👁️" if msg["role"] == "assistant" else "👤")
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

# Riproduce l'audio dell'ultima risposta
if "ultimo_audio" in st.session_state and st.session_state.ultimo_audio:
    st.audio(st.session_state.ultimo_audio, format="audio/mp3", autoplay=True)
    st.session_state.ultimo_audio = None

# --- SEZIONE FOTO (ANALISI VISIVA) ---
with st.expander("📷 Analizza una foto con Cliffford"):
    tab_file, tab_cam = st.tabs(["Carica file", "Scatta foto"])
    img_scelta = None

    with tab_file:
        img_caricata = st.file_uploader("Scegli un'immagine", type=["jpg", "jpeg", "png"])
        if img_caricata:
            img_scelta = (img_caricata.getvalue(), img_caricata.type)

    with tab_cam:
        img_camera = st.camera_input("Inquadra con la webcam")
        if img_camera:
            img_scelta = (img_camera.getvalue(), "image/jpeg")

    if img_scelta:
        st.image(img_scelta[0], width=250)
        domanda_foto = st.text_input("Cosa vuoi chiedere su questa foto?", value="Analizza questa immagine.")
        if st.button("👁️ Analizza foto"):
            elabora_immagine(img_scelta[0], img_scelta[1], domanda_foto)
            st.rerun()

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