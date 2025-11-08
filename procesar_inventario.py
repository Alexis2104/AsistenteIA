import json
import re

def categorizar_producto(nombre):
    """Clasifica productos por categoría"""
    nombre = nombre.lower()
    
    categorias = {
        'arduino_placas': ['arduino uno', 'arduino nano', 'arduino mega', 'arduino pro', 'arduino lilypad', 'wemos', 'placa compatible'],
        'arduino_shields': ['shield', 'expansión'],
        'arduino_kits': ['kit'],
        'arduino_sensores': ['sensor'],
        'arduino_modulos': ['módulo', 'relé', 'rele'],
        'arduino_accesorios': ['protector', 'base', 'cable usb', 'llavero rfid', 'hilo conductor'],
        'arduino_libros': ['libro'],
        'arduino_bombas': ['bomba'],
        'resistencias': ['resistencia', 'resistor'],
        'capacitores': ['capacitor', 'condensador'],
        'transistores': ['transistor', 'mosfet', 'bjt'],
        'leds': ['led', 'diodo'],
        'cables': ['cable', 'jumper', 'puente'],
        'potenciometros': ['potenciómetro', 'trimpot'],
        'cristales': ['cristal', 'oscilador'],
        'reguladores': ['regulador', 'lm78', 'lm317'],
        'integrados': ['integrado', 'ic', 'amplificador'],
        'herramientas': ['desarmador', 'cautín', 'pinza', 'multímetro', 'desoldador', 'lupa', 'tercera mano'],
        'consumibles': ['pasta', 'soldadura', 'flux', 'wipe', 'estaño'],
        'otros': []
    }
    
    for categoria, keywords in categorias.items():
        if any(keyword in nombre for keyword in keywords):
            return categoria
    
    return 'otros'

def extraer_clave(nombre, categoria):
    """Genera una clave única basada en el nombre y categoría"""
    nombre_limpio = nombre.lower()
    
    # Para resistencias: extraer valor
    if categoria == 'resistencias':
        match = re.search(r'(\d+\.?\d*)\s*(ohm|k|m)', nombre_limpio)
        if match:
            valor = match.group(1).replace('.', '_')
            unidad = match.group(2)
            potencia = '1_4w'
            if '1/2w' in nombre_limpio or '1/2 w' in nombre_limpio:
                potencia = '1_2w'
            elif '1w' in nombre_limpio:
                potencia = '1w'
            elif '2w' in nombre_limpio:
                potencia = '2w'
            elif '5w' in nombre_limpio:
                potencia = '5w'
            elif '10w' in nombre_limpio:
                potencia = '10w'
            return f"{valor}{unidad}_{potencia}"
    
    # Para capacitores
    elif categoria == 'capacitores':
        match = re.search(r'(\d+\.?\d*)(uf|pf|nf).*?(\d+)v', nombre_limpio)
        if match:
            valor = match.group(1).replace('.', '_')
            unidad = match.group(2)
            voltaje = match.group(3)
            return f"{valor}{unidad}_{voltaje}v"
    
    # Para transistores
    elif categoria == 'transistores':
        match = re.search(r'(2n\d+|bc\d+|tip\d+|c\d{4}|2s[ck]\d+|a\d{4}|mje\d+)', nombre_limpio)
        if match:
            return match.group(1)
    
    # Para Arduino: detectar modelo
    elif 'arduino' in categoria:
        if 'uno r4 wifi' in nombre_limpio:
            return 'uno_r4_wifi'
        elif 'uno r4' in nombre_limpio:
            return 'uno_r4_minima'
        elif 'uno r3' in nombre_limpio:
            if 'smd' in nombre_limpio and 'tipo c' in nombre_limpio:
                return 'uno_r3_smd_tipo_c'
            elif 'smd' in nombre_limpio:
                return 'uno_r3_smd'
            elif 'original' in nombre_limpio:
                return 'uno_original'
            else:
                return 'uno_r3'
        elif 'nano' in nombre_limpio:
            if 'tipo c' in nombre_limpio:
                return 'nano_tipo_c'
            elif 'micro usb' in nombre_limpio:
                return 'nano_micro_usb'
            else:
                return 'nano'
        elif 'mega' in nombre_limpio:
            if 'tft' in nombre_limpio:
                return 'mega_con_tft'
            elif 'pro micro' in nombre_limpio:
                return 'mega_pro_micro'
            else:
                return 'mega_2560'
        elif 'pro mini' in nombre_limpio:
            return 'pro_mini'
        elif 'pro micro' in nombre_limpio:
            return 'pro_micro'
        elif 'lilypad' in nombre_limpio:
            return 'lilypad'
    
    # Generar clave genérica: primeras palabras sin caracteres especiales
    palabras = re.sub(r'[^\w\s]', '', nombre).split()[:3]
    clave = '_'.join(palabras).lower()[:40]
    
    return clave

def procesar_txt(archivo_txt='inventario_completo.txt', archivo_json='oxdea_productos.json'):
    """
    Procesa archivo TXT con formato:
    Nombre<TAB>Stock<TAB>Precio<TAB>URL_Imagen
    """
    productos = {}
    lineas_procesadas = 0
    errores = 0
    
    print(f"📖 Leyendo {archivo_txt}...")
    
    with open(archivo_txt, 'r', encoding='utf-8') as f:
        for num_linea, linea in enumerate(f, 1):
            try:
                linea = linea.strip()
                if not linea:
                    continue
                
                # Separar por tabulador
                partes = linea.split('\t')
                
                if len(partes) < 3:
                    print(f"⚠️ Línea {num_linea}: formato incorrecto (faltan columnas)")
                    errores += 1
                    continue
                
                nombre = partes[0].strip()
                stock = int(partes[1].strip()) if partes[1].strip().isdigit() else 0
                precio = float(partes[2].strip())
                img = partes[3].strip() if len(partes) > 3 else ""
                
                # Categorizar
                categoria = categorizar_producto(nombre)
                
                # Crear clave única
                clave = extraer_clave(nombre, categoria)
                
                # Evitar duplicados
                if categoria in productos and clave in productos[categoria]:
                    clave = f"{clave}_{lineas_procesadas}"
                
                # Agregar al diccionario
                if categoria not in productos:
                    productos[categoria] = {}
                
                productos[categoria][clave] = {
                    'nombre': nombre,
                    'stock': stock,
                    'precio': precio,
                    'img': img
                }
                
                lineas_procesadas += 1
                
            except Exception as e:
                print(f"❌ Error en línea {num_linea}: {e}")
                errores += 1
                continue
    
    # Guardar JSON
    with open(archivo_json, 'w', encoding='utf-8') as f:
        json.dump(productos, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Inventario guardado en {archivo_json}")
    print(f"📦 Categorías encontradas: {len(productos)}")
    for cat, items in productos.items():
        print(f"   - {cat}: {len(items)} productos")
    print(f"📊 Total productos procesados: {lineas_procesadas}")
    if errores > 0:
        print(f"⚠️ Errores encontrados: {errores}")
    
    return productos

if __name__ == "__main__":
    print("=== PROCESADOR DE INVENTARIO OXDEA ===\n")
    procesar_txt()
    print("\n🎉 ¡Proceso completado!")
    print("💡 Ahora ejecuta tu aplicación Flask normalmente")