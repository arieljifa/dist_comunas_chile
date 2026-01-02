import pandas as pd
import json
import os
from thefuzz import process

print("Cargando archivos desde carpeta material/...")

# Cargamos el origen saltando las 3 filas vacías
df_data = pd.read_excel('material/Matriz-Distancia2018.xlsx', skiprows=3, index_col=0)

# CARGA Y CONVERSIÓN: Forzamos float para evitar el error de int64
df_final = pd.read_excel('material/matriz_base_Comunas.xlsx', index_col=0).astype(float)

# Limpieza de nombres
def limpiar(t): return str(t).strip().upper()
df_data.index = df_data.index.map(limpiar)
df_data.columns = df_data.columns.map(limpiar)
df_final.index = df_final.index.map(limpiar)
df_final.columns = df_final.columns.map(limpiar)

# Cargar excepciones de mapeo
excepciones_mapeo = {}
archivo_excepciones = 'excepciones_mapeo.json'
if os.path.exists(archivo_excepciones):
    try:
        with open(archivo_excepciones, 'r', encoding='utf-8') as f:
            excepciones_raw = json.load(f)
            # Normalizar las excepciones (clave y valor a mayúsculas)
            excepciones_mapeo = {limpiar(k): limpiar(v) for k, v in excepciones_raw.items()}
        print(f"✅ Cargadas {len(excepciones_mapeo)} excepciones de mapeo desde {archivo_excepciones}")
    except Exception as e:
        print(f"⚠️  Advertencia: No se pudo cargar {archivo_excepciones}: {e}")
else:
    print(f"ℹ️  No se encontró el archivo {archivo_excepciones}. Continuando sin excepciones personalizadas.")

# Mapeo y registro de excepciones
ciudades_disponibles = df_data.index.tolist()
# Obtener todas las comunas únicas de df_data (tanto filas como columnas)
comunas_origen_todas = list(set(df_data.index.tolist() + df_data.columns.tolist()))
# Obtener todas las comunas únicas de df_final (tanto filas como columnas)
comunas_destino_todas = list(set(df_final.index.tolist() + df_final.columns.tolist()))
comunas_destino = df_final.index.tolist()
mapeo = {}
excepciones = []

print("Mapeando nombres y detectando excepciones...")
excepciones_aplicadas = []

def aplicar_mapeo(comuna, comunas_disponibles):
    """Aplica mapeo con excepciones primero, luego fuzzy matching"""
    # Primero verificar si hay una excepción manual que mapee esta comuna
    match_excepcion = None
    for origen, destino in excepciones_mapeo.items():
        if destino == comuna:
            # Buscar si el origen existe en ciudades_disponibles
            if origen in comunas_disponibles:
                match_excepcion = origen
                excepciones_aplicadas.append(f"{origen} -> {comuna}")
                break
    
    if match_excepcion:
        return match_excepcion
    else:
        # Si no hay excepción, usar fuzzy matching normal
        match, score = process.extractOne(comuna, comunas_disponibles)
        if score >= 95:
            return match
        else:
            return None

# Mapear todas las comunas de df_final (filas y columnas)
for comuna in comunas_destino_todas:
    if comuna not in mapeo:  # Evitar duplicados
        match_resultado = aplicar_mapeo(comuna, ciudades_disponibles)
        mapeo[comuna] = match_resultado
        if match_resultado is None:
            excepciones.append(comuna)

# Eliminar duplicados de excepciones y excepciones_aplicadas
excepciones = list(set(excepciones))
excepciones_aplicadas = list(set(excepciones_aplicadas))

# Mapeo inverso: buscar comunas de df_data que no tienen par en df_final
print("Verificando comunas de Matriz-Distancia2018 sin par en matriz_base...")
mapeo_inverso = {}
comunas_origen_no_usadas = []

for comuna_origen in comunas_origen_todas:
    # Primero verificar si hay una excepción manual para esta comuna de origen
    match_excepcion = None
    if comuna_origen in excepciones_mapeo:
        destino_excepcion = excepciones_mapeo[comuna_origen]
        if destino_excepcion in comunas_destino:
            match_excepcion = destino_excepcion
    
    if match_excepcion:
        mapeo_inverso[comuna_origen] = match_excepcion
    else:
        # Si no hay excepción, usar fuzzy matching normal
        match, score = process.extractOne(comuna_origen, comunas_destino)
        
        if score >= 95:
            mapeo_inverso[comuna_origen] = match
        else:
            mapeo_inverso[comuna_origen] = None
            comunas_origen_no_usadas.append(comuna_origen)

# Trasplante de datos
print("Iniciando reemplazo de celdas...")
exitos = 0

for f_comuna in df_final.index:
    for c_comuna in df_final.columns:
        ciudad_f = mapeo.get(f_comuna)
        ciudad_c = mapeo.get(c_comuna)
        
        if ciudad_f and ciudad_c:
            try:
                valor = df_data.at[ciudad_f, ciudad_c]
                if pd.notnull(valor):
                    df_final.at[f_comuna, c_comuna] = float(valor)
                    exitos += 1
            except:
                continue

# Guardado final
output = 'material/MATRIZ_FINAL_COMPLETA.xlsx'
try:
    df_final.to_excel(output)
except PermissionError:
    print(f"\n❌ ERROR: No se pudo guardar el archivo {output}")
    print("   El archivo está abierto en otro programa. Por favor, ciérralo e intenta nuevamente.")
    exit(1)

print(f"\n--- REPORTE FINAL ---")
if excepciones_aplicadas:
    print(f"📝 EXCEPCIONES APLICADAS: {len(excepciones_aplicadas)} mapeos personalizados utilizados:")
    for exc in sorted(excepciones_aplicadas):
        print(f"   - {exc}")
print(f"✅ ÉXITO: Se reemplazaron {exitos} celdas.")
print(f"❌ EXCEPCIONES: {len(excepciones)} comunas de matriz_base no encontradas en Matriz-Distancia2018.")

if excepciones:
    print("\nLista de comunas de matriz_base que no coincidieron (quedaron en 0):")
    for e in sorted(excepciones):
        print(f"- {e}")

print(f"\n⚠️  COMUNAS SIN PAR: {len(comunas_origen_no_usadas)} comunas de Matriz-Distancia2018 no tienen par en matriz_base.")

if comunas_origen_no_usadas:
    print("\nLista de comunas de Matriz-Distancia2018 sin par en matriz_base:")
    for e in sorted(comunas_origen_no_usadas):
        print(f"- {e}")

print(f"\nArchivo generado: {output}")