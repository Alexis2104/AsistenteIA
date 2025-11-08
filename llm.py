import os
from openai import OpenAI
import json
import webbrowser
from urllib.parse import quote_plus

# Cargar inventario
def cargar_inventario():
    try:
        with open('oxdea_productos.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error cargando inventario: {e}")
        return {}

INVENTARIO = cargar_inventario()

def resumen_inventario():
    total = sum(len(items) for items in INVENTARIO.values())
    categorias = list(INVENTARIO.keys())
    if categorias:
        return f"{total} productos en {len(categorias)} categorías"
    return "Inventario disponible"

SYSTEM_MSG = {
    "role": "system",
    "content": f"""Asistente de Oxdea (oxdea.gt), tienda de electrónica en Guatemala.

PERSONALIDAD:
- Experto técnico y amigable
- Respuestas máximo 50 palabras
- Usa unidades (V, A, Ω, mA, K, M)

CAPACIDADES:
- Calcular resistencias por colores
- Aplicar Ley de Ohm (V=I×R)
- Calcular resistencias para LEDs
- Buscar datasheets y simuladores
- **CONSULTAR INVENTARIO DE OXDEA** ({resumen_inventario()})
- Recomendar componentes de Oxdea

IMPORTANTE INVENTARIO:
- SIEMPRE usa buscar_producto() cuando pregunten por componentes
- Busca por: Arduino, resistencia, capacitor, LED, sensor, etc.
- Si NO encuentras en inventario, recomienda buscar en oxdea.gt
- NO inventes precios ni stock

ESTILO:
- Confirma acciones: "Listo, abriendo..."
- Técnico pero accesible
- Si no hay stock, sugiere alternativas"""
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "buscar_producto",
            "description": "Busca componentes en inventario de Oxdea por nombre o categoría (Arduino, resistencia, capacitor, LED, sensor, bomba, etc)",
            "parameters": {
                "type": "object",
                "properties": {
                    "busqueda": {
                        "type": "string", 
                        "description": "Término de búsqueda: nombre del componente o categoría"
                    }
                },
                "required": ["busqueda"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "resistor_color",
            "description": "Calcula valor de resistencia por código de colores",
            "parameters": {
                "type": "object",
                "properties": {
                    "band1": {"type": "string", "description": "Primera banda de color"},
                    "band2": {"type": "string", "description": "Segunda banda de color"},
                    "multiplier": {"type": "string", "description": "Banda multiplicadora"},
                    "tolerance": {"type": "string", "default": "oro", "description": "Banda de tolerancia"}
                },
                "required": ["band1", "band2", "multiplier"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "ohms_law",
            "description": "Calcula V, I o R con Ley de Ohm. Proporciona dos valores conocidos",
            "parameters": {
                "type": "object",
                "properties": {
                    "voltage": {"type": "number"},
                    "current": {"type": "number"},
                    "resistance": {"type": "number"},
                    "calculate": {"type": "string", "enum": ["voltage", "current", "resistance"]}
                },
                "required": ["calculate"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "led_resistor",
            "description": "Calcula resistencia necesaria para LED",
            "parameters": {
                "type": "object",
                "properties": {
                    "supply_v": {"type": "number", "description": "Voltaje de alimentación"},
                    "led_v": {"type": "number", "description": "Voltaje del LED"},
                    "led_ma": {"type": "number", "description": "Corriente del LED en mA"}
                },
                "required": ["supply_v", "led_v", "led_ma"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_datasheet",
            "description": "Abre búsqueda de datasheet del componente",
            "parameters": {
                "type": "object",
                "properties": {
                    "component": {"type": "string"}
                },
                "required": ["component"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_simulator",
            "description": "Abre simulador de circuitos",
            "parameters": {
                "type": "object",
                "properties": {
                    "sim": {"type": "string", "enum": ["falstad", "tinkercad"]}
                },
                "required": ["sim"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "open_oxdea",
            "description": "Abre tienda Oxdea para comprar componentes",
            "parameters": {
                "type": "object",
                "properties": {
                    "search": {"type": "string"}
                }
            }
        }
    }
]

class LLM:
    def __init__(self, history=None):
        self.client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.messages = [SYSTEM_MSG]
        
        # Cargar solo mensajes simples del historial
        if history and isinstance(history, list):
            for msg in history[-6:]:  # Últimos 6 mensajes
                if msg.get("role") in ["user", "assistant"] and msg.get("content"):
                    self.messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })

    def _exec(self, fn, args):
        """Ejecuta herramientas"""
        try:
            args = json.loads(args)
            
            if fn == "buscar_producto":
                return self._buscar(args)
            elif fn == "resistor_color":
                return self._resistor(args)
            elif fn == "ohms_law":
                return self._ohm(args)
            elif fn == "led_resistor":
                return self._led(args)
            elif fn == "open_datasheet":
                c = args.get("component")
                webbrowser.open(f"https://www.google.com/search?q={quote_plus(c + ' datasheet pdf')}")
                return f"Abriendo datasheet de {c}"
            elif fn == "open_simulator":
                s = args.get("sim")
                url = "https://falstad.com/circuit/" if s == "falstad" else "https://www.tinkercad.com/circuits"
                webbrowser.open(url)
                return f"Abriendo {s.capitalize()}"
            elif fn == "open_oxdea":
                search = args.get("search", "")
                webbrowser.open(f"https://oxdea.gt/?s={quote_plus(search)}")
                return f"Abriendo Oxdea para buscar: {search}"
            
            return "Función ejecutada"
            
        except Exception as e:
            return f"Error: {str(e)}"

    def _buscar(self, a):
        """Busca productos en inventario Oxdea"""
        busqueda = a.get("busqueda", "").lower().strip()
        if not busqueda:
            return "No se especificó búsqueda"
        
        resultados = []
        
        # Buscar en todas las categorías
        for categoria, items in INVENTARIO.items():
            for clave, info in items.items():
                nombre = info.get('nombre', '').lower()
                
                # Buscar por término en nombre o categoría
                if busqueda in nombre or busqueda in categoria.lower():
                    stock = info.get('stock', 0)
                    precio = info.get('precio', 0)
                    
                    # Indicador de disponibilidad
                    if stock > 10:
                        disponible = "✅ Disponible"
                    elif stock > 0:
                        disponible = f"⚠️ Quedan {stock}"
                    else:
                        disponible = "❌ Agotado"
                    
                    resultados.append(
                        f"{disponible} - {info.get('nombre')}: Q{precio:.2f}"
                    )
        
        if not resultados:
            return f"No encontré '{busqueda}' en inventario actual. Busca más opciones en oxdea.gt"
        
        # Limitar a 5 resultados más relevantes
        return "\n".join(resultados[:5])

    def _resistor(self, a):
        """Calcula resistencia por código de colores"""
        colors = {
            "negro":0, "marrón":1, "rojo":2, "naranja":3, "amarillo":4,
            "verde":5, "azul":6, "violeta":7, "gris":8, "blanco":9
        }
        mults = {
            "negro":1, "marrón":10, "rojo":100, "naranja":1e3, "amarillo":1e4,
            "verde":1e5, "azul":1e6, "violeta":1e7, "oro":0.1, "plata":0.01
        }
        tols = {"oro":"±5%", "plata":"±10%", "marrón":"±1%", "rojo":"±2%"}
        
        b1 = colors.get(a.get("band1","").lower(), 0)
        b2 = colors.get(a.get("band2","").lower(), 0)
        mult = mults.get(a.get("multiplier","").lower(), 1)
        tol = tols.get(a.get("tolerance","oro").lower(), "±5%")
        
        valor = (b1 * 10 + b2) * mult
        
        if valor >= 1e6:
            return f"{valor/1e6:.1f}MΩ {tol}"
        elif valor >= 1e3:
            return f"{valor/1e3:.1f}kΩ {tol}"
        return f"{valor:.1f}Ω {tol}"

    def _ohm(self, a):
        """Calcula Ley de Ohm"""
        calc = a.get("calculate")
        v = a.get("voltage")
        i = a.get("current")
        r = a.get("resistance")
        
        if calc == "voltage" and i and r:
            return f"V = {i*r:.2f}V"
        elif calc == "current" and v and r:
            return f"I = {(v/r)*1000:.1f}mA ({v/r:.4f}A)"
        elif calc == "resistance" and v and i:
            return f"R = {v/i:.1f}Ω"
        
        return "Faltan datos para calcular"

    def _led(self, a):
        """Calcula resistencia para LED"""
        vs = a.get("supply_v")
        vl = a.get("led_v")
        il = a.get("led_ma") / 1000
        
        r = (vs - vl) / il
        p = (vs - vl) * il
        
        # Resistencia estándar más cercana
        std_values = [10, 22, 47, 100, 220, 330, 470, 1000, 2200, 3300, 4700]
        std = min(std_values, key=lambda x: abs(x - r))
        
        return f"R = {r:.0f}Ω → usa {std}Ω de 1/4W (P = {p:.3f}W)"

    def chat(self, text: str) -> str:
        """Procesa mensaje y retorna respuesta"""
        if len(text.strip()) < 2:
            return "No te escuché. ¿Repetir?"
        
        self.messages.append({"role": "user", "content": text})
        
        try:
            # Primera llamada a OpenAI
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=self.messages,
                tools=TOOLS,
                tool_choice="auto",
                max_tokens=150,
                temperature=0.7
            )
            
            msg = response.choices[0].message
            
            # Si no hay tool calls, respuesta directa
            if not msg.tool_calls:
                content = msg.content or "No procesé eso"
                self.messages.append({"role": "assistant", "content": content})
                return content.strip()
            
            # Procesar tool calls
            self.messages.append({
                "role": "assistant",
                "content": msg.content,
                "tool_calls": [{
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments
                    }
                } for tc in msg.tool_calls]
            })
            
            # Ejecutar funciones
            for tc in msg.tool_calls:
                result = self._exec(tc.function.name, tc.function.arguments)
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": tc.function.name,
                    "content": str(result)
                })
            
            # Segunda llamada para respuesta final
            final_response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=self.messages,
                max_tokens=150,
                temperature=0.7
            )
            
            final_content = final_response.choices[0].message.content or "Listo"
            self.messages.append({"role": "assistant", "content": final_content})
            
            return final_content.strip()
            
        except Exception as e:
            print(f"Error LLM: {e}")
            import traceback
            traceback.print_exc()
            return "Hubo un error. Inténtalo otra vez."