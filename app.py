import streamlit as st
import sounddevice as sd
import numpy as np
import wavio
import speech_recognition as sr
import re
import pandas as pd
import tempfile

# -------------------- CONFIG --------------------

# Palabras clave para finalizar el pedido
STOP_WORDS = ["listo", "terminado", "enviar pedido", "eso es todo", "fin"]

# Conversión de números escritos a dígitos
NUMEROS = {
    "uno": 1, "una": 1,
    "dos": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10
}

# Diccionario de productos correctos para corregir errores de STT
PRODUCTOS_CORRECTOS = {
    "mora": "mora",
    "hora": "mora",
    "manzana": "manzana",
    "manzanas": "manzana",
    "platano": "plátano",
    "plátano": "plátano",
    "pera": "pera",
    # Agrega todos los productos posibles
}

# -------------------- FUNCIONES --------------------

def limpiar_texto_final(texto):
    """Elimina todo después de una palabra clave de cierre."""
    patron_stop = r"\b(" + "|".join(STOP_WORDS) + r")\b"
    match = re.search(patron_stop, texto)
    if match:
        return texto[:match.start()]
    return texto

def corregir_producto(producto):
    """Corrige el nombre del producto según diccionario."""
    p = producto.strip().lower()
    return PRODUCTOS_CORRECTOS.get(p, p)

def procesar_texto(texto):
    """Convierte texto en tabla con cantidad y producto."""
    patron = r"\b(uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|\d+)\b\s+([a-záéíóúñ\s]+?)(?=(?:\s+\b(uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|\d+)\b|$))"
    items = re.findall(patron, texto.lower())

    tabla = []
    for cantidad, producto, *_ in items:
        cantidad_num = int(cantidad) if cantidad.isdigit() else NUMEROS.get(cantidad, None)
        if cantidad_num:
            producto_corregido = corregir_producto(producto)
            tabla.append({"Cantidad": cantidad_num, "Producto": producto_corregido})
    return pd.DataFrame(tabla)

def grabar_audio(duracion=10, fs=16000):
    """Graba audio desde el micrófono y lo guarda como wav temporal."""
    st.write(f"🎤 Grabando {duracion} segundos... habla tu pedido y finaliza con 'listo' o 'terminado'.")
    recording = sd.rec(int(duracion * fs), samplerate=fs, channels=1, dtype="int16")
    sd.wait()

    tmpfile = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    wavio.write(tmpfile.name, recording, fs, sampwidth=2)
    return tmpfile.name

def transcribir_google(audio_path):
    """Usa Google Speech Recognition para convertir audio a texto."""
    r = sr.Recognizer()
    with sr.AudioFile(audio_path) as source:
        audio = r.record(source)
    try:
        texto = r.recognize_google(audio, language="es-ES")
        return limpiar_texto_final(texto.lower())
    except sr.UnknownValueError:
        return ""
    except sr.RequestError:
        return "[Error de conexión con Google STT]"

# -------------------- APP STREAMLIT --------------------

st.title("📦 App de Pedidos por Voz (Con Corrección de Productos)")
st.write("Haz clic en **Grabar pedido**, dicta tu pedido y finaliza diciendo **'listo'** o **'terminado'**.")

duracion = st.slider("⏱️ Duración máxima de grabación (segundos)", 5, 30, 10)

if st.button("🎙️ Grabar pedido"):
    audio_path = grabar_audio(duracion)
    texto_pedido = transcribir_google(audio_path)

    st.subheader("📝 Texto detectado:")
    if texto_pedido:
        st.write(texto_pedido)
    else:
        st.warning("⚠️ No se detectó texto. Intenta nuevamente.")
    
    df = procesar_texto(texto_pedido)
    st.subheader("📊 Tabla del pedido:")
    if not df.empty:
        st.dataframe(df)
        # Botón para descargar CSV
        st.download_button(
            label="💾 Descargar pedido",
            data=df.to_csv(index=False),
            file_name="pedido.csv",
            mime="text/csv"
        )
    else:
        st.info("No se detectaron productos válidos en el pedido.")
