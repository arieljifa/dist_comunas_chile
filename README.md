# Mapeo y Completado de Matrices de Distancia - Comunas de Chile

Este proyecto contiene scripts para mapear y completar matrices de distancia entre comunas de Chile utilizando múltiples fuentes de datos, incluyendo archivos Excel existentes y la Google Distance Matrix API.

## Descripción

El proyecto consta de dos scripts principales:

1. **`mapeo.py`**: Realiza el mapeo y trasplante de datos de distancia desde una matriz origen hacia una matriz base, utilizando coincidencia difusa (fuzzy matching) y excepciones personalizadas.

2. **`completar_distancias_api.py`**: Completa distancias faltantes usando la Google Distance Matrix API para comunas específicas que no tienen datos en la matriz base.

## Requisitos

### Python
- Python 3.13 (recomendado según Pipfile) o Python 3.7+

### Dependencias

Instala las dependencias usando uno de los siguientes métodos:

**Opción 1: Usando pip**
```bash
pip install -r requirements.txt
```

**Opción 2: Usando Pipenv**
```bash
pipenv install
```

Las dependencias incluyen:
- `pandas` - Manipulación de datos y archivos Excel
- `openpyxl` - Lectura/escritura de archivos Excel
- `thefuzz` - Coincidencia difusa de strings
- `python-Levenshtein` - Optimización para fuzzy matching
- `googlemaps` - Cliente para Google Maps API (Distance Matrix)

### Configuración de API Key

Para usar `completar_distancias_api.py`, necesitas una API Key de Google Maps:

1. Obtén una API Key desde [Google Cloud Console](https://console.cloud.google.com/)
2. Habilita la API "Distance Matrix API"

3. Configura tu API key usando uno de estos métodos:

   **Opción 1: Variable de entorno (recomendado)**
   
   Windows PowerShell:
   ```powershell
   $env:GOOGLE_MAPS_API_KEY='tu_api_key_aqui'
   ```
   
   Linux/Mac:
   ```bash
   export GOOGLE_MAPS_API_KEY='tu_api_key_aqui'
   ```
   
   **Opción 2: Archivo config.env**
   
   - Copia el archivo `config.example.env` a `config.env`
   - Edita `config.env` y reemplaza `tu_api_key_aqui` con tu API key real
   - El archivo `config.env` está en `.gitignore` para no subir credenciales

**Nota de seguridad**: Nunca subas tu API key al repositorio. Usa variables de entorno o el archivo `config.env` (que está en `.gitignore`).

## Estructura de Archivos

```
.
├── mapeo.py                          # Script principal de mapeo
├── completar_distancias_api.py       # Script para completar con Google API
├── excepciones_mapeo.json            # Mapeos manuales de nombres de comunas
├── comunas_faltantes.json            # Lista de comunas a completar con API
├── config.example.env                # Plantilla de configuración (copia a config.env)
├── .gitignore                        # Archivos ignorados por git
├── material/
│   ├── Matriz-Distancia2018.xlsx         # Matriz origen (datos históricos)
│   ├── matriz_base_comunas.xlsx          # Matriz base de destino
│   ├── MATRIZ_FINAL_COMPLETA.xlsx        # Matriz completada (generada por mapeo.py)
│   ├── MATRIZ_FINAL_COMPLETA_POST_GOOGLE.xlsx  # Matriz con datos de API (generada)
│   └── comunas_chile.csv                  # Coordenadas de comunas
├── requirements.txt
├── Pipfile
└── README.md
```

## Uso

### Paso 1: Mapeo inicial (`mapeo.py`)

1. Asegúrate de tener los archivos necesarios en la carpeta `material/`:
   - `Matriz-Distancia2018.xlsx` - Matriz origen con distancias históricas
   - `matriz_base_comunas.xlsx` - Matriz base vacía o parcialmente completada

2. Ejecuta el script:
```bash
python mapeo.py
```

3. El archivo resultado se generará en:
   - `material/MATRIZ_FINAL_COMPLETA.xlsx`

#### Características de mapeo.py:

- **Normalización**: Limpia y normaliza nombres a mayúsculas
- **Fuzzy matching**: Encuentra coincidencias con similitud ≥ 95%
- **Excepciones personalizadas**: Usa `excepciones_mapeo.json` para mapeos manuales
- **Reporte detallado**: Muestra excepciones encontradas y comunas sin par

### Paso 2: Completar distancias faltantes (`completar_distancias_api.py`)

1. Crea o edita `comunas_faltantes.json` con la lista de comunas que necesitan distancias:
[
  "COMUNA1",
  "COMUNA2",
  "COMUNA3"
]
```

2. Ejecuta el script:
```bash
python completar_distancias_api.py
```

3. El archivo resultado se generará en:
   - `material/MATRIZ_FINAL_COMPLETA_POST_GOOGLE.xlsx`

#### Características de completar_distancias_api.py:

- **Batch requests**: Procesa hasta 25 destinos por petición (optimizado)
- **Acumulación inteligente**: Si existe un archivo POST_GOOGLE previo, acumula cambios sobre él
- **Solo completa faltantes**: Solo procesa celdas vacías o con valor 0
- **Matriz simétrica**: Actualiza ambas direcciones automáticamente
- **Rate limiting**: Incluye pausas para evitar exceder cuotas de API

#### Ejemplo de uso:

Si ejecutas el script múltiples veces con diferentes `comunas_faltantes.json`, los cambios se acumularán en el mismo archivo de salida.

## Funcionamiento Detallado

### mapeo.py - Proceso Paso a Paso

1. **Carga de archivos**: 
   - Lee la matriz origen saltando las primeras 3 filas vacías
   - Lee la matriz base y fuerza la conversión a float

2. **Carga de excepciones**:
   - Carga mapeos manuales desde `excepciones_mapeo.json`
   - Normaliza nombres a mayúsculas

3. **Normalización**:
   - Limpia y normaliza todos los nombres (filas y columnas) a mayúsculas

4. **Mapeo inteligente**:
   - Primero verifica excepciones manuales
   - Luego usa `thefuzz` para encontrar coincidencias (score ≥ 95%)
   - Registra excepciones (comunas no encontradas)

5. **Trasplante de datos**:
   - Recorre todas las celdas de la matriz base
   - Busca el valor correspondiente en la matriz origen usando el mapeo
   - Reemplaza solo valores válidos (no nulos)

6. **Generación de reporte**:
   - Muestra excepciones aplicadas manualmente
   - Muestra el número de celdas reemplazadas
   - Lista comunas que no pudieron ser mapeadas
   - Lista comunas del origen que no tienen par

### completar_distancias_api.py - Proceso Paso a Paso

1. **Verificación de API Key**: Valida que la API key esté configurada

2. **Carga de comunas faltantes**: Lee `comunas_faltantes.json`

3. **Carga de matriz**: 
   - Si existe `MATRIZ_FINAL_COMPLETA_POST_GOOGLE.xlsx`, lo usa como base
   - Si no existe, usa `MATRIZ_FINAL_COMPLETA.xlsx`

4. **Carga de coordenadas**: Lee coordenadas desde `comunas_chile.csv`

5. **Procesamiento en batch**:
   - Para cada comuna faltante, filtra destinos que necesitan distancia
   - Procesa en batches de 25 destinos por petición HTTP
   - Obtiene distancias desde Google Distance Matrix API

6. **Actualización de matriz**:
   - Actualiza ambas direcciones (matriz simétrica)
   - Solo actualiza celdas vacías o con valor 0

7. **Guardado y reporte**: Guarda la matriz y muestra estadísticas

## Salida y Reportes

### mapeo.py - Ejemplo de salida:

```
Cargando archivos desde carpeta material/...
✅ Cargadas 43 excepciones de mapeo desde excepciones_mapeo.json
Mapeando nombres y detectando excepciones...
Verificando comunas de Matriz-Distancia2018 sin par en matriz_base...

--- REPORTE FINAL ---
📝 EXCEPCIONES APLICADAS: 43 mapeos personalizados utilizados:
   - ACHAO -> QUINCHAO
   - ...
✅ ÉXITO: Se reemplazaron 15234 celdas.
❌ EXCEPCIONES: 3 comunas de matriz_base no encontradas en Matriz-Distancia2018.

⚠️  COMUNAS SIN PAR: 15 comunas de Matriz-Distancia2018 no tienen par en matriz_base.

Archivo generado: material/MATRIZ_FINAL_COMPLETA.xlsx
```

### completar_distancias_api.py - Ejemplo de salida:

```
============================================================
Completar Distancias con Distance Matrix API
============================================================

📋 Verificando configuración de API...
✅ API Key configurada correctamente

📂 Cargando comunas_faltantes.json...
✅ Cargadas 33 comunas faltantes

📊 Cargando matriz desde material/MATRIZ_FINAL_COMPLETA_POST_GOOGLE.xlsx...
✅ Matriz cargada: 346 x 346

🚀 Iniciando obtención de distancias desde API...
   Comunas faltantes a procesar: 33
   Total de comunas en matriz: 346

📍 Procesando comuna 1/33: CERRILLOS
   Comunas destino que necesitan distancia: 304
   ✅ Distancias obtenidas: 304/304

...

============================================================
REPORTE FINAL
============================================================
✅ Distancias obtenidas exitosamente: 10044
❌ Errores al obtener distancias: 0
📊 Celdas actualizadas en la matriz: 20088
📁 Archivo guardado: material/MATRIZ_FINAL_COMPLETA_POST_GOOGLE.xlsx
============================================================
```

## Archivos de Configuración

### excepciones_mapeo.json

Archivo JSON con mapeos manuales de nombres de comunas. Formato:

{
  "NOMBRE_EN_ORIGEN": "NOMBRE_EN_DESTINO",
  "Achao": "Quinchao",
  "Baquedano": "Sierra Gorda"
}
```

### comunas_faltantes.json

Lista de comunas que necesitan ser completadas con la API. Formato:

[
  "COMUNA1",
  "COMUNA2",
  "COMUNA3"
]
```

## Solución de Problemas

### Error: FileNotFoundError

- Verifica que los archivos necesarios estén en la carpeta `material/`
- Verifica que los nombres de archivo sean exactamente los esperados

### Error: ModuleNotFoundError

- Instala las dependencias: `pip install -r requirements.txt`
- Si usas Pipenv, ejecuta: `pipenv install`

### Error: PermissionError al guardar

- Cierra el archivo Excel si está abierto en otro programa
- Verifica permisos de escritura en la carpeta `material/`

### Muchas excepciones (comunas no encontradas) en mapeo.py

- Revisa los nombres en ambos archivos Excel
- Agrega mapeos manuales en `excepciones_mapeo.json`
- Considera ajustar el umbral de similitud (actualmente 95%) en el código

### Error: API Key no válida en completar_distancias_api.py

- Verifica que la API key esté correctamente configurada (variable de entorno o config.env)
- Asegúrate de que la Distance Matrix API esté habilitada en Google Cloud Console
- Verifica que la API key tenga los permisos necesarios
- Si usas config.env, verifica que el archivo exista y tenga el formato correcto (GOOGLE_MAPS_API_KEY=tu_key)

### Distancias no se están obteniendo

- Verifica que las comunas en `comunas_faltantes.json` existan en la matriz
- Revisa que las comunas tengan coordenadas válidas en `comunas_chile.csv`
- Revisa los límites de cuota de tu API key de Google

## Autor

Proyecto de mapeo y completado de distancias entre comunas de Chile.
