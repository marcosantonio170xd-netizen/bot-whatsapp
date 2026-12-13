import logging
import signal
from neonize.client import ClientName, NewClient
from neonize.events import ConnectedEv, MessageEv, PairStatusEv, QREv, event
from neonize.utils import log
import time
import os
from google import genai
import requests
from dotenv import load_dotenv
from fastapi import FastAPI
import threading
import uvicorn
import io
import qrcode
from fastapi.responses import Response
from neonize.events import ConnectedEv, MessageEv, QREv


app = FastAPI()

@app.get("/")
def estado():
    return {"bot": "activo"}

def responder(pregunta):   
    load_dotenv()
    client = genai.Client(api_key= os.getenv("GEMIN_API_KEY"))
    interaction= client.interactions.create(
        model="gemini-3.5-flash-lite",
        input=pregunta
    )

    salida=interaction.output_text
    return salida

log.setLevel(logging.INFO)
client = NewClient("db.sqlite3")

NUMEROS_PERMITIDOS = {
    "127964289200235",
    "182781309096069",
    "231258823078112",
    "81952539435132"
}

@client.event(ConnectedEv)
def on_connected(_: NewClient, __: ConnectedEv):
    print("Bot conectado a WhatApp con exito")

@client.event(PairStatusEv)
def on_pair_status(_:NewClient, message: PairStatusEv):
    print(f"seccion vinculada al numero :{message.ID.User}")

@client.event(MessageEv)
def on_message(client: NewClient, message: MessageEv):
    source = message.Info.MessageSource

    if source.IsGroup:
        return

    remitente = source.Sender.User
    if remitente not in NUMEROS_PERMITIDOS:
        print(remitente)
        return

    texto = (
        message.Message.conversation
        or message.Message.extendedTextMessage.text)

    if not texto:
        return
    
    chat_id = source.Chat
    texto_limpio = texto.strip().lower()

    print(f"mensaje: {remitente}: {texto}")

    if texto_limpio.startswith(":"):
        pregunta = texto_limpio.replace(":", "").strip()
        salida= responder(pregunta)
        client.reply_message(salida, message)

def interrumpir(*_):
    client.disconnect()

qr_texto = None

@client.qr
def on_qr(_: NewClient, data_qr: bytes):
    global qr_texto
    qr_texto = data_qr.decode("utf-8") if isinstance(data_qr, bytes) else str(data_qr)

@app.get("/qr")
def ver_qr():
    if not qr_texto:
        return {"estado": "Esperando QR o ya connectado"}
    img = qrcode.make(qr_texto)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png")

@app.api_route("/", methods=["GET", "HEAD"])
def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    threading.Thread(target=client.connect, daemon=True).start()
    uvicorn.run(app, host="0.0.0.0", port=8000)

  