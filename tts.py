import os
from dotenv import load_dotenv
import requests
from gtts import gTTS
import re

# Texto a voz con ElevenLabs y fallback offline (gTTS)
class TTS:
    def __init__(self):
        load_dotenv()
        self.key = os.getenv('ELEVENLABS_API_KEY')
        self.voice_id = "Qrdut83w0Cr152Yb4Xn3"  # voz base

    def _format_currency(self, text):
        """Convierte Q15.00 a 'quince quetzales'"""
        
        def replace_price(match):
            price_str = match.group(1)
            price = float(price_str)
            
            # Separar parte entera y decimal
            entero = int(price)
            decimal = int(round((price - entero) * 100))
            
            # Convertir número a palabras en español
            resultado = self._numero_a_texto(entero)
            
            # Agregar "quetzales" o "quetzal"
            if entero == 1:
                resultado += " quetzal"
            else:
                resultado += " quetzales"
            
            # Agregar centavos si existen
            if decimal > 0:
                resultado += f" con {self._numero_a_texto(decimal)}"
                if decimal == 1:
                    resultado += " centavo"
                else:
                    resultado += " centavos"
            
            return resultado
        
        # Regex para capturar Q seguido de números con decimales
        # Ejemplos: Q15.00, Q99.50, Q1234.99
        text = re.sub(r'Q(\d+(?:\.\d{1,2})?)', replace_price, text)
        
        return text
    
    def _numero_a_texto(self, n):
        """Convierte número a texto en español (0-9999)"""
        if n == 0:
            return "cero"
        
        unidades = ["", "uno", "dos", "tres", "cuatro", "cinco", "seis", "siete", "ocho", "nueve"]
        decenas = ["", "", "veinte", "treinta", "cuarenta", "cincuenta", "sesenta", "setenta", "ochenta", "noventa"]
        especiales = {
            10: "diez", 11: "once", 12: "doce", 13: "trece", 14: "catorce", 15: "quince",
            16: "dieciséis", 17: "diecisiete", 18: "dieciocho", 19: "diecinueve",
            21: "veintiuno", 22: "veintidós", 23: "veintitrés", 24: "veinticuatro", 25: "veinticinco",
            26: "veintiséis", 27: "veintisiete", 28: "veintiocho", 29: "veintinueve"
        }
        centenas = ["", "ciento", "doscientos", "trescientos", "cuatrocientos", "quinientos",
                    "seiscientos", "setecientos", "ochocientos", "novecientos"]
        
        if n < 10:
            return unidades[n]
        elif n < 30:
            return especiales.get(n, decenas[n // 10] + (" y " + unidades[n % 10] if n % 10 != 0 else ""))
        elif n < 100:
            return decenas[n // 10] + (" y " + unidades[n % 10] if n % 10 != 0 else "")
        elif n == 100:
            return "cien"
        elif n < 1000:
            resto = n % 100
            return centenas[n // 100] + (" " + self._numero_a_texto(resto) if resto != 0 else "")
        elif n < 2000:
            return "mil" + (" " + self._numero_a_texto(n % 1000) if n % 1000 != 0 else "")
        elif n < 10000:
            miles = n // 1000
            resto = n % 1000
            return self._numero_a_texto(miles) + " mil" + (" " + self._numero_a_texto(resto) if resto != 0 else "")
        else:
            return str(n)  # Fallback para números muy grandes

    def process(self, text):
        CHUNK_SIZE = 1024
        file_name = "response.mp3"
        os.makedirs("static", exist_ok=True)
        file_path = os.path.join("static", file_name)

        # Formatear precios antes de generar audio
        text = self._format_currency(text)
        print(f"Texto formateado para TTS: {text}")

        # Intento ElevenLabs
        try:
            if not self.key:
                raise Exception("ELEVENLABS_API_KEY no configurada")

            url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": self.key
            }
            data = {
                "text": text,
                "model_id": "eleven_multilingual_v1",
                "voice_settings": {"stability": 0.55, "similarity_boost": 0.55}
            }
            response = requests.post(url, json=data, headers=headers, stream=True, timeout=30)
            print("TTS status:", response.status_code)

            if response.status_code != 200:
                print("TTS ERROR:", response.text)
                raise Exception("Fallo ElevenLabs")

            with open(file_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                    if chunk:
                        f.write(chunk)
            return file_name

        except Exception as e:
            print("Usando gTTS como fallback debido a:", e)
            # Fallback gTTS
            try:
                tts = gTTS(text=text, lang='es')
                tts.save(file_path)
                return file_name
            except Exception as e2:
                print("Fallo también gTTS:", e2)
                return None