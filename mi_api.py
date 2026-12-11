import logging
import signal
from neonize.client import NewClient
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
from neonize.proto.waCommon_pd2 import ClientName

app = FastAPI()

@app.get("/")
def estado():
    return {"bot": "activo"}

def responder(pregunta):   
    load_dotenv()
    client = genai.Client(api_key= os.getenv("GEMIN_api_KEY"))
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

def iniciar_bot():
    threading.Thread(target=client.connect, daemon=True).start()
    time.sleep(3)
    codigo =client.PairPhone("5219982043307", show_push_notification= True, client_name = ClientName.LINUX,)
    print(f"CODIGO DE VINCULACION: {codigo}", flush=True)

if __name__ == "__main__":
    threading.Thread(target=client.connect, daemon=True).start()
    uvicorn.run(app, host="0.0.0.0", port=8000)

  