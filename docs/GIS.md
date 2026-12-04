# 🗺️ Módulo SIG (GIS) de Optinet

Este documento explica cómo funciona el sistema de información geográfica
añadido a Optinet y **qué necesitas para desplegarlo, incluido el modo offline
sin Internet**.

---

## 1. Arquitectura

```
┌──────────────────────────────┐        ┌──────────────────────────────┐
│ Frontend Vue 2 + Vuetify     │        │ Backend Django + DRF         │
│ Leaflet (mapa)               │◄──────►│ /api/gis/... (GeoJSON)       │
│ /gis  (Mapa SIG)             │  JWT   │ /tiles/... (mapa base)       │
└──────────────────────────────┘        └──────────────────────────────┘
```

- **No requiere GeoDjango ni PostGIS.** Las coordenadas se guardan como
  `latitud` / `longitud` en la tabla `cuarto` y el GeoJSON se construye a mano,
  por lo que funciona igual con **SQLite** o **MySQL**.
- El mapa se dibuja con **Leaflet** (sin API key).
- El mapa base puede ser **offline** (teselas servidas por Django) o el
  OpenStreetMap público si hay conexión.

---

## 2. Modelo de datos

`Cuarto` ahora tiene dos campos opcionales:

| Campo      | Tipo              | Descripción                    |
|------------|-------------------|--------------------------------|
| `latitud`  | Decimal(10, 7)    | Entre -90 y 90                 |
| `longitud` | Decimal(10, 7)    | Entre -180 y 180               |

Se pueden editar desde **Cuartos → Editar → Ubicación Geográfica**, o cargarse
masivamente con el comando `seed_geo` (ver sección 4).

---

## 3. Endpoints de la API

Todas las rutas requieren autenticación JWT (`Authorization: Bearer ...`).

| Método | Ruta                              | Devuelve |
|--------|-----------------------------------|----------|
| GET    | `/api/gis/meta/`                  | Configuración del mapa, bounds, teselas offline y si hay mapa base vectorial. |
| GET    | `/api/gis/basemap/`               | Mapa base vectorial offline (GeoJSON generado desde un `.osm`). |
| GET    | `/api/gis/resumen/`               | Estadísticas globales (cuartos, activos, ODFs, cables, enlaces). |
| GET    | `/api/gis/cuartos/`               | `FeatureCollection` de puntos (un cuarto = un punto). |
| GET    | `/api/gis/cuartos/<id>/`          | Detalle de un cuarto: activos, ODFs y conexiones. |
| PATCH  | `/api/gis/cuartos/<id>/ubicacion/`| Mueve un cuarto: `{"latitud": 22.19, "longitud": -80.52}`. |
| GET    | `/api/gis/conexiones/`            | `FeatureCollection` de líneas (cable entre ODFs). |
| GET    | `/api/gis/enlaces/`               | `FeatureCollection` de líneas (ruta de cada enlace). |
| GET    | `/api/gis/enlaces/<id>/ruta/`     | Ruta detallada de un enlace + pasos. |
| GET    | `/tiles/<z>/<x>/<y>.png`          | Tesela del mapa base offline. |

Parámetros opcionales de `/api/gis/cuartos/`:

- `search`: filtra por código, descripción o piso.
- `estado=1`: solo cuartos habilitados.
- `incluir_sin_geo=1`: incluye cuartos sin coordenadas (geometría `null`).

### Formato GeoJSON

Los puntos usan el orden **`[longitud, latitud]`** (estándar GeoJSON):

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "id": 7,
      "geometry": { "type": "Point", "coordinates": [-82.3596, 23.1136] },
      "properties": {
        "codigo": "5",
        "descripcion": "Cuarto de Celdas",
        "estado": 1,
        "activos": 2,
        "odfs": 1,
        "puertos_total": 12,
        "puertos_ocupados": 4,
        "ocupacion": 33.3
      }
    }
  ]
}
```

---

## 4. Cargar coordenadas

### Opción A — Colocando el cuarto en el SIG

La interfaz web **no permite crear, editar ni actualizar** latitud/longitud:
las coordenadas se asignan de forma automática y exclusiva al ubicar el cuarto
en el mapa (módulo **SIG → "Sin ubicar en el mapa" → Ubicar**). En la API solo
se actualizan vía `PATCH /api/gis/cuartos/<id>/ubicacion/` (el serializer del
cuarto las tiene como solo lectura). El admin de Django queda para ajustes
excepcionales de desarrollo.

### Opción B — Un cuarto concreto

```bash
python manage.py seed_geo --codigo C-01 --lat 23.1136 --lng -82.3666
```

### Opción C — Importar un JSON

```json
{
  "C-01": [23.1136, -82.3666],
  "C-02": [23.1200, -82.3500]
}
```

```bash
python manage.py seed_geo --json cuartos.json
```

### Opción D — Datos de demostración

Rellena **solo los cuartos sin coordenadas** con puntos distribuidos alrededor
de un centro (útil para probar el mapa):

```bash
python manage.py seed_geo --demo
# Centro personalizado:
python manage.py seed_geo --demo --center 23.1136,-82.3666 --radius 0.03
```

> Para sobrescribir coordenadas existentes añade `--overwrite`.

### Datos de prueba realistas (módulos SIG y enlaces)

```bash
python manage.py seed_pruebas
```

Elimina los artefactos de pruebas anteriores y crea 12 cuartos estilo
Refinería de Cienfuegos (2 deshabilitados), ODFs con puertos, 12 cables con
conexiones (tuberías) y 4 enlaces (3 completos y 1 incompleto), con ocupación
de puertos variada para el filtro de colores. Es idempotente.

---

## 5. Mapas offline (sin Internet)

Hay tres formas de servir el mapa base desde el propio Django. La configuración
está en `apioptinet/settings.py`:

```python
GIS_BASEMAP_GEOJSON = os.path.join(BASE_DIR, 'gis_data', 'basemap.geojson')
GIS_TILES_DIR = os.path.join(BASE_DIR, 'tiles')            # o variable de entorno
GIS_MBTILES_PATH = os.path.join(GIS_TILES_DIR, 'basemap.mbtiles')
```

El frontend detecta automáticamente el modo offline llamando a
`/api/gis/meta/`. Si existe un mapa base vectorial, se usa ese (no requiere
teselas); si no, usa MBTiles/carpeta de teselas; y si tampoco hay, usa
OpenStreetMap (requiere Internet).

### Opción 0 (recomendada para un `.osm`): mapa base vectorial

Si tienes un export de OpenStreetMap (`.osm`) de la zona que te interesa
(por ejemplo, la Refinería de Cienfuegos), conviértelo a GeoJSON con el
comando incluido. **No necesita GDAL, QGIS ni Internet**:

```bash
cd apioptinet-master
python manage.py import_osm "C:\ruta\map.osm"
```

Genera `apioptinet-master/gis_data/basemap.geojson` (≈250 KB para la refinería)
y lo deja disponible en `/api/gis/basemap/`. El mapa se dibuja con Leaflet
como capas vectoriales: refinería, edificios, tanques, tuberías, vías,
ferrocarril, agua, vegetación, etc. Los elementos con `name` muestran su
nombre al pasar el ratón.

> Puedes importar cualquier otro `.osm` y el mapa se recentra automáticamente
> en la zona importada. Para elegir otro archivo de salida:
> `python manage.py import_osm mapa.osm --output gis_data/otra_zona.geojson`.

### Opción 1: un único archivo `.mbtiles`

1. Consigue/crea un mapa base de tu zona (OpenStreetMap, imagen satelital,
   plano de la ciudad, etc.).
2. Conviértelo a MBTiles. Por ejemplo, con **QGIS**:
   - *Procesos → Caja de herramientas → Raster tools → Generate XYZ tiles (MBTiles)*.
   - O con [`tilemaker`](https://github.com/systemed/tilemaker) para datos OSM.
3. Copia el archivo como:

   ```
   apioptinet-master/tiles/basemap.mbtiles
   ```

4. Listo. Django servirá las teselas en `/tiles/{z}/{x}/{y}.png`.

### Opción 2: carpeta de teselas `z/x/y.png`

1. Genera teselas raster con `gdal2tiles` (incluido en GDAL):

   ```bash
   gdal2tiles.py -z 10-17 -p raster mapa.tif salida_teselas/
   ```

   O con QGIS: *Generate XYZ tiles (Directory)*.

2. Copia la carpeta generada a:

   ```
   apioptinet-master/tiles/<z>/<x>/<y>.png
   ```

3. Verifica que exista, por ejemplo, `tiles/13/2345/3456.png`.

### Recomendaciones para mapas offline

- Limita el **zoom** (p. ej. 10–17) y el **área** para no generar miles de
  teselas innecesarias.
- Un MBTiles es más fácil de mover y respaldar que una carpeta con miles de
  archivos.
- Si usas un servidor de teselas externo (TileServer GL, GeoServer, etc.),
  indica su URL en el frontend:

  ```
  VUE_APP_MAP_TILE_URL=http://192.168.1.50:8080/data/basemap/{z}/{x}/{y}.png
  ```

---

## 6. Configuración del frontend

Variables en `.env.development` y `.env.production`:

| Variable                  | Valor por defecto            | Descripción |
|---------------------------|------------------------------|-------------|
| `VUE_APP_MAP_TILE_URL`    | *(vacío)*                    | URL de teselas. Vacío = autodetecta `/tiles` o usa OpenStreetMap. |
| `VUE_APP_MAP_ATTRIBUTION` | *(vacío)*                    | Texto de atribución del mapa base. |
| `VUE_APP_MAP_CENTER`      | `22.189051,-80.521737`       | Centro inicial `lat,lng` (refinería de Cienfuegos). |
| `VUE_APP_MAP_ZOOM`        | `15`                         | Zoom inicial. |
| `VUE_APP_MAP_MAX_ZOOM`    | `19`                         | Zoom máximo. |
| `VUE_APP_MAP_MIN_ZOOM`    | `1`                          | Zoom mínimo. |
| `VUE_APP_MAP_NO_WRAP`     | `false`                      | Evita repetir el mundo horizontalmente. |

---

## 7. Funcionalidades de la vista `/gis`

- Marcadores de cuartos tipo **pin** (icono de edificio), con **color por estado**
  o **por ocupación de puertos**; resaltan al pasar el ratón y al seleccionarlos.
- Líneas de **cables** (conexiones cable-ODF) y **rutas de enlaces**, con un halo
  blanco para que destaquen sobre el mapa base.
- Panel lateral con:
  - Activos y ODFs del cuarto, con barras de ocupación de puertos.
  - Conexiones del cuarto.
  - Ruta detallada de un enlace y su motivo si está incompleto.
- Filtro/buscador por código, descripción o piso.
- Capas activables: Mapa base, Cuartos, Cables, Enlaces.
- **Leyenda minimizable**: la cabecera *Leyenda* se puede pulsar para plegarla y
  desplegarla; plegada ocupa una sola línea para no tapar el mapa.
- Interruptor **Etiquetas**: muestra el código de cada cuarto de forma permanente
  junto a su pin (por defecto solo se ve el nombre al pasar el ratón).
- Mapa base vectorial offline con la refinería (edificios, tanques, tuberías,
  vías, ferrocarril, agua) y nombres al pasar el ratón.
- Tarjetas de resumen: cobertura geográfica, activos, puertos ODF, hilos de
  fibra y estado de enlaces.
- Botón **Ajustar vista** (encuadra el mapa base o todos los cuartos).
- Botón **Pantalla completa**: expande el mapa y el panel de detalle a toda la
  ventana (sin salir de la aplicación) para trabajar con más espacio. Se sale
  con el mismo botón o con la tecla `Esc`; el mapa se reajusta automáticamente.
- **Mover cuartos (opcional)**: por defecto el mapa solo se navega. El botón
  *Mover cuartos* activa el modo reubicación; se pueden arrastrar **varios**
  cuartos y los cambios se acumulan (el indicador muestra cuántos hay). Al
  pulsar **Terminar edición** se pregunta si guardar:
  - **Guardar cambios**: envía un `PATCH /api/gis/cuartos/<id>/ubicacion/` por
    cada cuarto (secuencial, con reintento) y recalcula las rutas de fibra.
  - **Descartar**: revierte todos los pines y extremos a su posición original.
  - **Cancelar**: cierra el diálogo y sigue en modo edición.

  Mientras se arrastra un cuarto, los **extremos de cables y enlaces** que
  estaban anclados a él se mueven en vivo con el marcador. Los usuarios con rol
  *Supervisor* no ven este botón (acceso de solo lectura).

---

## 8. Puesta en marcha

```bash
# Backend
cd apioptinet-master
python manage.py migrate
python manage.py import_osm "C:\ruta\map.osm"   # mapa base offline (opcional)
python manage.py seed_geo --demo      # opcional, para ver el mapa con datos
python manage.py runserver

# Frontend
cd optinet-master
npm install
npm run serve
```

Abre `/gis` en la aplicación.

---

## 9. Solución de problemas

| Síntoma | Causa / solución |
|---------|------------------|
| El mapa aparece gris | No hay mapa base offline ni Internet. Ejecuta `python manage.py import_osm <archivo.osm>` o coloca `tiles/basemap.mbtiles`. |
| No aparece ningún cuarto | Ningún cuarto tiene latitud/longitud. Usa `seed_geo` o edítalos. |
| Las líneas no aparecen | Los ODFs de la conexión pertenecen a cuartos sin coordenadas. |
| `ERR_OSSL_EVP_UNSUPPORTED` al compilar | Node moderno con webpack 4. Usa `set NODE_OPTIONS=--openssl-legacy-provider` antes de `npm run serve`. |
| Los iconos por defecto de Leaflet no cargan | No se usan iconos de imagen: los cuartos son `circleMarker` vectoriales. |

---

## 10. Posibles ampliaciones

- **Routing real por calles**: añadir OSRM/Valhalla offline y ajustar los
  segmentos para seguir la geometría de las calles (hoy las líneas unen
  cuartos directamente).
- **PostGIS/GeoDjango**: si necesitas consultas espaciales (distancias, buffers,
  intersecciones), migrar a PostGIS y usar `django.contrib.gis`.
- **Geometría real de cables**: guardar la polilínea del trazado físico del
  cable en lugar de una recta entre cuartos.
- **Clustering**: agrupar marcadores cuando hay muchos cuartos (plugin
  `leaflet.markercluster`).
