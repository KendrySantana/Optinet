"""
Importa un archivo OSM (XML, export de openstreetmap.org) y lo convierte en un
GeoJSON vectorial que Leaflet puede dibujar como mapa base, sin teselas y sin
conexión a Internet.

Uso típico:

    python manage.py import_osm "C:\\ruta\\map.osm"

    # Guardar en otra ruta
    python manage.py import_osm map.osm --output gis_data/refineria.geojson

El resultado se sirve en ``GET /api/gis/basemap/`` y el frontend lo detecta
automáticamente en ``GET /api/gis/meta/``.

No necesita GDAL, PostGIS ni ningún paquete externo: solo la librería estándar.
"""

import json
import math
import os
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

# Capas que se dibujan como áreas (si el way está cerrado).
AREA_LAYERS = {
    'agua',
    'vegetacion',
    'humedal',
    'industrial',
    'refineria',
    'parqueo',
    'edificios',
    'tanques',
    'muelles',
    'plantas',
    'energia_area',
}

# Orden de dibujo: primero áreas, luego líneas, al final puntos.
LAYER_RANK = {
    'agua': 0,
    'vegetacion': 0,
    'humedal': 0,
    'industrial': 0,
    'parqueo': 0,
    'refineria': 1,
    'edificios': 2,
    'tanques': 3,
    'muelles': 3,
    'plantas': 3,
    'energia_area': 3,
    'vias': 4,
    'rios': 4,
    'ferrocarril': 5,
    'tuberias': 5,
    'energia': 5,
    'costa': 5,
    'cerca': 6,
    'etiquetas': 7,
}

# Etiquetas que se conservan en las propiedades del GeoJSON.
KEEP_TAGS = (
    'name',
    'ref',
    'highway',
    'railway',
    'man_made',
    'building',
    'landuse',
    'natural',
    'water',
    'waterway',
    'power',
    'substation',
    'voltage',
    'operator',
    'barrier',
    'industrial',
    'amenity',
    'surface',
    'lanes',
    'maxspeed',
    'usage',
    'service',
    'plant:source',
    'start_date',
)


def classify(tags):
    """Devuelve la capa de dibujo a la que pertenece un elemento OSM."""
    if tags.get('industrial') == 'refinery':
        return 'refineria'
    if tags.get('building'):
        return 'edificios'
    if tags.get('man_made') == 'storage_tank':
        return 'tanques'
    if tags.get('man_made') == 'pipeline' or tags.get('barrier') == 'pipeline':
        return 'tuberias'
    if tags.get('man_made') == 'pier':
        return 'muelles'
    if tags.get('man_made') == 'works' or tags.get('power') == 'plant':
        return 'plantas'
    if tags.get('power') == 'substation':
        return 'energia_area'
    if tags.get('power') == 'line':
        return 'energia'
    if tags.get('railway'):
        return 'ferrocarril'
    if tags.get('highway'):
        return 'vias'
    if tags.get('waterway'):
        return 'rios'
    if tags.get('natural') == 'wetland':
        return 'humedal'
    if tags.get('natural') in ('water', 'bay') or tags.get('water'):
        return 'agua'
    if tags.get('natural') == 'coastline':
        return 'costa'
    if tags.get('natural') == 'wood' or tags.get('landuse') == 'forest':
        return 'vegetacion'
    if tags.get('landuse') == 'industrial':
        return 'industrial'
    if tags.get('amenity') == 'parking':
        return 'parqueo'
    if tags.get('barrier') == 'fence':
        return 'cerca'
    return None


def _round_ring(refs, nodes):
    """Convierte referencias de nodos a coordenadas [lon, lat] redondeadas."""
    coords = []
    for ref in refs:
        node = nodes.get(ref)
        if node is None:
            return None
        lon = round(node[1], 6)
        lat = round(node[0], 6)
        if coords and coords[-1] == [lon, lat]:
            continue
        coords.append([lon, lat])
    return coords


def _assemble_rings(way_ids, ways):
    """Une varios ways en anillos cerrados (para multipolígonos)."""
    segments = []
    for way_id in way_ids:
        entry = ways.get(way_id)
        if not entry:
            continue
        refs = entry[0]
        if refs and len(refs) >= 2:
            segments.append(list(refs))

    rings = []
    while segments:
        ring = segments.pop(0)
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for index, segment in enumerate(segments):
                if segment[0] == ring[-1]:
                    ring.extend(segment[1:])
                elif segment[-1] == ring[-1]:
                    ring.extend(reversed(segment[:-1]))
                elif segment[-1] == ring[0]:
                    ring[:0] = segment[:-1]
                elif segment[0] == ring[0]:
                    ring[:0] = list(reversed(segment[1:]))
                else:
                    continue
                segments.pop(index)
                changed = True
                break
        if len(ring) >= 4 and ring[0] == ring[-1]:
            rings.append(ring)
    return rings


def _bbox(coords):
    lons = [point[0] for point in coords]
    lats = [point[1] for point in coords]
    return [[min(lons), min(lats)], [max(lons), max(lats)]]


def _feature_bbox(geometry):
    if geometry['type'] == 'Point':
        point = geometry['coordinates']
        return [[point[0], point[1]], [point[0], point[1]]]
    if geometry['type'] == 'LineString':
        return _bbox(geometry['coordinates'])
    if geometry['type'] == 'Polygon':
        return _bbox(geometry['coordinates'][0])
    if geometry['type'] == 'MultiPolygon':
        points = [point for polygon in geometry['coordinates'] for point in polygon[0]]
        return _bbox(points)
    return None


def _merge_bbox(boxes):
    boxes = [box for box in boxes if box]
    if not boxes:
        return None
    return [
        [min(box[0][0] for box in boxes), min(box[0][1] for box in boxes)],
        [max(box[1][0] for box in boxes), max(box[1][1] for box in boxes)],
    ]


def _zoom_for_bounds(bounds, pixels=1000):
    """Zoom de Leaflet que encuadra el área con un poco de contexto."""
    if not bounds:
        return 15
    span_lon = max(bounds[1][0] - bounds[0][0], 1e-6)
    span_lat = max(bounds[1][1] - bounds[0][1], 1e-6)
    span = max(span_lon, span_lat * 1.3)
    zoom = math.log2((360.0 * pixels) / (256.0 * span))
    return int(max(13, min(17, round(zoom))))


class Command(BaseCommand):
    help = 'Convierte un archivo .osm de OpenStreetMap en un mapa base GeoJSON offline.'

    def add_arguments(self, parser):
        parser.add_argument('osm', help='Ruta del archivo .osm (XML) a importar.')
        parser.add_argument(
            '--output',
            default=None,
            help='Ruta del GeoJSON de salida (por defecto GIS_BASEMAP_GEOJSON).',
        )

    def handle(self, *args, **options):
        osm_path = options['osm']
        if not os.path.isfile(osm_path):
            raise CommandError(f'No se encontró el archivo: {osm_path}')

        output = options['output'] or getattr(
            settings,
            'GIS_BASEMAP_GEOJSON',
            os.path.join(settings.BASE_DIR, 'gis_data', 'basemap.geojson'),
        )

        self.stdout.write(f'Leyendo {osm_path} ...')
        nodes, ways, relations, named_nodes = self._read_osm(osm_path)
        self.stdout.write(
            f'  nodos={len(nodes)}  ways={len(ways)}  relaciones={len(relations)}'
        )

        features = []
        features.extend(self._way_features(nodes, ways))
        features.extend(self._relation_features(nodes, ways, relations))
        features.extend(self._named_node_features(named_nodes))

        features.sort(key=lambda item: LAYER_RANK.get(item['properties']['layer'], 9))
        for index, feature in enumerate(features, start=1):
            feature['id'] = index

        layers = Counter(feature['properties']['layer'] for feature in features)
        focus = next(
            (
                feature
                for feature in features
                if feature['properties'].get('layer') == 'refineria'
            ),
            None,
        )
        focus_bounds = _feature_bbox(focus['geometry']) if focus else None
        all_bounds = _merge_bbox(
            [_feature_bbox(feature['geometry']) for feature in features]
        )
        bounds = focus_bounds or all_bounds
        center = None
        if bounds:
            center = [
                round((bounds[0][0] + bounds[1][0]) / 2, 6),
                round((bounds[0][1] + bounds[1][1]) / 2, 6),
            ]

        name = 'Mapa base'
        if focus:
            name = focus['properties'].get('name') or name

        data = {
            'type': 'FeatureCollection',
            'meta': {
                'name': name,
                'source': 'OpenStreetMap',
                'generated_at': datetime.now(timezone.utc).isoformat(timespec='seconds'),
                'bounds': bounds,
                'all_bounds': all_bounds,
                'center': center,
                'zoom': _zoom_for_bounds(bounds),
                'features': len(features),
                'layers': dict(layers),
            },
            'features': features,
        }

        os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
        with open(output, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, ensure_ascii=False, separators=(',', ':'))

        size_kb = os.path.getsize(output) / 1024
        self.stdout.write(self.style.SUCCESS(
            f'GeoJSON generado: {output} ({size_kb:.0f} KB, {len(features)} elementos)'
        ))
        self.stdout.write(f'  Capas: {dict(layers.most_common())}')
        self.stdout.write(f'  Centro: {center}  Zoom: {data["meta"]["zoom"]}')

    # ------------------------------------------------------------------
    def _read_osm(self, path):
        nodes = {}
        ways = {}
        relations = []
        named_nodes = []

        for event, element in ET.iterparse(path, events=('end',)):
            if element.tag == 'node':
                node_id = element.get('id')
                try:
                    lat = float(element.get('lat'))
                    lon = float(element.get('lon'))
                except (TypeError, ValueError):
                    lat = lon = None
                if lat is not None:
                    nodes[node_id] = (lat, lon)
                    tags = {
                        tag.get('k'): tag.get('v')
                        for tag in element.findall('tag')
                    }
                    if tags.get('name'):
                        named_nodes.append(
                            {'id': node_id, 'lat': lat, 'lon': lon, 'tags': tags}
                        )
            elif element.tag == 'way':
                refs = [nd.get('ref') for nd in element.findall('nd')]
                tags = {
                    tag.get('k'): tag.get('v') for tag in element.findall('tag')
                }
                ways[element.get('id')] = (refs, tags)
            elif element.tag == 'relation':
                tags = {
                    tag.get('k'): tag.get('v') for tag in element.findall('tag')
                }
                members = [
                    (member.get('type'), member.get('ref'), member.get('role'))
                    for member in element.findall('member')
                ]
                relations.append({'id': element.get('id'), 'tags': tags, 'members': members})

            # Solo se libera el elemento padre; limpiar los hijos (tag/nd/member)
            # antes de que el padre los lea borraría sus atributos.
            if element.tag in ('node', 'way', 'relation'):
                element.clear()

        return nodes, ways, relations, named_nodes

    # ------------------------------------------------------------------
    def _properties(self, tags, layer):
        properties = {'layer': layer}
        for key in KEEP_TAGS:
            value = tags.get(key)
            if value is not None:
                properties[key] = value
        return properties

    def _way_features(self, nodes, ways):
        features = []
        for way_id, (refs, tags) in ways.items():
            layer = classify(tags)
            if not layer or not tags:
                continue

            coords = _round_ring(refs, nodes)
            if not coords or len(coords) < 2:
                continue

            closed = len(coords) >= 4 and coords[0] == coords[-1]
            if layer in AREA_LAYERS and closed:
                geometry = {'type': 'Polygon', 'coordinates': [coords]}
            elif layer in AREA_LAYERS and len(coords) >= 4:
                # Área no cerrada (datos incompletos): se dibuja como línea.
                geometry = {'type': 'LineString', 'coordinates': coords}
            else:
                geometry = {'type': 'LineString', 'coordinates': coords}

            features.append({
                'type': 'Feature',
                'properties': self._properties(tags, layer),
                'geometry': geometry,
                'osm': f'way/{way_id}',
            })
        return features

    def _relation_features(self, nodes, ways, relations):
        features = []
        for relation in relations:
            tags = relation['tags']
            if tags.get('type') != 'multipolygon':
                continue
            layer = classify(tags)
            if layer not in AREA_LAYERS:
                continue

            outer_ways = [
                ref
                for kind, ref, role in relation['members']
                if kind == 'way' and role in (None, '', 'outer')
            ]
            if not outer_ways or len(outer_ways) > 200:
                continue
            if sum(1 for ref in outer_ways if ref in ways) < len(outer_ways) * 0.8:
                continue

            rings = []
            for ring in _assemble_rings(outer_ways, ways):
                coords = _round_ring(ring, nodes)
                if coords and len(coords) >= 4:
                    rings.append([coords])

            if not rings:
                continue

            geometry = (
                {'type': 'Polygon', 'coordinates': rings[0]}
                if len(rings) == 1
                else {'type': 'MultiPolygon', 'coordinates': rings}
            )
            properties = self._properties(tags, layer)
            features.append({
                'type': 'Feature',
                'properties': properties,
                'geometry': geometry,
                'osm': f'relation/{relation["id"]}',
            })
        return features

    def _named_node_features(self, named_nodes):
        """Nodos con nombre (p. ej. salidas de autopista) como etiquetas."""
        features = []
        for node in named_nodes:
            features.append({
                'type': 'Feature',
                'properties': self._properties(node['tags'], 'etiquetas'),
                'geometry': {
                    'type': 'Point',
                    'coordinates': [round(node['lon'], 6), round(node['lat'], 6)],
                },
                'osm': f'node/{node["id"]}',
            })
        return features
