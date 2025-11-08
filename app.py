import os
import json
from openai import OpenAI
from dotenv import load_dotenv
from flask import Flask, render_template, request, session, jsonify

from transcriber import Transcriber
from llm import LLM
from tts import TTS

load_dotenv()
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

app = Flask(__name__, static_folder="static", template_folder="templates")
app.secret_key = "Jxxmd16_app"

@app.route("/")
def index():
    return render_template("chat.html")  # Usa la nueva interfaz

# NUEVA RUTA: Para mensajes de texto
@app.route("/text", methods=["POST"])
def text():
    try:
        data = request.get_json()
        text = data.get("text", "").strip()
        
        if not text or len(text) < 2:
            return {"result": "error", "text": "Escribe algo más largo."}, 200

        # LLM
        history = session.get("chat_history", None)
        llm = LLM(history)
        response = llm.chat(text)

        if not response or len(response.strip()) < 2:
            response = "No procesé eso. Repite por favor."

        # Guardar contexto
        session["chat_history"] = llm.messages[-10:]

        # TTS
        tts_file = TTS().process(response)

        return {
            "result": "ok",
            "text": response,
            "file": tts_file
        }, 200

    except Exception as e:
        print(f"Error en /text: {e}")
        import traceback
        traceback.print_exc()
        return {"result": "error", "text": "Error del servidor."}, 500

# RUTA ORIGINAL: Para audio
@app.route("/audio", methods=["POST"])
def audio():
    try:
        audio = request.files.get("audio")
        if not audio:
            return {"result": "error", "text": "No llegó el archivo de audio."}, 400

        # Transcribir
        text = Transcriber().transcribe(audio)
        print(f"Texto transcrito: '{text}'")

        if not text or len(text.strip()) < 2:
            return {
                "result": "error",
                "text": "No se detectó audio claro. Habla más cerca del micrófono."
            }, 200

        # LLM
        history = session.get("chat_history", None)
        llm = LLM(history)
        response = llm.chat(text)

        if not response or len(response.strip()) < 2:
            response = "No procesé eso. Repite por favor."

        # Guardar contexto
        session["chat_history"] = llm.messages[-10:]

        # TTS
        tts_file = TTS().process(response)

        return {
            "result": "ok",
            "text": response,
            "file": tts_file
        }, 200

    except Exception as e:
        print(f"Error en /audio: {e}")
        import traceback
        traceback.print_exc()
        return {"result": "error", "text": "Error del servidor."}, 500

if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)