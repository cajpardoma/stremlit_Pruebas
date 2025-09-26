import streamlit as st
import pandas as pd
import speech_recognition as sr
import re
import tempfile

# -------------------- CONFIG --------------------

STOP_WORDS = ["listo", "terminado", "enviar pedido", "eso es todo", "fin"]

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

PRODUCTOS_CORRECTOS = {
    "mora": "mora",
    "hora": "mora",
    "manzana": "manzana",
    "manzanas": "manzana",
    "platano": "plátano",
    "plátano": "plátano",
    "pera": "pera",
    # agrega más productos según tu negocio
}

# -------------------- FUNCIONES --------------------

def limpiar_texto_final(texto):
    patron_stop = r"\b(" + "|".join(STOP_WORDS) + r")\b"
    match = re.search(patron_stop, texto)
    if match:
        return texto[:match.start()]
    return texto

def corregir_producto(producto):
    p = producto.strip().lower()
    return PRODUCTOS_CORRECTOS.get(p, p)

def procesar_texto(texto):
    patron = r"\b(uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|\d+)\b\s+([a-záéíóúñ\s]+?)(?=(?:\s+\b(uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|\d+)\b|$))"
    items = re.findall(patron, texto.lower())

    tabla = []
    for cantidad, producto, *_ in items:
        cantidad_num = int(cantidad) if cantidad.isdigit() else NUMEROS.get(cantidad, None)
        if cantidad_num:
            tabla.append({"Cantidad": cantidad_num, "Producto": corregir_producto(producto)})
    return pd.DataFrame(tabla)

def transcribir_google(audio_path):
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

st.title("📦 App de Pedidos por Voz (Online)")
st.write("Sube tu archivo de audio en WAV con tu pedido y finaliza diciendo 'listo' o 'terminado'.")

audio_file = st.file_uploader("🎵 Sube tu grabación de pedido (WAV)", type=["wav"])

if audio_file:
    # Guardar temporalmente
    tmpfile = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
    tmpfile.write(audio_file.read())
    tmpfile.close()

    # Transcribir
    texto_pedido = transcribir_google(tmpfile.name)

    st.subheader("📝 Texto detectado:")
    if texto_pedido:
        st.write(texto_pedido)
    else:
        st.warning("⚠️ No se detectó texto. Intenta nuevamente.")

    # Procesar tabla
    df = procesar_texto(texto_pedido)
    st.subheader("📊 Tabla del pedido:")
    if not df.empty:
        st.dataframe(df)
        st.download_button(
            label="💾 Descargar pedido",
            data=df.to_csv(index=False),
            file_name="pedido.csv",
            mime="text/csv"
        )
    else:
        st.info("No se detectaron productos válidos en el pedido.")
