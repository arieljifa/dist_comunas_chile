import pandas as pd
import json
import os
import time
from googlemaps import Client
from googlemaps.exceptions import ApiError, HTTPError, Timeout

print("=" * 60)
print("Completar Distancias con Distance Matrix API")
print("=" * 60)

# Configuración
ARCHIVO_COMUNAS_FALTANTES = 'comunas_faltantes.json'
ARCHIVO_MATRIZ_BASE = 'material/MATRIZ_FINAL_COMPLETA.xlsx'
ARCHIVO_MATRIZ_POST_GOOGLE = 'material/MATRIZ_FINAL_COMPLETA_POST_GOOGLE.xlsx'
ARCHIVO_COORDENADAS = 'material/comunas_chile.csv'
ARCHIVO_SALIDA = 'material/MATRIZ_FINAL_COMPLETA_POST_GOOGLE.xlsx'

# Usar el archivo POST_GOOGLE si existe (para acumular cambios), sino usar el base
if os.path.exists(ARCHIVO_MATRIZ_POST_GOOGLE):
    ARCHIVO_MATRIZ = ARCHIVO_MATRIZ_POST_GOOGLE
    print(f"ℹ️  Se encontró archivo POST_GOOGLE, se acumularán los cambios sobre él")
else:
    ARCHIVO_MATRIZ = ARCHIVO_MATRIZ_BASE
    print(f"ℹ️  Usando archivo base, se creará nuevo archivo POST_GOOGLE")

# Función para limpiar nombres
def limpiar(t): 
    return str(t).strip().upper()

# 1. Cargar API Key de Google Maps
print("\n📋 Verificando configuración de API...")

# Intentar cargar desde variable de entorno primero
api_key = os.getenv('GOOGLE_MAPS_API_KEY')

# Si no está en variable de entorno, intentar cargar desde archivo config.env
if not api_key:
    config_file = 'config.env'
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('GOOGLE_MAPS_API_KEY=') and not line.startswith('#'):
                        api_key = line.split('=', 1)[1].strip()
                        # Remover comillas si las tiene
                        api_key = api_key.strip('"').strip("'")
                        break
        except Exception as e:
            print(f"⚠️  Advertencia: Error al leer {config_file}: {e}")

# Verificar que se encontró la API key
if not api_key or api_key == 'tu_api_key_aqui':
    print("❌ ERROR: No se encontró la API key de Google Maps")
    print("\nPor favor, configura tu API key usando uno de los siguientes métodos:")
    print("\n1. Variable de entorno (recomendado):")
    print("   Windows PowerShell: $env:GOOGLE_MAPS_API_KEY='tu_api_key'")
    print("   Linux/Mac: export GOOGLE_MAPS_API_KEY='tu_api_key'")
    print("\n2. Archivo config.env:")
    print("   - Copia 'config.example.env' a 'config.env'")
    print("   - Edita 'config.env' y reemplaza 'tu_api_key_aqui' con tu API key")
    exit(1)

try:
    gmaps = Client(key=api_key)
    print("✅ API Key configurada correctamente")
except Exception as e:
    print(f"❌ ERROR al inicializar cliente de Google Maps: {e}")
    exit(1)

# 2. Cargar comunas faltantes
print(f"\n📂 Cargando {ARCHIVO_COMUNAS_FALTANTES}...")
if not os.path.exists(ARCHIVO_COMUNAS_FALTANTES):
    print(f"❌ ERROR: No se encontró el archivo {ARCHIVO_COMUNAS_FALTANTES}")
    print("   Crea el archivo con una lista de comunas faltantes.")
    exit(1)

try:
    with open(ARCHIVO_COMUNAS_FALTANTES, 'r', encoding='utf-8') as f:
        comunas_faltantes_raw = json.load(f)
    
    # Si es una lista, convertir a lista normalizada
    if isinstance(comunas_faltantes_raw, list):
        comunas_faltantes = [limpiar(c) for c in comunas_faltantes_raw]
    elif isinstance(comunas_faltantes_raw, dict):
        # Si es un dict, usar las claves o valores según corresponda
        comunas_faltantes = [limpiar(c) for c in comunas_faltantes_raw.keys()]
    else:
        comunas_faltantes = [limpiar(c) for c in comunas_faltantes_raw]
    
    print(f"✅ Cargadas {len(comunas_faltantes)} comunas faltantes")
except Exception as e:
    print(f"❌ ERROR al cargar {ARCHIVO_COMUNAS_FALTANTES}: {e}")
    exit(1)

# 3. Cargar matriz existente
print(f"\n📊 Cargando matriz desde {ARCHIVO_MATRIZ}...")
try:
    df_matriz = pd.read_excel(ARCHIVO_MATRIZ, index_col=0)
    # Normalizar nombres de filas y columnas
    df_matriz.index = df_matriz.index.map(limpiar)
    df_matriz.columns = df_matriz.columns.map(limpiar)
    print(f"✅ Matriz cargada: {len(df_matriz.index)} x {len(df_matriz.columns)}")
except Exception as e:
    print(f"❌ ERROR al cargar {ARCHIVO_MATRIZ}: {e}")
    exit(1)

# 4. Obtener todas las comunas de la matriz
comunas_matriz = list(set(df_matriz.index.tolist() + df_matriz.columns.tolist()))
print(f"📋 Total de comunas en la matriz: {len(comunas_matriz)}")

# Filtrar comunas faltantes que realmente están en la matriz
comunas_faltantes_validas = [c for c in comunas_faltantes if c in comunas_matriz]
print(f"✅ Comunas faltantes válidas (presentes en matriz): {len(comunas_faltantes_validas)}")

if len(comunas_faltantes_validas) == 0:
    print("⚠️  No hay comunas faltantes válidas para procesar.")
    exit(0)

# 5. Cargar coordenadas de comunas
print(f"\n🗺️  Cargando coordenadas desde {ARCHIVO_COORDENADAS}...")
try:
    df_coordenadas = pd.read_csv(ARCHIVO_COORDENADAS, encoding='utf-8')
    df_coordenadas['Comuna'] = df_coordenadas['Comuna'].map(limpiar)
    
    # Crear diccionario de coordenadas
    coordenadas_dict = {}
    for _, row in df_coordenadas.iterrows():
        comuna = row['Comuna']
        lat = row['Latitud (Decimal)']
        lon = row['Longitud (decimal)']
        if pd.notna(lat) and pd.notna(lon):
            coordenadas_dict[comuna] = (float(lat), float(lon))
    
    print(f"✅ Coordenadas cargadas para {len(coordenadas_dict)} comunas")
except Exception as e:
    print(f"❌ ERROR al cargar coordenadas: {e}")
    exit(1)

# 6. Verificar que todas las comunas tengan coordenadas
comunas_sin_coordenadas = [c for c in comunas_matriz if c not in coordenadas_dict]
if comunas_sin_coordenadas:
    print(f"⚠️  Advertencia: {len(comunas_sin_coordenadas)} comunas sin coordenadas:")
    for c in sorted(comunas_sin_coordenadas)[:10]:
        print(f"   - {c}")
    if len(comunas_sin_coordenadas) > 10:
        print(f"   ... y {len(comunas_sin_coordenadas) - 10} más")

# 7. Función para obtener distancias en batch usando la API
def obtener_distancias_batch(origin, destinations, coordenadas_dict):
    """Obtiene distancias en batch (hasta 25 destinos por request) usando Distance Matrix API"""
    resultados = {}
    
    try:
        if origin not in coordenadas_dict:
            return resultados
        
        origin_coords = coordenadas_dict[origin]
        
        # La API permite hasta 25 destinos por request
        batch_size = 25
        for i in range(0, len(destinations), batch_size):
            batch_destinos = destinations[i:i+batch_size]
            destinos_coords = [coordenadas_dict[d] for d in batch_destinos if d in coordenadas_dict]
            destinos_nombres = [d for d in batch_destinos if d in coordenadas_dict]
            
            if not destinos_coords:
                continue
            
            # Llamar a la API en batch
            result = gmaps.distance_matrix(
                origins=[origin_coords],
                destinations=destinos_coords,
                mode='driving',
                units='metric',
                language='es'
            )
            
            if result['status'] == 'OK':
                elements = result['rows'][0]['elements']
                for j, element in enumerate(elements):
                    destino_nombre = destinos_nombres[j]
                    if element['status'] == 'OK':
                        # Retornar distancia en kilómetros
                        distancia_metros = element['distance']['value']
                        resultados[destino_nombre] = distancia_metros / 1000.0  # Convertir a kilómetros
                    else:
                        print(f"⚠️  Error para {origin} -> {destino_nombre}: {element['status']}")
            else:
                print(f"⚠️  Error API para batch {origin}: {result['status']}")
            
            # Pequeña pausa entre batches para evitar rate limiting
            if i + batch_size < len(destinations):
                time.sleep(0.1)
                
    except ApiError as e:
        print(f"❌ Error API para {origin}: {e}")
    except (HTTPError, Timeout) as e:
        print(f"❌ Error de conexión para {origin}: {e}")
    except Exception as e:
        print(f"❌ Error inesperado para {origin}: {e}")
    
    return resultados

# 8. Procesar distancias faltantes
print(f"\n🚀 Iniciando obtención de distancias desde API...")
print(f"   Comunas faltantes a procesar: {len(comunas_faltantes_validas)}")
print(f"   Total de comunas en matriz: {len(comunas_matriz)}")

distancias_obtenidas = 0
distancias_error = 0
celdas_actualizadas = 0

# Procesar cada comuna faltante con todas las demás
for i, comuna_faltante in enumerate(comunas_faltantes_validas, 1):
    print(f"\n📍 Procesando comuna {i}/{len(comunas_faltantes_validas)}: {comuna_faltante}")
    
    # Filtrar comunas destino que necesitan distancia (valores vacíos o 0)
    comunas_destino_necesarias = []
    for comuna_destino in comunas_matriz:
        valor_actual = df_matriz.at[comuna_faltante, comuna_destino]
        if pd.isna(valor_actual) or valor_actual == 0:
            comunas_destino_necesarias.append(comuna_destino)
    
    print(f"   Comunas destino que necesitan distancia: {len(comunas_destino_necesarias)}")
    
    if not comunas_destino_necesarias:
        print(f"   ⏭️  Todas las distancias ya están completas para {comuna_faltante}")
        continue
    
    # Obtener distancias en batch
    distancias = obtener_distancias_batch(comuna_faltante, comunas_destino_necesarias, coordenadas_dict)
    
    # Actualizar matriz con las distancias obtenidas
    for comuna_destino, distancia in distancias.items():
        if distancia is not None and distancia > 0:
            # Actualizar ambas direcciones (matriz simétrica)
            df_matriz.at[comuna_faltante, comuna_destino] = distancia
            df_matriz.at[comuna_destino, comuna_faltante] = distancia
            distancias_obtenidas += 1
            celdas_actualizadas += 2  # Se actualizan ambas direcciones
    
    distancias_error += len(comunas_destino_necesarias) - len(distancias)
    
    # Pausa entre comunas para evitar rate limiting
    if i < len(comunas_faltantes_validas):
        time.sleep(0.5)
    
    print(f"   ✅ Distancias obtenidas: {len(distancias)}/{len(comunas_destino_necesarias)}")

# 9. Guardar matriz actualizada
print(f"\n💾 Guardando matriz actualizada...")
try:
    df_matriz.to_excel(ARCHIVO_SALIDA)
    print(f"✅ Matriz guardada en {ARCHIVO_SALIDA}")
except PermissionError:
    print(f"❌ ERROR: No se pudo guardar el archivo {ARCHIVO_SALIDA}")
    print("   El archivo está abierto en otro programa. Por favor, ciérralo e intenta nuevamente.")
    exit(1)
except Exception as e:
    print(f"❌ ERROR al guardar: {e}")
    exit(1)

# 10. Reporte final
print(f"\n{'=' * 60}")
print("REPORTE FINAL")
print(f"{'=' * 60}")
print(f"✅ Distancias obtenidas exitosamente: {distancias_obtenidas}")
print(f"❌ Errores al obtener distancias: {distancias_error}")
print(f"📊 Celdas actualizadas en la matriz: {celdas_actualizadas}")
print(f"📁 Archivo guardado: {ARCHIVO_SALIDA}")
print(f"{'=' * 60}")

