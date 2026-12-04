"""
Comando para asignar coordenadas geográficas a los cuartos.

Ejemplos:

    # Asignar una coordenada concreta a un cuarto
    python manage.py seed_geo --codigo C-01 --lat 23.1136 --lng -82.3666

    # Rellenar (solo los que no tienen coordenadas) con puntos de demostración
    # distribuidos alrededor de La Habana
    python manage.py seed_geo --demo

    # Importar un archivo JSON: {"C-01": [23.1136, -82.3666], ...}
    python manage.py seed_geo --json cuartos.json
"""

import json
import math
import os
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError

from api.models import Cuarto


class Command(BaseCommand):
    help = 'Asigna latitud/longitud a los cuartos para el módulo SIG.'

    def add_arguments(self, parser):
        parser.add_argument('--codigo', help='Código del cuarto a actualizar.')
        parser.add_argument('--lat', type=float, help='Latitud del cuarto.')
        parser.add_argument('--lng', type=float, help='Longitud del cuarto.')
        parser.add_argument(
            '--json',
            help='Archivo JSON con el formato {"codigo": [lat, lng], ...}.',
        )
        parser.add_argument(
            '--demo',
            action='store_true',
            help='Rellena los cuartos sin coordenadas con puntos de demostración.',
        )
        parser.add_argument(
            '--center',
            default='23.1136,-82.3666',
            help='Centro "lat,lng" para el modo --demo (por defecto La Habana).',
        )
        parser.add_argument(
            '--radius',
            type=float,
            default=0.02,
            help='Radio en grados para dispersar los puntos de demostración.',
        )
        parser.add_argument(
            '--overwrite',
            action='store_true',
            help='Sobrescribe coordenadas ya existentes.',
        )

    def handle(self, *args, **options):
        if options['codigo']:
            self._update_one(options)
        elif options['json']:
            self._import_json(options)
        elif options['demo']:
            self._demo(options)
        else:
            raise CommandError(
                'Indica --codigo/--lat/--lng, --json o --demo.'
            )

    # ------------------------------------------------------------------
    def _update_one(self, options):
        if options['lat'] is None or options['lng'] is None:
            raise CommandError('--codigo requiere --lat y --lng.')

        try:
            cuarto = Cuarto.objects.get(codigo=options['codigo'])
        except Cuarto.DoesNotExist:
            raise CommandError(f'No existe un cuarto con código "{options["codigo"]}".')

        self._set_coords(cuarto, options['lat'], options['lng'])
        self.stdout.write(self.style.SUCCESS(
            f'Cuarto {cuarto.codigo}: ({cuarto.latitud}, {cuarto.longitud})'
        ))

    def _import_json(self, options):
        path = options['json']
        if not os.path.isfile(path):
            raise CommandError(f'No se encontró el archivo: {path}')

        with open(path, 'r', encoding='utf-8') as handle:
            data = json.load(handle)

        actualizados = 0
        for codigo, coords in data.items():
            if not isinstance(coords, (list, tuple)) or len(coords) != 2:
                self.stdout.write(self.style.WARNING(
                    f'Se omite {codigo}: se esperaba [lat, lng].'
                ))
                continue
            try:
                cuarto = Cuarto.objects.get(codigo=codigo)
            except Cuarto.DoesNotExist:
                self.stdout.write(self.style.WARNING(
                    f'Se omite {codigo}: no existe.'
                ))
                continue
            self._set_coords(cuarto, coords[0], coords[1], options['overwrite'])
            actualizados += 1

        self.stdout.write(self.style.SUCCESS(
            f'Coordenadas actualizadas: {actualizados}'
        ))

    def _demo(self, options):
        try:
            lat_center, lng_center = [
                float(part) for part in options['center'].split(',')
            ]
        except ValueError:
            raise CommandError('--center debe tener el formato "lat,lng".')

        cuartos = Cuarto.objects.all().order_by('codigo')
        if not options['overwrite']:
            cuartos = cuartos.filter(latitud__isnull=True) | cuartos.filter(
                longitud__isnull=True
            )

        cuartos = list(cuartos)
        total = len(cuartos)
        if not total:
            self.stdout.write('No hay cuartos que actualizar.')
            return

        radius = options['radius']
        for index, cuarto in enumerate(cuartos):
            angle = (2 * math.pi * index) / total
            # Anillos concéntricos para separar los puntos.
            ring = 0.35 + (0.65 * (index % 3) / 2)
            lat = lat_center + (radius * ring * math.sin(angle))
            lng = lng_center + (radius * ring * math.cos(angle))
            self._set_coords(cuarto, lat, lng, options['overwrite'])

        self.stdout.write(self.style.SUCCESS(
            f'Coordenadas de demostración asignadas a {total} cuarto(s).'
        ))

    # ------------------------------------------------------------------
    @staticmethod
    def _set_coords(cuarto, lat, lng, overwrite=True):
        if not overwrite and cuarto.latitud is not None and cuarto.longitud is not None:
            return
        cuarto.latitud = Decimal(str(round(float(lat), 7)))
        cuarto.longitud = Decimal(str(round(float(lng), 7)))
        cuarto.save(update_fields=['latitud', 'longitud'])
