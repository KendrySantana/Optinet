# -*- coding: utf-8 -*-
"""
Datos de prueba realistas para el módulo SIG.

Recrea completamente el conjunto de datos de pruebas:
1. Elimina los artefactos de pruebas anteriores (PRB-*, TEST, TEST-C,
   ODF-PRB-*, ODF '234'/'456', cable '23', CBL-PRB-*...).
2. Crea 12 cuartos nuevos estilo Refinería de Cienfuegos (10 habilitados y
   2 deshabilitados, para ver los colores verde/rojo de la leyenda), cada
   uno con su ODF y gran parte con activos con puertos FO.
3. Crea 12 cables con sus conexiones cable-ODF (tuberías del mapa),
   interconectando los cuartos nuevos entre sí y con los demo.
4. Crea 4 enlaces: 3 completos (línea morada) y 1 incompleto (línea naranja
   con motivo), y un segmento con requiere_revision.
5. Distribuye puertos ODF ocupados (~30/50/85 %) para el filtro de colores
   por ocupación.

Es idempotente: puede ejecutarse varias veces, reposubiendo lo que falte.

Uso:  python manage.py seed_pruebas
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db.models import Q

from api.models import (
    Activo,
    Cable,
    ConexionCableOdf,
    Cuarto,
    Enlace,
    Hilo,
    Odf,
    PuertoFo,
    PuertosOdf,
    SegmentoEnlace,
    TipoCable,
    TipoOdf,
)

# (codigo, piso, descripcion, latitud, longitud, estado)
CUARTOS = [
    ('TORRE-COM', '1', 'Torre de comunicaciones', '22.1961200', '-80.5168200', 1),
    ('SUBESTACION', '1', 'Subestación eléctrica', '22.1901500', '-80.5132800', 1),
    ('TALLER-FO', '1', 'Taller de fibra óptica', '22.1978500', '-80.5224000', 1),
    ('ALMACEN-FO', '1', 'Almacén de materiales FO (fuera de servicio)', '22.1986000', '-80.5211500', 0),
    ('PT-AGUA', '2', 'Planta de tratamiento de agua', '22.1932000', '-80.5109000', 1),
    ('PT-AMON', '2', 'Planta de amoníaco', '22.1920500', '-80.5093500', 1),
    ('DOSIF-01', '1', 'Dosificación química', '22.1872000', '-80.5117500', 1),
    ('CRUJO-01', '1', 'Cuarto de bombas de crudo', '22.1954000', '-80.5070500', 1),
    ('VACIO-01', '1', 'Planta de vacío (fuera de servicio)', '22.1899000', '-80.5058000', 0),
    ('CONTROL-01', '2', 'Sala de control central', '22.1943500', '-80.5146500', 1),
    ('PUERTO-INT', '1', 'Muelle de internación', '22.1997500', '-80.5170000', 1),
    ('ENERGIA-01', '1', 'Cuarto de energía', '22.1913500', '-80.5156000', 1),
]

# (codigo, cuarto, cant_puertos)  tipo: 12 o 24
ODFS = [
    ('ODF-TORRE-01', 'TORRE-COM', 24),
    ('ODF-SUBEST-01', 'SUBESTACION', 24),
    ('ODF-TALLER-01', 'TALLER-FO', 12),
    ('ODF-ALM-01', 'ALMACEN-FO', 12),
    ('ODF-AGUA-01', 'PT-AGUA', 12),
    ('ODF-AMON-01', 'PT-AMON', 12),
    ('ODF-DOSIF-01', 'DOSIF-01', 12),
    ('ODF-CRUJO-01', 'CRUJO-01', 12),
    ('ODF-VACIO-01', 'VACIO-01', 12),
    ('ODF-CTRL-01', 'CONTROL-01', 24),
    ('ODF-PINT-01', 'PUERTO-INT', 12),
    ('ODF-ENER-01', 'ENERGIA-01', 12),
]

# (codigo, tipo_activo_id, descripcion, cuarto, puertos)
ACTIVOS = [
    ('RT-TORRE-01', 2, 'Router de la torre de comunicaciones', 'TORRE-COM', 2),
    ('SW-CTRL-01', 3, 'Switch de la sala de control', 'CONTROL-01', 2),
    ('SW-SUBEST-01', 3, 'Switch de la subestación', 'SUBESTACION', 2),
    ('RT-PINT-01', 2, 'Router del muelle de internación', 'PUERTO-INT', 2),
    ('SW-AMON-01', 3, 'Switch de la planta de amoníaco', 'PT-AMON', 2),
    ('SW-AGUA-01', 3, 'Switch de la planta de agua', 'PT-AGUA', 2),
]

# (cable, odf_a, odf_b, cant_hilos)
CONEXIONES = [
    ('CBL-SIG-01', 'ODF-TORRE-01', 'ODF-P1-02', 6),
    ('CBL-SIG-02', 'ODF-TORRE-01', 'ODF-P2-01', 6),
    ('CBL-SIG-03', 'ODF-TORRE-01', 'ODF-SUBEST-01', 6),
    ('CBL-SIG-04', 'ODF-SUBEST-01', 'ODF-CTRL-01', 6),
    ('CBL-SIG-05', 'ODF-CTRL-01', 'ODF-AGUA-01', 4),
    ('CBL-SIG-06', 'ODF-AGUA-01', 'ODF-AMON-01', 4),
    ('CBL-SIG-07', 'ODF-SUBEST-01', 'ODF-DOSIF-01', 4),
    ('CBL-SIG-08', 'ODF-DOSIF-01', 'ODF-CRUJO-01', 4),
    ('CBL-SIG-09', 'ODF-CRUJO-01', 'ODF-VACIO-01', 2),
    ('CBL-SIG-10', 'ODF-TALLER-01', 'ODF-TORRE-01', 4),
    ('CBL-SIG-11', 'ODF-PINT-01', 'ODF-TORRE-01', 6),
    ('CBL-SIG-12', 'ODF-ENER-01', 'ODF-SUBEST-01', 4),
]

# (codigo, servicio_id, activo_a, pto_a, activo_b, pto_b,
#  [(odf_a, pto_a, odf_b, pto_b), ...], requiere_revision en el 1er seg)
ENLACES = [
    ('ENL-SCADA-001', 2, 'RT-TORRE-01', 1, 'SW-CTRL-01', 1, [
        ('ODF-TORRE-01', 1, 'ODF-SUBEST-01', 7),
        ('ODF-SUBEST-01', 8, 'ODF-CTRL-01', 7),
    ], True),
    ('ENL-TELEMETRIA-001', 4, 'RT-PINT-01', 1, 'SW-SUBEST-01', 2, [
        ('ODF-PINT-01', 1, 'ODF-TORRE-01', 7),
        ('ODF-TORRE-01', 8, 'ODF-SUBEST-01', 9),
    ], True),
    ('ENL-VOIP-POS-001', 3, 'RT-TORRE-01', 2, 'SW-AMON-01', 1, [
        ('ODF-TORRE-01', 9, 'ODF-SUBEST-01', 10),
    ], False),
    ('ENL-AGUA-DPCA-001', 2, 'SW-AGUA-01', 1, 'SW-AMON-01', 2, [
        ('ODF-AGUA-01', 1, 'ODF-AMON-01', 1),
    ], False),
]

# Ocupación objetivo por ODF (fracción de puertos marcados como ocupados)
OCUPACION = {
    'ODF-TORRE-01': 0.5,
    'ODF-SUBEST-01': 0.85,
    'ODF-CTRL-01': 0.3,
    'ODF-TALLER-01': 0.6,
    'ODF-AGUA-01': 0.4,
}


def marcar_puertos_ocupados():
    """Marca puertos ODF como ocupados (estado 2) según el objetivo."""
    for codigo, fraccion in OCUPACION.items():
        odf = Odf.objects.get(codigo_odf=codigo)
        total = int(odf.cant_puertos or 0)
        objetivo = max(1, int(total * fraccion))
        objetivo = min(objetivo, total)
        odf.puertosodf_set.filter(numero_puerto__lte=objetivo).update(estado=2)


class Command(BaseCommand):
    help = (
        'Limpia los artefactos de pruebas anteriores y crea un conjunto de '
        'datos de pruebas realista (cuartos, ODF, activos, cables, '
        'conexiones y enlaces completos/incompletos).'
    )

    def handle(self, *args, **options):
        eliminados = self.limpiar()
        creados = self.crear()
        marcar_puertos_ocupados()

        self.stdout.write(self.style.SUCCESS(
            'Eliminados: ' + ', '.join(f'{k}={v}' for k, v in eliminados.items())))
        self.stdout.write(self.style.SUCCESS(
            'Creados: ' + ', '.join(f'{k}={v}' for k, v in creados.items())))
        self.stdout.write(self.style.SUCCESS(
            f'Totales: cuartos={Cuarto.objects.count()} '
            f'odf={Odf.objects.count()} cables={Cable.objects.count()} '
            f'conexiones={ConexionCableOdf.objects.count()} '
            f'enlaces={Enlace.objects.filter(eliminado=False).count()}'))

    # ------------------------------------------------------------------
    def limpiar(self):
        stats = {}

        # 1) ODF de pruebas pasadas
        odf_test = list(Odf.objects.filter(
            Q(codigo_odf__startswith='ODF-PRB-') |
            Q(codigo_odf__in=['234', '456'])))
        odf_ids = [o.id for o in odf_test]

        # conexiones y segmentos vinculados a datos de prueba
        stats['conexiones_prueba'] = ConexionCableOdf.objects.filter(
            Q(cable__codigo__startswith='CBL-PRB-') |
            Q(cable__codigo='23') |
            Q(odf_a_id__in=odf_ids) |
            Q(odf_b_id__in=odf_ids)
        ).delete()[0]

        stats['segmentos_huerfanos'] = SegmentoEnlace.objects.filter(
            Q(puerto_1_odf_a__odf_id__in=odf_ids) |
            Q(puerto_2_odf_a__odf_id__in=odf_ids) |
            Q(odf_b_id__in=odf_ids)
        ).delete()[0]

        # 2) hilos de cables de prueba
        cables_test = list(Cable.objects.filter(
            codigo__startswith='CBL-PRB-')) + list(
            Cable.objects.filter(codigo='23'))
        cable_ids = [c.id for c in cables_test]
        stats['hilos_prueba'] = Hilo.objects.filter(cable_id__in=cable_ids).delete()[0]

        # 3) puertos ODF de los ODF de prueba
        stats['puertos_odf_prueba'] = PuertosOdf.objects.filter(
            odf_id__in=odf_ids).delete()[0]

        # 4) ODF y cables de prueba
        for odf in odf_test:
            odf.delete()
        stats['odf_prueba'] = len(odf_test)
        for cable in cables_test:
            cable.delete()
        stats['cables_prueba'] = len(cables_test)

        # 5) cuartos de prueba
        cuartos_test = Cuarto.objects.filter(
            Q(codigo__in=['TEST', 'TEST-C']) | Q(codigo__startswith='PRB-'))
        stats['cuartos_prueba'] = cuartos_test.count()
        cuartos_test.delete()

        return stats

    # ------------------------------------------------------------------
    def crear(self):
        tipo_odf_12 = TipoOdf.objects.get(descripcion__icontains='12')
        tipo_odf_24 = TipoOdf.objects.get(descripcion__icontains='24')
        tipo_cable_12 = TipoCable.objects.get(tipo__icontains='12')
        tipo_cable_24 = TipoCable.objects.get(tipo__icontains='24')

        stats = {'cuartos': 0, 'odf': 0, 'activos': 0,
                 'cables': 0, 'conexiones': 0, 'enlaces': 0}

        # ---------- Cuartos con coordenadas (todo el set de una vez) ------
        for codigo, piso, descripcion, lat, lng, estado in CUARTOS:
            cuarto, created = Cuarto.objects.get_or_create(
                codigo=codigo,
                defaults={
                    'piso': piso,
                    'descripcion': descripcion,
                    'estado': estado,
                    'latitud': Decimal(lat),
                    'longitud': Decimal(lng),
                },
            )
            if created:
                stats['cuartos'] += 1
            elif cuarto.latitud is None:
                Cuarto.objects.filter(pk=cuarto.pk).update(
                    latitud=Decimal(lat), longitud=Decimal(lng))

        # ---------- ODF con puertos ---------------------------------------
        for codigo_odf, codigo_cuarto, cant in ODFS:
            cuarto = Cuarto.objects.get(codigo=codigo_cuarto)
            odf, created = Odf.objects.get_or_create(
                codigo_odf=codigo_odf,
                defaults={
                    'tipo': tipo_odf_24 if cant == 24 else tipo_odf_12,
                    'cuarto': cuarto,
                    'fabricante': 'Prysmian',
                    'cant_puertos': cant,
                    'estado': 'Disponible',
                },
            )
            if created:
                stats['odf'] += 1
                for num in range(1, cant + 1):
                    PuertosOdf.objects.get_or_create(
                        odf=odf,
                        numero_puerto=num,
                        defaults={'estado': 1},
                    )

        # ---------- Activos con puertos FO --------------------------------
        for codigo, tipo_id, descripcion, codigo_cuarto, cant_puertos in ACTIVOS:
            cuarto = Cuarto.objects.get(codigo=codigo_cuarto)
            activo, created = Activo.objects.get_or_create(
                codigo=codigo,
                defaults={
                    'tipo_id': tipo_id,
                    'descripcion': descripcion,
                    'cuarto': cuarto,
                    'estado': 1,
                },
            )
            if created:
                stats['activos'] += 1
                for num in range(1, cant_puertos + 1):
                    PuertoFo.objects.get_or_create(
                        activo=activo,
                        num_puerto=num,
                        defaults={'estado': 1},
                    )

        # ---------- Cables + conexiones (tuberías del mapa) ---------------
        usados_por_odf = {}
        for codigo_cable, cod_a, cod_b, cant_hilos in CONEXIONES:
            cable, created = Cable.objects.get_or_create(
                codigo=codigo_cable,
                defaults={
                    'cant_hilos': cant_hilos,
                    'tipo': tipo_cable_12 if cant_hilos == 12 else tipo_cable_24,
                    'estado': 1,
                },
            )
            if created:
                stats['cables'] += 1
                for num in range(1, cant_hilos + 1):
                    cable.hilo_set.get_or_create(
                        num_orden=num,
                        defaults={'estado': 1},
                    )
                Hilo.objects.filter(cable=cable).update(estado=2)
            pto_a = self.siguiente_puerto(usados_por_odf, cod_a)
            pto_b = self.siguiente_puerto(usados_por_odf, cod_b)
            _conf, created = ConexionCableOdf.objects.get_or_create(
                cable=cable,
                odf_a=Odf.objects.get(codigo_odf=cod_a),
                odf_b=Odf.objects.get(codigo_odf=cod_b),
                defaults={
                    'num_hilo_inicio': 1,
                    'cant_hilos': cant_hilos,
                    'num_pto_inicio_a': pto_a,
                    'num_pto_inicio_b': pto_b,
                },
            )
            if created:
                stats['conexiones'] += 1

        # ---------- Enlaces (completos e incompletos) ---------------------
        for (codigo, servicio_id, activo_a, pto_a, activo_b, pto_b,
             segmentos, pide_revision) in ENLACES:
            enlace, created = Enlace.objects.get_or_create(
                codigo_enlace=codigo,
                defaults={
                    'servicio_id': servicio_id,
                    'puerto_fo_extremo_a': PuertoFo.objects.get(
                        activo__codigo=activo_a, num_puerto=pto_a),
                    'puerto_fo_extremo_b': PuertoFo.objects.get(
                        activo__codigo=activo_b, num_puerto=pto_b),
                    'estado': 1,
                },
            )
            if not created:
                continue
            stats['enlaces'] += 1
            PuertoFo.objects.filter(
                activo__codigo__in=[activo_a, activo_b],
                num_puerto__in=[pto_a, pto_b]).update(estado=2)
            for indice, (odf_a_cod, pa, odf_b_cod, pb) in enumerate(segmentos, start=1):
                SegmentoEnlace.objects.get_or_create(
                    enlace=enlace,
                    puerto_1_odf_a=self.puerto_odf(odf_a_cod, pa),
                    defaults={
                        'puerto_2_odf_a': self.puerto_odf(odf_b_cod, pb),
                        'odf_b': Odf.objects.get(codigo_odf=odf_b_cod),
                        'estado': 1,
                        'requiere_revision': pide_revision and indice == 1,
                        'motivo_revision': (
                            'Pérdida óptica alta detectada: verificar empalmes'
                            if (pide_revision and indice == 1) else None
                        ),
                    },
                )

        return stats

    # ------------------------------------------------------------------
    @staticmethod
    def siguiente_puerto(usados, codigo_odf):
        actual = usados.get(codigo_odf, 0)
        usados[codigo_odf] = actual + 2
        return actual + 1

    @staticmethod
    def puerto_odf(codigo_odf, numero_puerto):
        return PuertosOdf.objects.get(
            odf__codigo_odf=codigo_odf, numero_puerto=numero_puerto)
