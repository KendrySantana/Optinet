from django.shortcuts import render
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status, viewsets
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.views import APIView
from rest_framework.generics import ListAPIView
from rest_framework import filters
from django.contrib.auth import authenticate
from django.http import HttpResponse, HttpResponseNotFound
from django.views.generic import View
from django.conf import settings
from django.utils import timezone
from rest_framework_simplejwt.exceptions import TokenError

import os
from rest_framework.decorators import action
from django.db.models import Q, F, Count
from django.db import models, transaction, IntegrityError
import logging
from collections import defaultdict, deque

from .models import *
from .serializers import *
from .enlace_path import analizar_camino_enlace
from .utils.pagination import *
from .permissions import *

logger = logging.getLogger(__name__)


def _marcar_segmentos_en_revision_por_conexion(odf_a_id, odf_b_id):
    """
    Marca segmentos en revisión para una pareja de ODFs.
    Devuelve un set con IDs de segmentos afectados.
    """
    mensaje_revision = 'Se eliminó la conexión cable-ODF asociada. Debe editar o eliminar este segmento.'
    afectados_ids = set()

    if not odf_a_id or not odf_b_id:
        return afectados_ids

    segmentos_afectados = SegmentoEnlace.objects.filter(
        segmento_eliminado=False
    ).filter(
        Q(puerto_1_odf_a__odf_id=odf_a_id, odf_b_id=odf_b_id) |
        Q(puerto_1_odf_a__odf_id=odf_b_id, odf_b_id=odf_a_id)
    ).select_related('puerto_1_odf_a', 'puerto_2_odf_a')

    for segmento in segmentos_afectados:
        afectados_ids.add(segmento.id)

        if segmento.estado == 1:
            if segmento.puerto_1_odf_a:
                segmento.puerto_1_odf_a.estado = 1
                segmento.puerto_1_odf_a.save(update_fields=['estado'])
            if segmento.puerto_2_odf_a:
                segmento.puerto_2_odf_a.estado = 1
                segmento.puerto_2_odf_a.save(update_fields=['estado'])

        segmento.estado = 0
        segmento.requiere_revision = True
        segmento.motivo_revision = mensaje_revision
        segmento.fecha_modificacion = timezone.now()
        segmento.save(update_fields=['estado', 'requiere_revision', 'motivo_revision', 'fecha_modificacion'])

    return afectados_ids


def _marcar_segmento_en_revision(segmento, mensaje_revision):
    """
    Marca un segmento como inactivo y en revisión.
    """
    campos = ['estado', 'requiere_revision', 'motivo_revision', 'fecha_modificacion']
    segmento.estado = 0
    segmento.requiere_revision = True
    segmento.motivo_revision = mensaje_revision
    segmento.fecha_modificacion = timezone.now()
    segmento.save(update_fields=campos)


def _marcar_segmentos_por_enlace_en_revision(enlace_id, mensaje_revision):
    """
    Marca todos los segmentos no eliminados de un enlace como 'requiere revisión'.
    """
    afectados = set()
    segmentos = SegmentoEnlace.objects.filter(enlace_id=enlace_id, segmento_eliminado=False)
    for segmento in segmentos:
        _marcar_segmento_en_revision(segmento, mensaje_revision)
        afectados.add(segmento.id)
    return afectados


def _desvincular_enlaces_por_puerto_fo(puerto_id, mensaje_revision):
    """
    Desvincula un puerto FO de los enlaces que lo usan y marca sus segmentos en revisión.
    """
    enlaces = Enlace.objects.filter(
        Q(puerto_fo_extremo_a_id=puerto_id) | Q(puerto_fo_extremo_b_id=puerto_id)
    )

    enlaces_afectados = 0
    segmentos_afectados = set()

    for enlace in enlaces:
        campos = ['estado']
        if enlace.puerto_fo_extremo_a_id == puerto_id:
            enlace.puerto_fo_extremo_a_id = None
            campos.append('puerto_fo_extremo_a')
        if enlace.puerto_fo_extremo_b_id == puerto_id:
            enlace.puerto_fo_extremo_b_id = None
            campos.append('puerto_fo_extremo_b')

        enlace.estado = 0
        enlace.save(update_fields=campos)
        enlaces_afectados += 1

        segmentos_afectados |= _marcar_segmentos_por_enlace_en_revision(enlace.id, mensaje_revision)

    return enlaces_afectados, len(segmentos_afectados)


def _eliminar_puerto_fo_fisico(puerto):
    """
    Elimina físicamente un puerto FO limpiando primero referencias desde enlace.
    """
    mensaje = f'Se eliminó el puerto FO #{puerto.num_puerto}. Debe editar o eliminar este segmento.'
    enlaces_afectados, segmentos_afectados = _desvincular_enlaces_por_puerto_fo(puerto.id, mensaje)
    puerto.delete()
    return {
        'enlaces_afectados': enlaces_afectados,
        'segmentos_afectados': segmentos_afectados
    }


def _recalcular_estado_puerto_fo(puerto_id):
    """
    Recalcula el estado real de un Puerto FO segun su uso en enlaces activos.
    0 = deshabilitado, 1 = habilitado libre, 2 = habilitado en uso.
    """
    if not puerto_id:
        return

    puerto = PuertoFo.objects.filter(id=puerto_id).first()
    if not puerto:
        return

    en_uso = Enlace.objects.filter(
        eliminado=False
    ).filter(
        Q(puerto_fo_extremo_a_id=puerto_id) | Q(puerto_fo_extremo_b_id=puerto_id)
    ).exists()

    nuevo_estado = 2 if en_uso else (0 if puerto.estado == 0 else 1)
    if puerto.estado != nuevo_estado:
        puerto.estado = nuevo_estado
        puerto.save(update_fields=['estado'])


def _sincronizar_puertos_fo_estado(puerto_ids):
    for puerto_id in set([puerto_id for puerto_id in puerto_ids if puerto_id]):
        _recalcular_estado_puerto_fo(puerto_id)


def _eliminar_odf_fisico(odf):
    """
    Elimina físicamente un ODF, limpiando sus puertos, conexiones y segmentos afectados.
    """
    conexiones = list(ConexionCableOdf.objects.filter(Q(odf_a_id=odf.id) | Q(odf_b_id=odf.id)))
    conexiones_eliminadas = len(conexiones)
    segmentos_afectados = set()

    for conexion in conexiones:
        segmentos_afectados |= _marcar_segmentos_en_revision_por_conexion(conexion.odf_a_id, conexion.odf_b_id)

    if conexiones_eliminadas:
        ConexionCableOdf.objects.filter(Q(odf_a_id=odf.id) | Q(odf_b_id=odf.id)).delete()

    puertos_ids = list(PuertosOdf.objects.filter(odf_id=odf.id).values_list('id', flat=True))
    puertos_eliminados = len(puertos_ids)
    segmentos_eliminados = 0

    if puertos_ids:
        mensaje_revision = f'Se eliminó el ODF "{odf.codigo_odf}". Debe editar o eliminar este segmento.'
        segmentos = SegmentoEnlace.objects.filter(
            Q(puerto_1_odf_a_id__in=puertos_ids) |
            Q(puerto_2_odf_a_id__in=puertos_ids) |
            Q(odf_b_id=odf.id)
        )

        for segmento in segmentos:
            if segmento.odf_b_id == odf.id:
                # En algunos entornos la columna odf_b es NOT NULL en BD.
                # Si el segmento referencia al ODF que se elimina, se debe eliminar el segmento.
                segmento.delete()
                segmentos_eliminados += 1
                continue

            changed_fields = []

            if segmento.puerto_1_odf_a_id in puertos_ids:
                segmento.puerto_1_odf_a_id = None
                changed_fields.append('puerto_1_odf_a')

            if segmento.puerto_2_odf_a_id in puertos_ids:
                segmento.puerto_2_odf_a_id = None
                changed_fields.append('puerto_2_odf_a')

            if segmento.segmento_eliminado:
                if changed_fields:
                    segmento.save(update_fields=changed_fields)
            else:
                segmento.estado = 0
                segmento.requiere_revision = True
                segmento.motivo_revision = mensaje_revision
                segmento.fecha_modificacion = timezone.now()
                changed_fields.extend(['estado', 'requiere_revision', 'motivo_revision', 'fecha_modificacion'])
                segmento.save(update_fields=changed_fields)
                segmentos_afectados.add(segmento.id)

        PuertosOdf.objects.filter(odf_id=odf.id).delete()

    odf.delete()
    return {
        'conexiones_eliminadas': conexiones_eliminadas,
        'puertos_odf_eliminados': puertos_eliminados,
        'segmentos_afectados': len(segmentos_afectados),
        'segmentos_eliminados': segmentos_eliminados
    }


def _eliminar_activo_fisico(activo):
    """
    Elimina físicamente un activo y sus puertos FO asociados.
    """
    puertos = list(PuertoFo.objects.filter(activo_id=activo.id))
    puertos_eliminados = len(puertos)
    enlaces_afectados = 0
    segmentos_afectados = 0

    for puerto in puertos:
        res = _eliminar_puerto_fo_fisico(puerto)
        enlaces_afectados += res.get('enlaces_afectados', 0)
        segmentos_afectados += res.get('segmentos_afectados', 0)

    activo.delete()
    return {
        'puertos_fo_eliminados': puertos_eliminados,
        'enlaces_afectados': enlaces_afectados,
        'segmentos_afectados': segmentos_afectados
    }


def _eliminar_cable_fisico(cable):
    """
    Elimina físicamente un cable, sus conexiones cable-ODF y sus hilos.
    """
    conexiones = list(ConexionCableOdf.objects.filter(cable_id=cable.id))
    conexiones_count = len(conexiones)
    hilos_count = Hilo.objects.filter(cable_id=cable.id).count()
    segmentos_afectados_ids = set()

    for conexion in conexiones:
        segmentos_afectados_ids |= _marcar_segmentos_en_revision_por_conexion(
            conexion.odf_a_id,
            conexion.odf_b_id
        )

    ConexionCableOdf.objects.filter(cable_id=cable.id).delete()
    Hilo.objects.filter(cable_id=cable.id).delete()
    cable.delete()

    return {
        'conexiones_eliminadas': conexiones_count,
        'hilos_eliminados': hilos_count,
        'segmentos_afectados': len(segmentos_afectados_ids)
    }


def _dependencias_activas(**dependencias):
    """
    Normaliza y filtra dependencias con cantidad > 0.
    Retorna lista de dicts [{recurso, cantidad}, ...]
    """
    activas = []
    for recurso, cantidad in dependencias.items():
        total = int(cantidad or 0)
        if total > 0:
            activas.append({'recurso': recurso, 'cantidad': total})
    return activas


def _respuesta_dependencias(nombre_entidad, dependencias):
    """
    Construye una respuesta 400 uniforme cuando existen relaciones bloqueantes.
    """
    detalle = ', '.join([f"{d['cantidad']} {d['recurso']}" for d in dependencias])
    return Response(
        {
            'detail': f'No se puede eliminar {nombre_entidad} porque está relacionado con: {detalle}.',
            'dependencias': dependencias
        },
        status=status.HTTP_400_BAD_REQUEST
    )

# ========== VISTAS DE AUTENTICACIÓN JWT ==========

def _detalle_eliminacion_con_dependencias(detalle_base, dependencias):
    if not dependencias:
        return detalle_base
    detalle = ', '.join([f"{d['cantidad']} {d['recurso']}" for d in dependencias])
    return f'{detalle_base} Advertencia: relaciones impactadas ({detalle}). Revise las tablas relacionadas.'


class JWTRefreshView(APIView):
    """
    Endpoint personalizado para refresh token
    Compatible con tu flujo actual de JWT
    """
    permission_classes = []  # No requiere autenticación previa
    
    def post(self, request):
        refresh_token = request.data.get('refresh')
        
        if not refresh_token:
            logger.warning("[JWT Refresh] No se proporcionó token de refresh")
            return Response({
                'success': False,
                'error': 'Token de refresh requerido'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            logger.info("[JWT Refresh] Intentando refrescar token")
            
            # Verificar y obtener nuevo access token
            refresh = RefreshToken(refresh_token)
            
            # Verificar que el token no haya expirado
            refresh.check_exp()
            
            # Generar nuevo access token
            new_access_token = str(refresh.access_token)
            
            logger.info("[JWT Refresh] Token refrescado exitosamente")
            
            return Response({
                'success': True,
                'access': new_access_token,
                'refresh': str(refresh),  # Devolver el mismo refresh token
                'message': 'Token actualizado exitosamente'
            })
            
        except TokenError as e:
            logger.error(f"[JWT Refresh] Error de token: {str(e)}")
            return Response({
                'success': False,
                'error': 'Token de refresh inválido o expirado'
            }, status=status.HTTP_401_UNAUTHORIZED)
            
        except Exception as e:
            logger.error(f"[JWT Refresh] Error inesperado: {str(e)}")
            return Response({
                'success': False,
                'error': f'Error refrescando token: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class JWTAuthLoginView(APIView):
    """
    Vista de login JWT simplificada - basada en el antiguo CustomLoginView
    """
    permission_classes = []  # No requiere autenticación previa
    
    def post(self, request):
        username = request.data.get('username', '').strip()
        password = request.data.get('password', '')
        
        logger.info(f"[JWT Login] Intento para: {username}")
        
        # Validaciones básicas
        if not username or not password:
            return Response({
                'success': False,
                'error': 'Usuario y contraseña son requeridos'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Autenticar con nuestro backend
        user = authenticate(
            request=request,
            username=username,
            password=password
        )
        
        if user is not None and user.is_active:
            logger.info(f"[JWT Login] Autenticación exitosa para: {username}")
            
            # Obtener roles y organizaciones
            asignaciones = UserRolOrganizacion.objects.filter(
                usuario=user
            ).select_related('rol', 'organizacion')
            
            roles = list(set([a.rol.name for a in asignaciones if a.rol]))
            organizaciones = list(set([a.organizacion.nombre for a in asignaciones if a.organizacion]))
            
            # Generar tokens JWT
            refresh = RefreshToken.for_user(user)
            
            # Datos del usuario para frontend
            user_data = {
                'id': user.id,
                'username': user.username,
                'email': user.email or '',
                'first_name': user.first_name or '',
                'last_name': user.last_name or '',
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
                'is_active': user.is_active,
                'roles': roles,
                'organizaciones': organizaciones,
                'has_ldap_data': bool(user.email or user.first_name or user.last_name),
            }
            
            return Response({
                'success': True,
                'message': 'Login exitoso',
                'user': user_data,
                'access': str(refresh.access_token),
                'refresh': str(refresh)
            })
        
        else:
            logger.warning(f"[JWT Login] Autenticación fallida para: {username}")
            
            # Mensajes específicos según el error
            try:
                exists = Usuario.objects.filter(username=username).exists()
                if not exists:
                    error_msg = "El usuario no está registrado en el sistema"
                else:
                    user = Usuario.objects.get(username=username)
                    if not user.is_active:
                        error_msg = "La cuenta está desactivada"
                    else:
                        error_msg = "Contraseña incorrecta o problema de autenticación LDAP"
            except Exception:
                error_msg = "Credenciales inválidas"
            
            return Response({
                'success': False,
                'error': error_msg
            }, status=status.HTTP_401_UNAUTHORIZED)

class UserInfoView(APIView):
    """
    Obtiene información del usuario autenticado
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        # Obtener roles y organizaciones
        asignaciones = UserRolOrganizacion.objects.filter(
            usuario=user
        ).select_related('rol', 'organizacion')
        
        roles = list(set([a.rol.name for a in asignaciones if a.rol]))
        organizaciones = list(set([a.organizacion.nombre for a in asignaciones if a.organizacion]))
        
        user_data = {
            'id': user.id,
            'username': user.username,
            'email': user.email or '',
            'first_name': user.first_name or '',
            'last_name': user.last_name or '',
            'is_staff': user.is_staff,
            'is_superuser': user.is_superuser,
            'is_active': user.is_active,
            'roles': roles,
            'organizaciones': organizaciones,
            'has_ldap_data': bool(user.email or user.first_name or user.last_name),
        }
        
        return Response({
            'success': True,
            'user': user_data
        })

class UserRolesView(APIView):
    """
    Obtiene roles del usuario autenticado
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = request.user
        asignaciones = UserRolOrganizacion.objects.filter(usuario=usuario)

        roles = list(set([a.rol.name for a in asignaciones if a.rol]))
        organizaciones = list(set([a.organizacion.nombre for a in asignaciones if a.organizacion]))

        return Response({
            'success': True,
            'roles': roles,
            'organizaciones': organizaciones
        })

# ========== VISTAS DE USUARIOS Y ROLES ==========

class RolViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = UserRolOrganizacion.objects.all()
    serializer_class = RolOrganizacionSerializer
    permission_classes = [IsAuthenticated]

class OrganizacionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para organizaciones con paginación personalizada
    """
    queryset = Organizacion.objects.all()
    serializer_class = OrganizacionSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def list(self, request, *args, **kwargs):
        # Sobrescribir list para devolver formato correcto
        queryset = self.filter_queryset(self.get_queryset())
        
        # Si se solicita sin paginación (para selects)
        if request.query_params.get('no_pagination') == 'true':
            serializer = self.get_serializer(queryset, many=True)
            return Response({
                'data': serializer.data,
                '_meta': {
                    'totalCount': queryset.count(),
                    'perPage': queryset.count(),
                    'page': 1,
                    'pageCount': 1
                }
            })
        
        # Con paginación
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

# VISTA  para obtener todas las organizaciones (sin paginar)
class OrganizacionListView(APIView):
    """
    Vista para obtener todas las organizaciones (sin paginar)
    Para usar en formularios de selección
    """
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        try:
            organizaciones = Organizacion.objects.all()
            serializer = OrganizacionSerializer(organizaciones, many=True)
            
            return Response({
                'success': True,
                'data': serializer.data,  # Array directo
                'total': organizaciones.count()
            })
        except Exception as e:
            logger.error(f"Error obteniendo organizaciones: {str(e)}")
            return Response({
                'success': False,
                'error': 'Error al cargar organizaciones'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CrearUsuarioView(APIView):
    """
    Vista para creación de usuarios según el flujo requerido
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        # Verificar permisos de administrador
        if not request.user.groups.filter(name='administrador').exists():
            return Response({
                'success': False,
                'error': 'No tiene permisos para crear usuarios'
            }, status=status.HTTP_403_FORBIDDEN)
        
        # Validar datos básicos
        username = request.data.get('username', '').strip()
        organizacion_id = request.data.get('organizacion_id')
        roles_ids = request.data.get('roles_ids', [])
        
        if not username:
            return Response({
                'success': False,
                'error': 'El nombre de usuario es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not organizacion_id:
            return Response({
                'success': False,
                'error': 'La organización es requerida'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not roles_ids:
            return Response({
                'success': False,
                'error': 'Al menos un rol es requerido'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verificar si el usuario ya existe
        if Usuario.objects.filter(username=username).exists():
            return Response({
                'success': False,
                'error': 'El usuario ya existe en el sistema'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Obtener organización
            organizacion = Organizacion.objects.get(id=organizacion_id)
            
            # Obtener roles
            roles = Group.objects.filter(id__in=roles_ids)
            if not roles.exists():
                return Response({
                    'success': False,
                    'error': 'Los roles especificados no existen'
                }, status=status.HTTP_400_BAD_REQUEST)
                
            # Verificar si hay rol de administrador
            es_administrador = roles.filter(name='administrador').exists()
            
            # Buscar datos LDAP solo si no estamos en modo local
            user_type = 'local'
            message = 'Usuario creado exitosamente'
            user_data = {'email': '', 'first_name': '', 'last_name': ''}

            if not getattr(settings, 'LOCAL_DEV', False):
                try:
                    from .backends import LDAPJWTAuthBackend
                    backend = LDAPJWTAuthBackend()
                    ldap_data = backend.get_ldap_user_data(username)
                    if ldap_data.get('exists'):
                        user_data['email'] = ldap_data.get('email', '')
                        user_data['first_name'] = ldap_data.get('first_name', '')
                        user_data['last_name'] = ldap_data.get('last_name', '')
                        user_type = 'ldap'
                        message = 'Usuario creado exitosamente (datos obtenidos de LDAP)'
                except Exception:
                    pass
            
            # CREAR USUARIO UNA SOLA VEZ - CORREGIDO
            user = Usuario.objects.create_user(
                username=username,
                email=user_data['email'],
                password=None,  # Esto hará que se establezca una contraseña unusable
                is_superuser=es_administrador,
                is_staff=es_administrador,
                is_active=True,
                first_name=user_data['first_name'],
                last_name=user_data['last_name'],
                organizacion=organizacion
            )
            
            # Crear asignaciones (UserRolOrganizacion)
            asignaciones_creadas = []
            for rol in roles:
                asignacion = UserRolOrganizacion.objects.create(
                    usuario=user,
                    rol=rol,
                    organizacion=organizacion
                )
                asignaciones_creadas.append(asignacion.id)
            
            # Serializar respuesta
            serializer = UsuarioSerializer(user)
            
            return Response({
                'success': True,
                'message': message,
                'user_type': user_type,
                'es_administrador': es_administrador,
                'user': serializer.data,
                'asignaciones': asignaciones_creadas
            })
            
        except Organizacion.DoesNotExist:
            return Response({
                'success': False,
                'error': 'La organización especificada no existe'
            }, status=status.HTTP_400_BAD_REQUEST)
            
        except Exception as e:
            logger.error(f"Error creando usuario: {str(e)}")
            return Response({
                'success': False,
                'error': f'Error del sistema: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VerificarUsuarioLDAPView(APIView):
    """
    Vista para verificar si un usuario existe en LDAP
    (Útil antes de crear usuario)
    """
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        username = request.data.get('username', '').strip()
        
        if not username:
            return Response({
                'success': False,
                'error': 'Nombre de usuario requerido'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Verificar si ya existe en BD
        if Usuario.objects.filter(username=username).exists():
            return Response({
                'success': False,
                'error': 'El usuario ya existe en el sistema',
                'exists_in_db': True,
                'exists_in_ldap': False
            })
        
        if getattr(settings, 'LOCAL_DEV', False):
            return Response({
                'success': True,
                'exists_in_ldap': False,
                'message': 'Modo local — verificación LDAP no disponible.'
            })

        # Verificar en LDAP
        from .backends import LDAPJWTAuthBackend
        backend = LDAPJWTAuthBackend()
        ldap_data = backend.get_ldap_user_data(username)  # ← usar get_ldap_user_data, no _get_ldap_user_info
        
        if ldap_data['exists']:
            return Response({
                'success': True,
                'exists_in_ldap': True,
                'data_available': {
                    'email': ldap_data['email'],
                    'first_name': ldap_data['first_name'],
                    'last_name': ldap_data['last_name'],
                },
                'message': 'Usuario encontrado en LDAP'
            })
        else:
            return Response({
                'success': True,
                'exists_in_ldap': False,
                'message': 'Usuario no encontrado en LDAP. Se creará como usuario local.'
            })

class UserListView(ListAPIView):
    queryset = Usuario.objects.all()
    serializer_class = UsuarioSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

class RolListView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        roles = Group.objects.all()
        serializer = RolSerializer(roles, many=True)
        return Response({
            "_meta": {"totalCount": roles.count(), "page": 1, "perPage": roles.count()},
            "data": serializer.data
        })

# Vista protegida por rol en una organización
class VistaProtegidaPorRol(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = request.user
        rol_requerido = request.query_params.get('rol', 'administrador')
        organizacion_actual = request.query_params.get('organizacion_id')

        if not organizacion_actual:
            return Response({
                'success': False,
                'error': 'Se requiere organización'
            }, status=status.HTTP_400_BAD_REQUEST)

        tiene_permiso = UserRolOrganizacion.objects.filter(
            usuario=usuario,
            rol__name=rol_requerido,
            organizacion_id=organizacion_actual
        ).exists()

        if not tiene_permiso:
            return Response({
                'success': False,
                'error': f'No tiene permisos de {rol_requerido} en esta organización'
            }, status=status.HTTP_403_FORBIDDEN)

        return Response({
            'success': True,
            'message': f'Tiene acceso como {rol_requerido} en la organización {organizacion_actual}.'
        })

# Servir el frontend (Vue) desde dist/index.html

class FrontendAppView(View):
    """Servir el frontend Vue compilado desde dist/"""
    def get(self, request, path=''):
        # Ruta al index.html del frontend
        index_path = os.path.join(settings.BASE_DIR, '..', 'optinet-master', 'dist', 'index.html')
        
        if os.path.exists(index_path):
            try:
                with open(index_path, 'r', encoding='utf-8') as f:
                    return HttpResponse(f.read(), content_type='text/html')
            except Exception as e:
                return HttpResponse(f'Error leyendo archivo: {str(e)}', status=500)
        else:
            # Mensaje útil para desarrollo
            error_html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Frontend no encontrado</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 40px; }}
                    pre {{ background: #f4f4f4; padding: 10px; border-radius: 5px; }}
                </style>
            </head>
            <body>
                <h1>⚠️ Frontend Vue no encontrado</h1>
                <p>El archivo <code>index.html</code> no se encuentra en:</p>
                <pre>{index_path}</pre>
                <p>Por favor:</p>
                <ol>
                    <li>Navega a la carpeta del frontend: <code>cd optinet</code></li>
                    <li>Compila el frontend: <code>npm run build</code></li>
                    <li>Verifica que el archivo se generó correctamente</li>
                </ol>
                <p>O si prefieres desarrollo separado:</p>
                <ul>
                    <li>Frontend: <a href="http://localhost:8080">http://localhost:8080</a> (ejecuta <code>npm run serve</code>)</li>
                    <li>API: <a href="http://127.0.0.1:8000/api/">http://127.0.0.1:8000/api/</a></li>
                </ul>
            </body>
            </html>
            """
            return HttpResponseNotFound(error_html)

class UsuarioStatsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total = Usuario.objects.count()
        enabled = Usuario.objects.filter(is_active=True).count()
        disabled = Usuario.objects.filter(is_active=False).count()

        return Response({
            'success': True,
            'data': {
                'total': total,
                'enabled': enabled,
                'disabled': disabled
            }
        })

class UsuarioAsignacionesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        usuario = request.user
        asignaciones = UserRolOrganizacion.objects.filter(usuario=usuario)
        serializer = RolOrganizacionSerializer(asignaciones, many=True)
        return Response({
            'success': True,
            'data': serializer.data
        })

class UsuarioViewSet(viewsets.ModelViewSet):
    queryset = Usuario.objects.all()
    serializer_class = UsuarioSerializer
    pagination_class = CustomPagination 
    permission_classes = [IsAuthenticated]
    
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ['username', 'email', 'is_active', 'date_joined']
    ordering = ['username']

    def get_queryset(self):
        queryset = Usuario.objects.all()
        
        # Filtro de búsqueda general - MEJORAR PARA BUSCAR EN MÁS CAMPOS
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search) |
                Q(organizacion__nombre__icontains=search) |
                Q(userrolorganizacion__rol__name__icontains=search)
            ).distinct()
        
        # Filtro por organización
        organizacion_id = self.request.query_params.get('organizacion')
        if organizacion_id:
            queryset = queryset.filter(organizacion_id=organizacion_id)
        
        # Filtro por rol
        rol_param = self.request.query_params.get('rol')
        if rol_param:
            if rol_param.isdigit():
                usuarios_con_rol = UserRolOrganizacion.objects.filter(
                    rol_id=int(rol_param)
                ).values_list('usuario_id', flat=True)
            else:
                usuarios_con_rol = UserRolOrganizacion.objects.filter(
                    rol__name=rol_param
                ).values_list('usuario_id', flat=True)
            queryset = queryset.filter(id__in=usuarios_con_rol)
        
        # Filtro por estado
        is_active = self.request.query_params.get('is_active')
        if is_active:
            is_active_bool = is_active.lower() == 'true' or is_active == '1'
            queryset = queryset.filter(is_active=is_active_bool)
        
        return queryset

    # AÑADIR MÉTODO PARA MANEJAR ORDENAMIENTO EN LIST
    def list(self, request, *args, **kwargs):
        # Aplicar ordenamiento si viene en query params
        ordering = request.query_params.get('ordering')
        if ordering:
            self.queryset = self.queryset.order_by(ordering)
        
        response = super().list(request, *args, **kwargs)
        
        # Convertir de {items: [], _meta: {}} a {data: [], _meta: {}}
        if 'items' in response.data:
            response.data['data'] = response.data.pop('items')
        
        return response

    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        user = self.get_object()
        user.is_active = True
        user.save()
        return Response({
            'success': True,
            'message': 'Usuario habilitado',
            'user': UsuarioSerializer(user).data
        })

    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        user = self.get_object()
        user.is_active = False
        user.save()
        return Response({
            'success': True,
            'message': 'Usuario deshabilitado',
            'user': UsuarioSerializer(user).data
        })

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()

        if request.user and request.user.id == user.id:
            return Response(
                {'detail': 'No puede eliminar el usuario autenticado actualmente.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            asignaciones = UserRolOrganizacion.objects.filter(usuario_id=user.id).count()
            username = user.username
            user.delete()
            return Response(
                {
                    'detail': f'Usuario "{username}" eliminado correctamente.',
                    'asignaciones_eliminadas': asignaciones
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el usuario por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def reset_password(self, request, pk=None):
        """Resetear contraseña de usuario (solo admin)"""
        if not request.user.groups.filter(name='administrador').exists():
            return Response({
                'success': False,
                'error': 'Solo administradores pueden resetear contraseñas'
            }, status=status.HTTP_403_FORBIDDEN)
        
        user = self.get_object()
        new_password = request.data.get('new_password')
        
        if not new_password:
            return Response({
                'success': False,
                'error': 'Nueva contraseña requerida'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if len(new_password) < 8:
            return Response({
                'success': False,
                'error': 'La contraseña debe tener al menos 8 caracteres'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        user.set_password(new_password)
        user.save()
        
        return Response({
            'success': True,
            'message': 'Contraseña actualizada exitosamente'
        })

# ========== VISTAS DE SISTEMA ==========

class CuartoViewSet(viewsets.ModelViewSet):
    queryset = Cuarto.objects.all()
    serializer_class = CuartoSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CuartoPagination 

    def get_queryset(self):
        queryset = Cuarto.objects.all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        # Filtrado por búsqueda - CORREGIDO: buscar en los campos correctos
        if search:
            queryset = queryset.filter(
                Q(codigo__icontains=search) |
                Q(piso__icontains=search) |
                Q(descripcion__icontains=search)
            )

        # Filtrado por estado (0 o 1)
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        # Ordenamiento - AGREGADO
        if sort_by:
            sort_fields = sort_by.split(',')
            
            allowed_fields = ['codigo', 'piso', 'descripcion', 'estado']
            order_by_fields = []
            
            for field in sort_fields:
                if field.startswith('-'):
                    field_name = field[1:]
                    if field_name in allowed_fields:
                        order_by_fields.append(f'-{field_name}')
                else:
                    if field in allowed_fields:
                        order_by_fields.append(field)
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)

        return queryset

    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            cuarto = self.get_object()
            cuarto.estado = 1
            cuarto.save()
            serializer = self.get_serializer(cuarto)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": f"Error al habilitar cuarto: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            cuarto = self.get_object()
            cuarto.estado = 0
            cuarto.save()
            serializer = self.get_serializer(cuarto)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": f"Error al deshabilitar cuarto: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
    
    def create(self, request, *args, **kwargs):
        data = request.data.copy()
        if 'estado' not in data:
            data['estado'] = 1
        
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def destroy(self, request, *args, **kwargs):
        cuarto = self.get_object()
        deps = _dependencias_activas(
            activos=Activo.objects.filter(cuarto_id=cuarto.id).count(),
            odfs=Odf.objects.filter(cuarto_id=cuarto.id).count()
        )

        try:
            with transaction.atomic():
                activos = list(Activo.objects.filter(cuarto_id=cuarto.id))
                odfs = list(Odf.objects.filter(cuarto_id=cuarto.id))

                activos_eliminados = 0
                puertos_eliminados = 0
                enlaces_afectados = 0
                segmentos_afectados = 0

                for activo in activos:
                    res = _eliminar_activo_fisico(activo)
                    activos_eliminados += 1
                    puertos_eliminados += res.get('puertos_fo_eliminados', 0)
                    enlaces_afectados += res.get('enlaces_afectados', 0)
                    segmentos_afectados += res.get('segmentos_afectados', 0)

                odfs_eliminados = 0
                conexiones_eliminadas = 0
                puertos_odf_eliminados = 0
                for odf in odfs:
                    res = _eliminar_odf_fisico(odf)
                    odfs_eliminados += 1
                    conexiones_eliminadas += res.get('conexiones_eliminadas', 0)
                    puertos_odf_eliminados += res.get('puertos_odf_eliminados', 0)
                    segmentos_afectados += res.get('segmentos_afectados', 0)

                cuarto.delete()

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Cuarto "{cuarto.codigo}" eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    'activos_eliminados': activos_eliminados,
                    'odfs_eliminados': odfs_eliminados,
                    'puertos_fo_eliminados': puertos_eliminados,
                    'puertos_odf_eliminados': puertos_odf_eliminados,
                    'conexiones_eliminadas': conexiones_eliminadas,
                    'enlaces_afectados': enlaces_afectados,
                    'segmentos_afectados': segmentos_afectados
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el cuarto por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

class ActivoViewSet(viewsets.ModelViewSet):
    queryset = Activo.objects.all()
    serializer_class = ActivoSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = ActivoPagination

    def get_queryset(self):
        queryset = Activo.objects.select_related('tipo', 'cuarto').all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')
        sort_desc = self.request.query_params.get('sortDesc')

        # Filtrado por búsqueda
        if search:
            queryset = queryset.filter(
                Q(codigo__icontains=search) |
                Q(descripcion__icontains=search) |
                Q(tipo__descripcion__icontains=search) |
                Q(cuarto__codigo__icontains=search) |
                Q(marca__descripcion__icontains=search) |
                Q(modelo__descripcion__icontains=search)
            )

        # Filtrado por estado - CORREGIDO para manejar 'null' string
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass # Ignorar si no es un número válido

        # ORDENAMIENTO - CORREGIDO
        if sort_by:
            sort_fields = sort_by.split(',')
            sort_desc_fields = []
            if sort_desc:
                sort_desc_fields = sort_desc.split(',')

            order_by_fields = []
            
            for i, field in enumerate(sort_fields):
                # Mapeo de campos frontend a campos del modelo
                field_mapping = {
                    'codigo': 'codigo',
                    'descripcion': 'descripcion',
                    'tipo': 'tipo__descripcion',
                    'cuarto': 'cuarto__codigo',
                    'marca': 'marca',
                    'modelo': 'modelo',
                    'estado': 'estado'
                }
                
                if field in field_mapping:
                    db_field = field_mapping[field]
                    
                    # Verificar si es descendente
                    is_descending = False
                    if i < len(sort_desc_fields):
                        is_descending = sort_desc_fields[i].lower() == 'true'
                    
                    if is_descending:
                        order_by_fields.append(f'-{db_field}')
                    else:
                        order_by_fields.append(db_field)
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            # Orden por defecto
            queryset = queryset.order_by('codigo')

        return queryset

    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            activo = self.get_object()
            activo.estado = 1
            activo.save()
            serializer = self.get_serializer(activo)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": f"Error al habilitar activo: {str(e)}"},status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            activo = self.get_object()
            activo.estado = 0
            activo.save()
            serializer = self.get_serializer(activo)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"detail": f"Error al deshabilitar activo: {str(e)}"},status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, *args, **kwargs):
        activo = self.get_object()
        deps = _dependencias_activas(
            puertos_fo=PuertoFo.objects.filter(activo_id=activo.id).count()
        )

        try:
            with transaction.atomic():
                res = _eliminar_activo_fisico(activo)

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Activo "{activo.codigo}" eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    **res
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el activo por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

class TipoActivoViewSet(viewsets.ModelViewSet):
    queryset = TipoActivo.objects.all()
    serializer_class = TipoActivoSerializer
    pagination_class = TipoActivoPagination

    def get_queryset(self):
        queryset = TipoActivo.objects.all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        # Filtrado por búsqueda - BUSCAR EN TODOS LOS CAMPOS
        if search:
            queryset = queryset.filter(
                Q(descripcion__icontains=search) |
                Q(id__icontains=search)
            )

        # Filtrado por estado
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass  # Ignorar si no es un número válido

        # ORDENAMIENTO - AGREGADO
        if sort_by:
            # Mapeo de campos del frontend a campos del modelo
            field_mapping = {
                'descripcion': 'descripcion',
                'estado': 'estado',
                '-descripcion': '-descripcion',
                '-estado': '-estado'
            }
            
            sort_fields = sort_by.split(',')
            order_by_fields = []
            
            for field in sort_fields:
                field = field.strip()
                if field in field_mapping:
                    order_by_fields.append(field_mapping[field])
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            # Orden por defecto
            queryset = queryset.order_by('descripcion')

        return queryset
    
    def create(self, request, *args, **kwargs):
        # Asegurar que los datos tengan estado por defecto
        data = request.data.copy()
        if 'estado' not in data:
            data['estado'] = 1  # Valor por defecto: habilitado
        
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        try:
            tipo_activo = self.get_object()
            tipo_activo.estado = 0
            tipo_activo.save()
            serializer = self.get_serializer(tipo_activo)
            return Response(serializer.data)
        except TipoActivo.DoesNotExist:
            return Response(
                {'error': 'Tipo de activo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        try:
            tipo_activo = self.get_object()
            tipo_activo.estado = 1
            tipo_activo.save()
            serializer = self.get_serializer(tipo_activo)
            return Response(serializer.data)
        except TipoActivo.DoesNotExist:
            return Response(
                {'error': 'Tipo de activo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    def destroy(self, request, *args, **kwargs):
        tipo_activo = self.get_object()
        deps = _dependencias_activas(
            activos=Activo.objects.filter(tipo_id=tipo_activo.id).count()
        )

        try:
            with transaction.atomic():
                activos = list(Activo.objects.filter(tipo_id=tipo_activo.id))
                activos_eliminados = 0
                puertos_eliminados = 0
                enlaces_afectados = 0
                segmentos_afectados = 0

                for activo in activos:
                    res = _eliminar_activo_fisico(activo)
                    activos_eliminados += 1
                    puertos_eliminados += res.get('puertos_fo_eliminados', 0)
                    enlaces_afectados += res.get('enlaces_afectados', 0)
                    segmentos_afectados += res.get('segmentos_afectados', 0)

                tipo_activo.delete()

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Tipo de activo "{tipo_activo.descripcion}" eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    'activos_eliminados': activos_eliminados,
                    'puertos_fo_eliminados': puertos_eliminados,
                    'enlaces_afectados': enlaces_afectados,
                    'segmentos_afectados': segmentos_afectados
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el tipo de activo por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

class CableViewSet(viewsets.ModelViewSet):
    queryset = Cable.objects.all()
    serializer_class = CableSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CablePagination 

    def get_queryset(self):
        queryset = Cable.objects.all().select_related('tipo')
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        # Filtrado por búsqueda
        if search:
            queryset = queryset.filter(
                Q(codigo__icontains=search) |
                Q(tipo__tipo__icontains=search) |
                Q(cant_hilos__icontains=search) |
                Q(estado__icontains=search) |
                Q(id__icontains=search)
            )

        # Filtrado por estado
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        # ORDENAMIENTO
        if sort_by:
            # Mapeo de campos del frontend a campos del modelo
            field_mapping = {
                'codigo': 'codigo',
                'tipo': 'tipo__tipo',
                'cant_hilos': 'cant_hilos',
                'estado': 'estado'
            }
            
            sort_fields = sort_by.split(',')
            order_by_fields = []
            
            for field in sort_fields:
                field = field.strip()
                if field.startswith('-'):  # Orden descendente
                    field_name = field[1:]
                    if field_name in field_mapping:
                        order_by_fields.append(f'-{field_mapping[field_name]}')
                else:  # Orden ascendente
                    if field in field_mapping:
                        order_by_fields.append(field_mapping[field])
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            # Orden por defecto
            queryset = queryset.order_by('codigo')

        return queryset

    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            cable = self.get_object()
            cable.estado = 1
            cable.save()
            serializer = self.get_serializer(cable)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al habilitar cable: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            cable = self.get_object()
            cable.estado = 0
            cable.save()
            serializer = self.get_serializer(cable)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al deshabilitar cable: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
    # Acción personalizada
    @action(detail=False, methods=['get'])
    def disponibles(self, request):
        """Retorna solo cables habilitados y con hilos disponibles"""
        cables = Cable.objects.filter(estado=1).select_related('tipo')  # estado = 1 es habilitado
        search = request.query_params.get('search')
        if search:
            cables = cables.filter(
                Q(codigo__icontains=search) |
                Q(tipo__tipo__icontains=search) |
                Q(cant_hilos__icontains=search) |
                Q(id__icontains=search)
            )
        # Filtro adicional: solo cables con hilos disponibles
        cables = [c for c in cables if c.hilos_disponibles() > 0]
        serializer = self.get_serializer(cables, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        """
        Eliminación física de cable con limpieza de dependencias.
        Orden:
        1) conexiones cable-ODF del cable
        2) hilos del cable
        3) cable
        """
        cable = self.get_object()

        try:
            with transaction.atomic():
                conexiones = list(ConexionCableOdf.objects.filter(cable_id=cable.id))
                conexiones_count = len(conexiones)
                hilos_count = Hilo.objects.filter(cable_id=cable.id).count()
                segmentos_afectados_ids = set()

                for conexion in conexiones:
                    segmentos_afectados_ids |= _marcar_segmentos_en_revision_por_conexion(
                        conexion.odf_a_id,
                        conexion.odf_b_id
                    )

                ConexionCableOdf.objects.filter(cable_id=cable.id).delete()
                Hilo.objects.filter(cable_id=cable.id).delete()
                cable.delete()

            return Response(
                {
                    'detail': 'Cable eliminado correctamente',
                    'conexiones_eliminadas': conexiones_count,
                    'hilos_eliminados': hilos_count,
                    'segmentos_afectados': len(segmentos_afectados_ids)
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el cable por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as exc:
            return Response(
                {'detail': f'Error inesperado eliminando cable: {str(exc)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class TipoCableViewSet(viewsets.ModelViewSet):
    queryset = TipoCable.objects.all()
    serializer_class = TipoCableSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = TipoCablePagination
    
    def get_queryset(self):
        queryset = TipoCable.objects.all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        # Filtrado por búsqueda - CORREGIDO: buscar en el campo 'tipo' (no 'descripcion')
        if search:
            queryset = queryset.filter(
                Q(tipo__icontains=search)  # Cambiado de 'descripcion' a 'tipo'
            )

        # Filtrado por estado
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass  # Ignorar si no es un número válido

        # ORDENAMIENTO - CORREGIDO
        if sort_by:
            # Mapeo CORREGIDO de campos del frontend a campos del modelo
            field_mapping = {
                'tipo': 'tipo',  # Cambiado de 'descripcion' a 'tipo'
                'estado': 'estado',
                '-tipo': '-tipo',  # Cambiado de '-descripcion' a '-tipo'
                '-estado': '-estado'
            }
            
            sort_fields = sort_by.split(',')
            order_by_fields = []
            
            for field in sort_fields:
                field = field.strip()
                if field in field_mapping:
                    order_by_fields.append(field_mapping[field])
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            # Orden por defecto - CORREGIDO
            queryset = queryset.order_by('tipo')  # Cambiado de 'descripcion' a 'tipo'

        return queryset
    
    def create(self, request, *args, **kwargs):
        # Asegurar que los datos tengan estado por defecto
        data = request.data.copy()
        if 'estado' not in data:
            data['estado'] = 1  # Valor por defecto: habilitado
        
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        try:
            tipo_cable = self.get_object()
            tipo_cable.estado = 0
            tipo_cable.save()
            serializer = self.get_serializer(tipo_cable)
            return Response(serializer.data)
        except TipoCable.DoesNotExist:
            return Response(
                {'error': 'Tipo de cable no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        try:
            tipo_cable = self.get_object()
            tipo_cable.estado = 1
            tipo_cable.save()
            serializer = self.get_serializer(tipo_cable)
            return Response(serializer.data)
        except TipoCable.DoesNotExist:
            return Response(
                {'error': 'Tipo de cable no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    def destroy(self, request, *args, **kwargs):
        tipo_cable = self.get_object()
        deps = _dependencias_activas(
            cables=Cable.objects.filter(tipo_id=tipo_cable.id).count()
        )

        try:
            with transaction.atomic():
                cables = list(Cable.objects.filter(tipo_id=tipo_cable.id))
                cables_eliminados = 0
                conexiones_eliminadas = 0
                hilos_eliminados = 0
                segmentos_afectados = 0

                for cable in cables:
                    res = _eliminar_cable_fisico(cable)
                    cables_eliminados += 1
                    conexiones_eliminadas += res.get('conexiones_eliminadas', 0)
                    hilos_eliminados += res.get('hilos_eliminados', 0)
                    segmentos_afectados += res.get('segmentos_afectados', 0)

                tipo_cable.delete()

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Tipo de cable "{tipo_cable.tipo}" eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    'cables_eliminados': cables_eliminados,
                    'conexiones_eliminadas': conexiones_eliminadas,
                    'hilos_eliminados': hilos_eliminados,
                    'segmentos_afectados': segmentos_afectados
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el tipo de cable por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

class PuertoFoViewSet(viewsets.ModelViewSet):
    queryset = PuertoFo.objects.all().select_related('activo')
    serializer_class = PuertoFoSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = PuertoFoPagination

    def get_queryset(self):
        queryset = PuertoFo.objects.select_related('activo', 'activo__cuarto', 'activo__tipo').all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        
        # FILTRADO POR ACTIVO
        activo_id = self.request.query_params.get('activo')
        if activo_id:
            try:
                queryset = queryset.filter(activo_id=activo_id)
            except (ValueError, TypeError):
                pass  # Ignorar si no es un ID válido
        
        # Filtrado por búsqueda
        if search:
            queryset = queryset.filter(
                Q(num_puerto__icontains=search) |
                Q(activo__descripcion__icontains=search) |
                Q(activo__codigo__icontains=search) |
                Q(activo__marca__descripcion__icontains=search) |
                Q(activo__modelo__descripcion__icontains=search) |
                Q(activo__cuarto__codigo__icontains=search)
            )
        
        # Filtrado por estado
        if estado is not None:
            # Si el estado es 'all' o cadena vacía, mostrar todos (sin filtrar)
            if str(estado).lower() == 'all' or str(estado) == '':
                # No filtrar, mostrar todos
                pass
            else:
                try:
                    estado_val = int(estado)
                    queryset = queryset.filter(estado=estado_val)
                except (ValueError, TypeError):
                    pass  # Ignorar si no es un número válido
        
        # ORDENAMIENTO. Para manejar múltiples campos
        sort_by = self.request.query_params.get('sortBy')
        sort_desc = self.request.query_params.get('sortDesc')
        
        if sort_by:
            # Mapeo de campos frontend a campos del modelo
            field_mapping = {
                'num_puerto': 'num_puerto',
                'activo_descripcion': 'activo__descripcion',
                'activo_codigo': 'activo__codigo',
                'cuarto_codigo': 'activo__cuarto__codigo',
                'estado': 'estado',
                'tipo_activo': 'activo__tipo__descripcion'  # Nuevo campo
            }
            
            sort_fields = sort_by.split(',')
            sort_desc_fields = []
            if sort_desc:
                sort_desc_fields = sort_desc.split(',')
            
            order_by_fields = []
            
            for i, field in enumerate(sort_fields):
                field = field.strip()
                if field in field_mapping:
                    db_field = field_mapping[field]
                    
                    # Verificar si es descendente
                    is_descending = False
                    if i < len(sort_desc_fields):
                        is_descending = sort_desc_fields[i].lower() == 'true'
                    
                    if is_descending:
                        order_by_fields.append(f'-{db_field}')
                    else:
                        order_by_fields.append(db_field)
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            # Orden por defecto
            queryset = queryset.order_by('activo__descripcion', 'num_puerto')
        
        return queryset

    def perform_create(self, serializer):
        puerto = serializer.save()
        # Si el puerto nace en uso (caso excepcional), el estado real es 2.
        _recalcular_estado_puerto_fo(puerto.id)

    def perform_update(self, serializer):
        puerto = serializer.save()
        # Mantiene la coherencia 0/1/2 con el uso real del puerto en enlaces.
        _recalcular_estado_puerto_fo(puerto.id)

    @action(detail=False, methods=['post'], url_path='validate-unique')
    def validate_unique(self, request):
        """
        Validar si ya existe un puerto con el mismo número para el mismo activo
        """
        num_puerto = request.data.get('num_puerto')
        activo_id = request.data.get('activo_id')
        exclude_id = request.data.get('exclude_id')  # Para edición, excluir el ID actual
        
        if not num_puerto or not activo_id:
            return Response({
                'valid': False,
                'error': 'Se requieren num_puerto y activo_id'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Convertir a entero si es necesario
            num_puerto = int(num_puerto)
            activo_id = int(activo_id)
            
            queryset = PuertoFo.objects.filter(
                num_puerto=num_puerto,
                activo_id=activo_id
            )
            
            if exclude_id:
                try:
                    exclude_id = int(exclude_id)
                    queryset = queryset.exclude(id=exclude_id)
                except ValueError:
                    pass
            
            exists = queryset.exists()
            
            return Response({
                'valid': not exists,
                'exists': exists,
                'message': 'Ya existe un puerto con este número para el activo seleccionado' if exists else 'Puerto disponible'
            })
            
        except ValueError as e:
            return Response({
                'valid': False,
                'error': 'Los parámetros deben ser números válidos'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'valid': False,
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            puerto = self.get_object()
            puerto.estado = 1
            puerto.save()
            # Si el puerto sigue en uso, el estado correcto es 2 (en uso).
            _recalcular_estado_puerto_fo(puerto.id)
            puerto.refresh_from_db()
            serializer = self.get_serializer(puerto)
            return Response(serializer.data)
        except Exception as e:
            return Response({"detail": f"Error al habilitar puerto: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            puerto = self.get_object()
            en_uso = Enlace.objects.filter(eliminado=False).filter(
                Q(puerto_fo_extremo_a=puerto) | Q(puerto_fo_extremo_b=puerto)
            ).exists()
            if en_uso:
                return Response(
                    {"detail": "No se puede deshabilitar un puerto en uso por un enlace."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            puerto.estado = 0
            puerto.save()
            serializer = self.get_serializer(puerto)
            return Response(serializer.data)
        except Exception as e:
            return Response({"detail": f"Error al deshabilitar puerto: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

    def destroy(self, request, *args, **kwargs):
        puerto = self.get_object()
        deps = _dependencias_activas(
            enlaces=Enlace.objects.filter(
                Q(puerto_fo_extremo_a_id=puerto.id) | Q(puerto_fo_extremo_b_id=puerto.id)
            ).count()
        )

        try:
            with transaction.atomic():
                res = _eliminar_puerto_fo_fisico(puerto)

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Puerto FO #{puerto.num_puerto} eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    **res
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el puerto FO por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'], url_path='by-activo/(?P<activo_id>[^/.]+)')
    def by_activo(self, request, activo_id=None):
        """
        Obtener todos los puertos FO de un activo específico
        """
        try:
            # Validar que el activo existe
            activo = Activo.objects.get(id=activo_id)
            
            # Obtener puertos del activo
            puertos = PuertoFo.objects.filter(activo=activo).select_related('activo', 'activo__cuarto')
            
            # Aplicar filtros adicionales si los hay
            search = request.query_params.get('search')
            estado = request.query_params.get('estado')
            
            if search:
                puertos = puertos.filter(
                    Q(num_puerto__icontains=search) |
                    Q(activo__descripcion__icontains=search)
                )
            
            if estado is not None:
                try:
                    estado_val = int(estado)
                    puertos = puertos.filter(estado=estado_val)
                except ValueError:
                    pass
            
            # Serializar y devolver
            serializer = self.get_serializer(puertos, many=True)
            return Response({
                'activo_id': activo_id,
                'activo_codigo': activo.codigo,
                'activo_descripcion': activo.descripcion,
                'total_puertos': puertos.count(),
                'puertos': serializer.data
            })
            
        except Activo.DoesNotExist:
            return Response(
                {'error': 'Activo no encontrado'}, 
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': f'Error al obtener puertos: {str(e)}'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class EnlaceViewSet(viewsets.ModelViewSet):
    queryset = Enlace.objects.all()
    serializer_class = EnlaceSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = EnlacePagination 

    def get_queryset(self):
        # Por defecto, NO mostrar los eliminados
        mostrar_eliminados = self.request.query_params.get('eliminados', 'false').lower() == 'true'
    
        if mostrar_eliminados:
            queryset = Enlace.objects.filter(eliminado=True)
        else:
            queryset = Enlace.objects.filter(eliminado=False)
            
        queryset = queryset.select_related(
            'servicio',
            'puerto_fo_extremo_a__activo__cuarto',
            'puerto_fo_extremo_b__activo__cuarto',
            'usuario_eliminacion'
        )
        
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        completitud = self.request.query_params.get('completitud')
        
        # Filtro por Búsqueda - AMPLIADO a todos los campos
        if search:
            queryset = queryset.filter(
                Q(codigo_enlace__icontains=search) |
                Q(servicio__descripcion__icontains=search) |
                Q(puerto_fo_extremo_a__num_puerto__icontains=search) |
                Q(puerto_fo_extremo_b__num_puerto__icontains=search) |
                Q(puerto_fo_extremo_a__activo__descripcion__icontains=search) |
                Q(puerto_fo_extremo_b__activo__descripcion__icontains=search) |
                Q(puerto_fo_extremo_a__activo__codigo__icontains=search) |
                Q(puerto_fo_extremo_b__activo__codigo__icontains=search) |
                Q(puerto_fo_extremo_a__activo__cuarto__codigo__icontains=search) |
                Q(puerto_fo_extremo_b__activo__cuarto__codigo__icontains=search)
            )
        
        # Filtro por estado
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        if completitud in ('completo', 'incompleto'):
            enlace_ids = []
            for enlace in queryset:
                analysis = analizar_camino_enlace(enlace)
                if completitud == 'completo' and analysis['completo']:
                    enlace_ids.append(enlace.id)
                elif completitud == 'incompleto' and analysis['incompleto']:
                    enlace_ids.append(enlace.id)
            queryset = queryset.filter(id__in=enlace_ids)
        
        # ORDENAMIENTO - CORREGIDO
        sort_by = self.request.query_params.get('sortBy')
        if sort_by:
            sort_by = sort_by.replace('puerto_fo_extremo_a', 'puerto_fo_extremo_a__num_puerto')
            sort_by = sort_by.replace('puerto_fo_extremo_b', 'puerto_fo_extremo_b__num_puerto')
            
            sort_fields = sort_by.split(',')
            order_by_fields = []
            
            for field in sort_fields:
                field = field.strip()
                if field.startswith('-'):
                    field_name = field[1:]
                    order_by_fields.append(f'-{field_name}')
                else:
                    order_by_fields.append(field)
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            # Orden por defecto
            queryset = queryset.order_by('codigo_enlace')
        
        return queryset

    @action(detail=True, methods=['get'], url_path='topologia')
    def topologia(self, request, pk=None):
        """Construye una topologia jerarquica centrada en cuartos, activos y ODFs."""
        try:
            enlace = Enlace.objects.select_related(
                'servicio',
                'puerto_fo_extremo_a__activo__cuarto',
                'puerto_fo_extremo_b__activo__cuarto'
            ).get(pk=pk)

            segmentos = list(
                SegmentoEnlace.objects.filter(
                    enlace_id=enlace.id,
                    segmento_eliminado=False
                ).select_related(
                    'puerto_1_odf_a__odf__cuarto',
                    'puerto_1_odf_a__odf__tipo',
                    'puerto_2_odf_a__odf__cuarto',
                    'puerto_2_odf_a__odf__tipo',
                    'odf_b__cuarto',
                    'odf_b__tipo'
                ).order_by('id')
            )

            nodes = []
            edges = []
            node_ids = set()
            edge_ids = set()
            room_x_map = {}
            branch_room_order = {}
            room_y_base = {}
            ROOM_Y_START = 350
            ROOM_Y_GAP = 250

            counters = {
                'activos': set(),
                'cuartos': set(),
                'odfs': set(),
                'segmentos': len(segmentos),
                'segmentos_principales': 0,
                'segmentos_derivados': 0
            }

            def ensure_room_y(room_id):
                if room_id not in room_y_base:
                    room_y_base[room_id] = ROOM_Y_START + len(room_y_base) * ROOM_Y_GAP
                return room_y_base[room_id]

            def normalize_text(value, default='-'):
                return default if value in (None, '') else value

            def estado_label(value):
                return 'Habilitado' if value == 1 else 'Deshabilitado'

            def make_detail(element_type, title, subtitle='', fields=None):
                return {
                    'type': element_type,
                    'title': title,
                    'subtitle': subtitle,
                    'fields': fields or []
                }

            def add_node(node_id, label, category, detail, color, symbol_size=56, x=None, y=None, symbol='circle', extra=None):
                if not node_id or node_id in node_ids:
                    return
                node_ids.add(node_id)
                node = {
                    'id': node_id,
                    'name': label,
                    'category': category,
                    'symbolSize': symbol_size,
                    'symbol': symbol,
                    'draggable': True,
                    'itemStyle': {
                        'color': color,
                        'borderColor': '#ffffff',
                        'borderWidth': 2,
                        'shadowBlur': 8,
                        'shadowColor': 'rgba(0,0,0,0.15)'
                    },
                    'detail': detail
                }
                if x is not None:
                    node['x'] = x
                if y is not None:
                    node['y'] = y
                if extra:
                    node.update(extra)
                nodes.append(node)

            def add_room_node(cuarto):
                if not cuarto:
                    return None

                node_id = f'room-{cuarto.id}'

                if node_id in node_ids:
                    return node_id

                x = ensure_room_x(cuarto.id)
                y = ensure_room_y(cuarto.id)

                add_node(
                    node_id,
                    cuarto.codigo,
                    'Cuarto',
                    make_detail(
                        'Cuarto',
                        cuarto.codigo,
                        'Nodo de agrupacion',
                        [
                            {'label': 'Codigo', 'value': cuarto.codigo}
                        ]
                    ),
                    '#37474F',
                    70,
                    x,
                    y,
                    'roundRect'
                )

                return node_id

            def add_edge(edge_id, source, target, relation, detail, color='#90A4AE', width=2, line_type='solid', label_show=True, animate=False, extra=None):
                if not source or not target or edge_id in edge_ids:
                    return
                edge_ids.add(edge_id)
                edge = {
                    'id': edge_id,
                    'source': source,
                    'target': target,
                    'value': relation,
                    'lineStyle': {
                        'color': color,
                        'width': width,
                        'type': line_type,
                        'opacity': 0.95
                    },
                    'label': {
                        'show': label_show,
                        'formatter': relation,
                        'fontSize': 10,
                        'color': '#455A64'
                    },
                    'animate': animate,
                    'detail': detail
                }
                if extra:
                    edge.update(extra)
                edges.append(edge)

            room_to_odfs = defaultdict(set)
            odf_by_id = {}
            cuarto_by_id = {}
            segment_records = []

            for segmento in segmentos:
                odf_a = segmento.puerto_1_odf_a.odf if segmento.puerto_1_odf_a and segmento.puerto_1_odf_a.odf else None
                odf_b = segmento.odf_b
                cuarto_a = odf_a.cuarto if odf_a and odf_a.cuarto else None
                cuarto_b = odf_b.cuarto if odf_b and odf_b.cuarto else None
                puertos_a = []
                if segmento.puerto_1_odf_a:
                    puertos_a.append(str(segmento.puerto_1_odf_a.numero_puerto))
                if segmento.puerto_2_odf_a:
                    puertos_a.append(str(segmento.puerto_2_odf_a.numero_puerto))

                if odf_a:
                    odf_by_id[odf_a.id] = odf_a
                    counters['odfs'].add(odf_a.id)
                    if cuarto_a:
                        cuarto_by_id[cuarto_a.id] = cuarto_a
                        counters['cuartos'].add(cuarto_a.id)
                        room_to_odfs[cuarto_a.id].add(odf_a.id)
                if odf_b:
                    odf_by_id[odf_b.id] = odf_b
                    counters['odfs'].add(odf_b.id)
                    if cuarto_b:
                        cuarto_by_id[cuarto_b.id] = cuarto_b
                        counters['cuartos'].add(cuarto_b.id)
                        room_to_odfs[cuarto_b.id].add(odf_b.id)

                segment_records.append({
                    'segmento': segmento,
                    'odf_a': odf_a,
                    'odf_b': odf_b,
                    'cuarto_a': cuarto_a,
                    'cuarto_b': cuarto_b,
                    'puertos_a': puertos_a
                })
            conexion_map = {}
            if odf_by_id:
                conexiones = ConexionCableOdf.objects.filter(
                    odf_a_id__in=odf_by_id.keys(),
                    odf_b_id__in=odf_by_id.keys()
                ).select_related('cable')
                for conexion in conexiones:
                    conexion_map.setdefault(frozenset((conexion.odf_a_id, conexion.odf_b_id)), conexion)

            def format_port_range(start, count):
                if start in (None, '') or count in (None, ''):
                    return '-'
                start = int(start)
                count = int(count)
                end = start + count - 1
                return str(start) if start == end else f'{start}-{end}'

            def format_port_list(values):
                clean_values = [str(value) for value in values if value not in (None, '', '-')]
                return ', '.join(clean_values) if clean_values else '-'

            adjacency = defaultdict(list)
            directed_adjacency = defaultdict(list)
            degree = defaultdict(int)
            for record in segment_records:
                if not record['odf_a'] or not record['odf_b']:
                    continue
                adjacency[record['odf_a'].id].append((record['odf_b'].id, record['segmento'].id))
                adjacency[record['odf_b'].id].append((record['odf_a'].id, record['segmento'].id))
                directed_adjacency[record['odf_a'].id].append((record['odf_b'].id, record['segmento'].id))
                degree[record['odf_a'].id] += 1
                degree[record['odf_b'].id] += 1

            start_room_id = (
                enlace.puerto_fo_extremo_a.activo.cuarto_id
                if enlace.puerto_fo_extremo_a and enlace.puerto_fo_extremo_a.activo and enlace.puerto_fo_extremo_a.activo.cuarto_id
                else None
            )
            end_room_id = (
                enlace.puerto_fo_extremo_b.activo.cuarto_id
                if enlace.puerto_fo_extremo_b and enlace.puerto_fo_extremo_b.activo and enlace.puerto_fo_extremo_b.activo.cuarto_id
                else None
            )

            def reconstruct_path(target, prev):
                odf_path = [target]
                segment_path = []
                current = target
                while prev[current] is not None:
                    previous_node, previous_segment = prev[current]
                    odf_path.append(previous_node)
                    segment_path.append(previous_segment)
                    current = previous_node
                odf_path.reverse()
                segment_path.reverse()
                return odf_path, segment_path

            def find_path_between_rooms():
                start_candidates = list(room_to_odfs.get(start_room_id, []))
                end_candidates = set(room_to_odfs.get(end_room_id, []))
                if not start_candidates or not end_candidates:
                    return [], []
                queue = deque(start_candidates)
                prev = {candidate: None for candidate in start_candidates}
                visited = set(start_candidates)
                while queue:
                    current = queue.popleft()
                    if current in end_candidates and current not in start_candidates:
                        return reconstruct_path(current, prev)
                    for neighbor, segment_id in adjacency.get(current, []):
                        if neighbor in visited:
                            continue
                        visited.add(neighbor)
                        prev[neighbor] = (current, segment_id)
                        queue.append(neighbor)
                if start_candidates and start_candidates[0] in end_candidates:
                    return [start_candidates[0]], []
                return [], []

            def find_directed_path_between_rooms():
                start_candidates = list(room_to_odfs.get(start_room_id, []))
                end_candidates = set(room_to_odfs.get(end_room_id, []))
                if not start_candidates or not end_candidates:
                    return [], []

                queue = deque(start_candidates)
                prev = {candidate: None for candidate in start_candidates}
                visited = set(start_candidates)

                while queue:
                    current = queue.popleft()
                    if current in end_candidates and current not in start_candidates:
                        return reconstruct_path(current, prev)

                    for neighbor, segment_id in directed_adjacency.get(current, []):
                        if neighbor in visited:
                            continue
                        visited.add(neighbor)
                        prev[neighbor] = (current, segment_id)
                        queue.append(neighbor)

                if start_candidates and start_candidates[0] in end_candidates:
                    return [start_candidates[0]], []
                return [], []

            def find_spine_fallback():
                graph_nodes = list(adjacency.keys())
                if not graph_nodes:
                    return [], []

                leaves = [node_id for node_id in graph_nodes if degree.get(node_id, 0) <= 1] or [graph_nodes[0]]

                def bfs_farthest(start):
                    queue = deque([start])
                    parent = {start: None}
                    farthest = start
                    while queue:
                        current = queue.popleft()
                        farthest = current
                        for neighbor, segment_id in adjacency.get(current, []):
                            if neighbor in parent:
                                continue
                            parent[neighbor] = (current, segment_id)
                            queue.append(neighbor)
                    return farthest, parent

                left, _ = bfs_farthest(leaves[0])
                right, parent = bfs_farthest(left)
                return reconstruct_path(right, parent)

            path_analysis = analizar_camino_enlace(enlace, segmentos)
            main_odf_path = path_analysis['odf_path']
            main_segment_path = path_analysis['segment_path']

            def endpoint_odf_candidate(room_id, prefer_first=True):
                candidates = sorted(
                    list(room_to_odfs.get(room_id, [])),
                    key=lambda odf_id: odf_by_id[odf_id].codigo_odf if odf_id in odf_by_id else ''
                )
                if not candidates:
                    return None
                return candidates[0] if prefer_first else candidates[-1]

            endpoint_a_odf_id = main_odf_path[0] if main_odf_path else endpoint_odf_candidate(start_room_id, True)
            endpoint_b_odf_id = main_odf_path[-1] if main_odf_path else endpoint_odf_candidate(end_room_id, False)

            main_segment_ids = set(main_segment_path)
            main_odf_ids = set(main_odf_path)
            counters['segmentos_principales'] = len(main_segment_ids)
            counters['segmentos_derivados'] = max(counters['segmentos'] - counters['segmentos_principales'], 0)

            main_room_sequence = []
            seen_main_rooms = set()
            room_sequence_candidates = [start_room_id]
            room_sequence_candidates.extend([
                odf_by_id[odf_id].cuarto_id for odf_id in main_odf_path if odf_id in odf_by_id and odf_by_id[odf_id].cuarto_id
            ])
            room_sequence_candidates.append(end_room_id)
            for room_id in room_sequence_candidates:
                if room_id and room_id not in seen_main_rooms:
                    seen_main_rooms.add(room_id)
                    main_room_sequence.append(room_id)
                    room_x_map[room_id] = 160 + (len(main_room_sequence) - 1) * 280

            def ensure_room_x(room_id, branch=False):
                if room_id in room_x_map:
                    return room_x_map[room_id]
                if branch:
                    if room_id not in branch_room_order:
                        branch_room_order[room_id] = len(branch_room_order)
                    room_x_map[room_id] = 160 + (len(main_room_sequence) + branch_room_order[room_id]) * 280
                else:
                    room_x_map[room_id] = 160 + len(room_x_map) * 280
                return room_x_map[room_id]

            def add_odf_node(odf, is_branch=False):
                if not odf:
                    return None

                cuarto = odf.cuarto
                room_id = cuarto.id if cuarto else None

                # X se mantiene como lo tienes (flujo del enlace)
                x = ensure_room_x(room_id, is_branch or room_id not in main_room_sequence)

                # NUEVA LÓGICA DE POSICIÓN Y (SIN DUPLICAR CUARTOS)
                base_y = ensure_room_y(room_id)

                # índice del ODF dentro del mismo cuarto
                odfs_in_room = sorted(
                    list(room_to_odfs.get(room_id, [])),
                    key=lambda oid: odf_by_id[oid].codigo_odf if oid in odf_by_id else ''
                )
                try:
                    index = odfs_in_room.index(odf.id)
                except ValueError:
                    index = 0

                # separación vertical entre ODFs del mismo cuarto
                y = base_y + (index * 70)

                node_id = f'odf-{odf.id}'

                add_node(
                    node_id,
                    odf.codigo_odf,
                    'ODF',
                    make_detail(
                        'ODF',
                        odf.codigo_odf,
                        'Derivacion' if is_branch else 'Ruta principal',
                        [
                            {'label': 'Codigo', 'value': odf.codigo_odf},
                            {'label': 'Tipo', 'value': odf.tipo.descripcion if odf.tipo else '-'},
                            {'label': 'Cuarto', 'value': cuarto.codigo if cuarto else '-'},
                            {'label': 'Estado', 'value': normalize_text(odf.estado)}
                        ]
                    ),
                    '#8E24AA' if is_branch else '#6A1B9A',
                    54,
                    x,
                    y,
                    'diamond',
                    {'isMainPath': not is_branch}
                )
                
                room_node_id = add_room_node(cuarto)

                if room_node_id:
                    add_edge(
                        f'edge-room-odf-{cuarto.id}-{odf.id}',
                        room_node_id,
                        node_id,
                        'Contiene',
                        make_detail(
                            'Relacion',
                            'Cuarto contiene ODF',
                            '',
                        ),
                        '#B0BEC5',
                        1,
                        'solid',
                        False,
                        False
                    )

                return node_id

            def calculate_puertos_b(record):
                segmento = record['segmento']
                odf_a = record['odf_a']
                odf_b = record['odf_b']
                conexion = conexion_map.get(frozenset((odf_a.id, odf_b.id))) if odf_a and odf_b else None
                puertos_b = []
                if conexion and segmento.puerto_1_odf_a:
                    if conexion.odf_a_id == odf_a.id:
                        puerto_b1 = segmento.puerto_1_odf_a.numero_puerto + (conexion.num_pto_inicio_b - conexion.num_pto_inicio_a)
                    else:
                        puerto_b1 = segmento.puerto_1_odf_a.numero_puerto + (conexion.num_pto_inicio_a - conexion.num_pto_inicio_b)
                    puertos_b.append(str(puerto_b1))
                    if segmento.puerto_2_odf_a:
                        if conexion.odf_a_id == odf_a.id:
                            puerto_b2 = segmento.puerto_2_odf_a.numero_puerto + (conexion.num_pto_inicio_b - conexion.num_pto_inicio_a)
                        else:
                            puerto_b2 = segmento.puerto_2_odf_a.numero_puerto + (conexion.num_pto_inicio_a - conexion.num_pto_inicio_b)
                        puertos_b.append(str(puerto_b2))
                return puertos_b, conexion

            def get_segment_ports_for_odf(record, odf_id):
                if not record or not odf_id:
                    return []
                if record['odf_a'] and record['odf_a'].id == odf_id:
                    return record['puertos_a']
                if record['odf_b'] and record['odf_b'].id == odf_id:
                    puertos_b, _ = calculate_puertos_b(record)
                    return puertos_b
                return []

            local_edge_pairs = set()

            def add_local_odf_edge(source_odf_id, target_odf_id, relation, detail, inferred=False, edge_suffix=None, animate=None):
                if not source_odf_id or not target_odf_id or source_odf_id == target_odf_id:
                    return
                pair = (source_odf_id, target_odf_id)
                reverse_pair = (target_odf_id, source_odf_id)
                if pair in local_edge_pairs or reverse_pair in local_edge_pairs:
                    return
                local_edge_pairs.add(pair)
                edge_id = edge_suffix or f'edge-local-{source_odf_id}-{target_odf_id}'
                add_edge(
                    edge_id,
                    f'odf-{source_odf_id}',
                    f'odf-{target_odf_id}',
                    relation,
                    detail,
                    '#757575' if inferred else '#546E7A',
                    3 if inferred else 2,
                    'dashed' if inferred else 'solid',
                    True,
                    enlace.estado == 1 if animate is None else animate,
                    {
                        'inferred': inferred,
                        'localConnection': True
                    }
                )

            def build_segment_detail(record, mode_label):
                segmento = record['segmento']
                puertos_b, conexion = calculate_puertos_b(record)
                estado_segmento = 'Requiere revision' if segmento.requiere_revision else estado_label(segmento.estado)
                cable = conexion.cable if conexion and conexion.cable else None
                salto = (
                    f"{record['cuarto_a'].codigo if record['cuarto_a'] else '-'} / {record['odf_a'].codigo_odf if record['odf_a'] else '-'}"
                    f" -> "
                    f"{record['cuarto_b'].codigo if record['cuarto_b'] else '-'} / {record['odf_b'].codigo_odf if record['odf_b'] else '-'}"
                )
                return make_detail('Segmento', f'Segmento #{segmento.id}', mode_label, [
                    {'label': 'ID', 'value': segmento.id},
                    {'label': 'Enlace', 'value': enlace.codigo_enlace},
                    {'label': 'Estado', 'value': estado_segmento},
                    {'label': 'Codigo cable', 'value': cable.codigo if cable else '-'},
                    {'label': 'Tipo cable', 'value': cable.tipo.tipo if cable and cable.tipo else '-'},
                    {'label': 'Salto', 'value': salto},
                    {'label': 'Desde', 'value': record['cuarto_a'].codigo if record['cuarto_a'] else '-'},
                    {'label': 'Hacia', 'value': record['cuarto_b'].codigo if record['cuarto_b'] else '-'},
                    {'label': 'ODF origen', 'value': record['odf_a'].codigo_odf if record['odf_a'] else '-'},
                    {'label': 'Puertos origen', 'value': ', '.join(record['puertos_a']) if record['puertos_a'] else '-'},
                    {'label': 'ODF destino', 'value': record['odf_b'].codigo_odf if record['odf_b'] else '-'},
                    {'label': 'Puertos destino', 'value': ', '.join(puertos_b) if puertos_b else '-'},
                    {'label': 'Cable', 'value': cable.codigo if cable else '-'},
                    {'label': 'Motivo revision', 'value': normalize_text(segmento.motivo_revision)}
                ])

            def build_segment_label(record):
                if not record['odf_a'] or not record['odf_b']:
                    return f"Seg {record['segmento'].id}"
                left = record['odf_a'].codigo_odf
                right = record['odf_b'].codigo_odf
                return f"{left} -> {right}"

            def segment_color(record, principal=False):
                segmento = record['segmento']
                if segmento.requiere_revision:
                    return '#F57C00'
                if segmento.estado == 1:
                    return '#2E7D32' if principal else '#FF8F00'
                return '#C62828'

            segment_record_map = {record['segmento'].id: record for record in segment_records}

            for odf_id in main_odf_path:
                add_odf_node(odf_by_id.get(odf_id), False)

            for segment_id in main_segment_path:
                record = segment_record_map.get(segment_id)
                if not record or not record['odf_a'] or not record['odf_b']:
                    continue
                add_edge(
                    f'edge-main-segment-{segment_id}',
                    f'odf-{record["odf_a"].id}',
                    f'odf-{record["odf_b"].id}',
                    build_segment_label(record),
                    build_segment_detail(record, 'Ruta principal'),
                    segment_color(record, True),
                    5,
                    'dashed' if record['segmento'].requiere_revision else 'solid',
                    True,
                    record['segmento'].estado == 1 and not record['segmento'].requiere_revision
                )

            for record in segment_records:
                if record['segmento'].id in main_segment_ids:
                    continue
                if record['odf_a'] and record['odf_a'].id not in main_odf_ids:
                    add_odf_node(record['odf_a'], True)
                elif record['odf_a']:
                    add_odf_node(record['odf_a'], False)
                if record['odf_b'] and record['odf_b'].id not in main_odf_ids:
                    add_odf_node(record['odf_b'], True)
                elif record['odf_b']:
                    add_odf_node(record['odf_b'], False)

                if record['odf_a'] and record['odf_b']:
                    add_edge(
                        f'edge-branch-segment-{record["segmento"].id}',
                        f'odf-{record["odf_a"].id}',
                        f'odf-{record["odf_b"].id}',
                        build_segment_label(record),
                        build_segment_detail(record, 'Derivacion'),
                        segment_color(record, False),
                        3,
                        'dotted' if not record['segmento'].requiere_revision else 'dashed',
                        True,
                        record['segmento'].estado == 1 and not record['segmento'].requiere_revision
                    )

            for conexion in conexion_map.values():
                odf_left = odf_by_id.get(conexion.odf_a_id)
                odf_right = odf_by_id.get(conexion.odf_b_id)
                if not odf_left or not odf_right:
                    continue
                if not odf_left.cuarto_id or odf_left.cuarto_id != odf_right.cuarto_id:
                    continue
                room_code = odf_left.cuarto.codigo if odf_left.cuarto else '-'
                add_local_odf_edge(
                    odf_left.id,
                    odf_right.id,
                    f'{odf_left.codigo_odf} -> {odf_right.codigo_odf}',
                    make_detail(
                        'Relacion',
                        f'{odf_left.codigo_odf} -> {odf_right.codigo_odf}',
                        'Conexion por cable en el mismo cuarto',
                        [
                            {'label': 'Cuarto', 'value': room_code},
                            {'label': 'Tipo', 'value': 'Conexion de cable entre ODFs'},
                            {'label': 'Codigo cable', 'value': conexion.cable.codigo if conexion.cable else '-'},
                            {'label': 'Tipo cable', 'value': conexion.cable.tipo.tipo if conexion.cable and conexion.cable.tipo else '-'},
                            {'label': 'Desde', 'value': odf_left.cuarto.codigo if odf_left.cuarto else '-'},
                            {'label': 'Hacia', 'value': odf_right.cuarto.codigo if odf_right.cuarto else '-'},
                            {'label': 'ODF origen', 'value': odf_left.codigo_odf},
                            {'label': 'ODF destino', 'value': odf_right.codigo_odf},
                            {'label': 'Puertos origen', 'value': format_port_range(conexion.num_pto_inicio_a, conexion.cant_hilos)},
                            {'label': 'Puertos destino', 'value': format_port_range(conexion.num_pto_inicio_b, conexion.cant_hilos)}
                        ]
                    ),
                    inferred=False,
                    edge_suffix=f'edge-local-cable-{conexion.id}'
                )

            for index in range(len(main_odf_path) - 1):
                source_odf_id = main_odf_path[index]
                target_odf_id = main_odf_path[index + 1]
                source_odf = odf_by_id.get(source_odf_id)
                target_odf = odf_by_id.get(target_odf_id)
                if not source_odf or not target_odf:
                    continue
                if source_odf.cuarto_id != target_odf.cuarto_id:
                    continue

                source_record = next((record for record in segment_records if record['odf_a'] and record['odf_a'].id == source_odf_id), None)
                target_record = next((record for record in segment_records if record['odf_b'] and record['odf_b'].id == target_odf_id), None)
                known_source_ports = get_segment_ports_for_odf(source_record, source_odf_id)
                known_target_ports = get_segment_ports_for_odf(target_record, target_odf_id)

                add_local_odf_edge(
                    source_odf_id,
                    target_odf_id,
                    f'{source_odf.codigo_odf} -> {target_odf.codigo_odf}',
                    make_detail(
                        'Relacion',
                        f'{source_odf.codigo_odf} -> {target_odf.codigo_odf}',
                        'Conexion inferida en el mismo cuarto',
                        [
                            {'label': 'Cuarto', 'value': source_odf.cuarto.codigo if source_odf.cuarto else '-'},
                            {'label': 'Tipo', 'value': 'Continuidad inferida entre ODFs del cuarto'},
                            {'label': 'Puertos origen conocidos', 'value': format_port_list(known_source_ports)},
                            {'label': 'Puertos destino conocidos', 'value': format_port_list(known_target_ports)},
                            {'label': 'Motivo', 'value': 'La ruta entra y sale del mismo cuarto usando ODFs distintos, sin una conexion local explicitamente modelada.'}
                        ]
                    ),
                    inferred=True,
                    edge_suffix=f'edge-local-inferred-main-{source_odf_id}-{target_odf_id}'
                )

            def add_endpoint_chain(puerto, extremo, target_odf_id=None):
                if not puerto or not puerto.activo:
                    return
                activo = puerto.activo
                cuarto = activo.cuarto
                counters['activos'].add(activo.id)
                if cuarto:
                    counters['cuartos'].add(cuarto.id)
                    x = ensure_room_x(cuarto.id, cuarto.id not in main_room_sequence)
                else:
                    x = 160 if extremo == 'A' else 160 + max(len(main_room_sequence) - 1, 1) * 280
                activo_id = f'activo-{activo.id}'
                add_node(
                    activo_id,
                    activo.codigo or f'Activo {activo.id}',
                    'Activo',
                    make_detail('Activo', activo.codigo or f'Activo {activo.id}', f'Extremo {extremo}', [
                        {'label': 'Codigo', 'value': normalize_text(activo.codigo)},
                        {'label': 'Descripcion', 'value': normalize_text(activo.descripcion)},
                        {'label': 'Cuarto', 'value': cuarto.codigo if cuarto else '-'},
                        {'label': 'Estado', 'value': activo.estado}
                    ]),
                    '#1565C0',
                    56,
                    x,
                    250,
                    'circle'
                )
                if target_odf_id:
                    target_odf = odf_by_id.get(target_odf_id)
                    destino = target_odf.codigo_odf if target_odf else f'ODF {target_odf_id}'
                    add_edge(
                        f'edge-activo-{activo.id}-odf-{target_odf_id}',
                        activo_id,
                        f'odf-{target_odf_id}',
                        f"PFO {puerto.num_puerto} -> {destino}",
                        make_detail('Relacion', f'{activo.codigo or activo.id} -> {destino}', f'Extremo {extremo}', [
                            {'label': 'Tipo', 'value': 'Conexion local activo a ODF'},
                            {'label': 'Extremo', 'value': extremo},
                            {'label': 'Cuarto', 'value': cuarto.codigo if cuarto else '-'},
                            {'label': 'Activo', 'value': activo.codigo or f'Activo {activo.id}'},
                            {'label': 'Puerto FO', 'value': puerto.num_puerto},
                            {'label': 'ODF', 'value': destino},
                            {'label': 'Motivo', 'value': 'Conexion inferida por coexistencia del activo y el ODF en el mismo cuarto.'}
                        ]),
                        '#757575',
                        3,
                        'dashed',
                        True,
                        enlace.estado == 1,
                        {
                            'inferred': True,
                            'localConnection': True
                        }
                    )

                    room_node_id = add_room_node(cuarto)

                    if room_node_id:
                        add_edge(
                            f'edge-room-activo-{cuarto.id}-{activo.id}',
                            room_node_id,
                            activo_id,
                            'Contiene',
                            make_detail('Relacion', 'Cuarto contiene activo'),
                            '#B0BEC5',
                            1,
                            'solid',
                            False,
                            False
                        )

            if endpoint_a_odf_id and endpoint_a_odf_id in odf_by_id:
                add_odf_node(odf_by_id.get(endpoint_a_odf_id), endpoint_a_odf_id not in main_odf_ids)
            if endpoint_b_odf_id and endpoint_b_odf_id in odf_by_id:
                add_odf_node(odf_by_id.get(endpoint_b_odf_id), endpoint_b_odf_id not in main_odf_ids)

            add_endpoint_chain(enlace.puerto_fo_extremo_a, 'A', endpoint_a_odf_id)
            add_endpoint_chain(enlace.puerto_fo_extremo_b, 'B', endpoint_b_odf_id)

            def build_endpoint_info(puerto, extremo):
                if not puerto or not puerto.activo:
                    return None
                activo = puerto.activo
                cuarto = activo.cuarto
                return {
                    'extremo': extremo,
                    'room_id': cuarto.id if cuarto else None,
                    'room_code': cuarto.codigo if cuarto else '-',
                    'activo_codigo': activo.codigo or f'Activo {activo.id}',
                    'activo_descripcion': normalize_text(activo.descripcion),
                    'puerto_fo': puerto.num_puerto,
                    'activo_estado': activo.estado,
                    'puerto_estado': puerto.estado
                }

            endpoint_a = build_endpoint_info(enlace.puerto_fo_extremo_a, 'A')
            endpoint_b = build_endpoint_info(enlace.puerto_fo_extremo_b, 'B')

            room_by_id = {}
            for record in segment_records:
                if record['cuarto_a']:
                    room_by_id[record['cuarto_a'].id] = record['cuarto_a']
                if record['cuarto_b']:
                    room_by_id[record['cuarto_b'].id] = record['cuarto_b']
            if endpoint_a and endpoint_a['room_id'] and endpoint_a['room_id'] not in room_by_id:
                room_by_id[endpoint_a['room_id']] = enlace.puerto_fo_extremo_a.activo.cuarto
            if endpoint_b and endpoint_b['room_id'] and endpoint_b['room_id'] not in room_by_id:
                room_by_id[endpoint_b['room_id']] = enlace.puerto_fo_extremo_b.activo.cuarto

            main_card_models = {}
            for index, room_id in enumerate(main_room_sequence):
                cuarto = room_by_id.get(room_id)
                if not cuarto:
                    continue
                endpoint = endpoint_a if endpoint_a and endpoint_a['room_id'] == room_id else endpoint_b if endpoint_b and endpoint_b['room_id'] == room_id else None
                role = f'Paso {index + 1}'
                if endpoint and endpoint['extremo'] == 'A':
                    role = 'Extremo A'
                elif endpoint and endpoint['extremo'] == 'B':
                    role = 'Extremo B'
                main_card_models[room_id] = {
                    'id': f'main-room-{room_id}',
                    'room': cuarto,
                    'title': cuarto.codigo,
                    'subtitle': role,
                    'activo': endpoint,
                    'odfs': [],
                    'entries': [],
                    'exits': [],
                    'local_links': [],
                    'confidence': 'Alta' if endpoint else 'Media'
                }

            def append_unique(lst, value):
                if value and value not in lst:
                    lst.append(value)

            for segment_id in main_segment_path:
                record = segment_record_map.get(segment_id)
                if not record or not record['odf_a'] or not record['odf_b']:
                    continue
                puertos_b, conexion = calculate_puertos_b(record)
                cable_codigo = conexion.cable.codigo if conexion and conexion.cable else 'Sin cable registrado'
                room_a_id = record['cuarto_a'].id if record['cuarto_a'] else None
                room_b_id = record['cuarto_b'].id if record['cuarto_b'] else None
                if room_a_id in main_card_models:
                    append_unique(main_card_models[room_a_id]['odfs'], record['odf_a'].codigo_odf)
                    append_unique(main_card_models[room_a_id]['exits'], f"Seg {segment_id}: hacia {record['cuarto_b'].codigo if record['cuarto_b'] else '-'} por cable {cable_codigo} usando ODF {record['odf_a'].codigo_odf} / puertos {', '.join(record['puertos_a']) if record['puertos_a'] else '-'}")
                if room_b_id in main_card_models:
                    append_unique(main_card_models[room_b_id]['odfs'], record['odf_b'].codigo_odf)
                    append_unique(main_card_models[room_b_id]['entries'], f"Seg {segment_id}: desde {record['cuarto_a'].codigo if record['cuarto_a'] else '-'} por cable {cable_codigo} hacia ODF {record['odf_b'].codigo_odf} / puertos {', '.join(puertos_b) if puertos_b else '-'}")

            if endpoint_a and endpoint_a_odf_id and endpoint_a['room_id'] in main_card_models and endpoint_a_odf_id in odf_by_id:
                append_unique(main_card_models[endpoint_a['room_id']]['odfs'], odf_by_id[endpoint_a_odf_id].codigo_odf)
                append_unique(main_card_models[endpoint_a['room_id']]['local_links'], f"Activo {endpoint_a['activo_codigo']} / Puerto FO {endpoint_a['puerto_fo']} accede a ODF {odf_by_id[endpoint_a_odf_id].codigo_odf} en el mismo cuarto. Cable local no modelado.")
            if endpoint_b and endpoint_b_odf_id and endpoint_b['room_id'] in main_card_models and endpoint_b_odf_id in odf_by_id:
                append_unique(main_card_models[endpoint_b['room_id']]['odfs'], odf_by_id[endpoint_b_odf_id].codigo_odf)
                append_unique(main_card_models[endpoint_b['room_id']]['local_links'], f"ODF {odf_by_id[endpoint_b_odf_id].codigo_odf} entrega al activo {endpoint_b['activo_codigo']} / Puerto FO {endpoint_b['puerto_fo']} en el mismo cuarto. Cable local no modelado.")

            for edge in edges:
                if not edge.get('localConnection'):
                    continue
                source_id = edge.get('source', '').replace('odf-', '')
                target_id = edge.get('target', '').replace('odf-', '')
                try:
                    source_odf_id = int(source_id)
                    target_odf_id = int(target_id)
                except (TypeError, ValueError):
                    continue
                source_odf = odf_by_id.get(source_odf_id)
                target_odf = odf_by_id.get(target_odf_id)
                if not source_odf or not target_odf or source_odf.cuarto_id != target_odf.cuarto_id:
                    continue
                room_id = source_odf.cuarto_id
                if room_id not in main_card_models:
                    continue
                edge_detail = edge.get('detail', {})
                detail_fields = {field.get('label'): field.get('value') for field in edge_detail.get('fields', [])}
                descriptor = 'inferencia' if edge.get('inferred') else 'cable'
                append_unique(
                    main_card_models[room_id]['local_links'],
                    (
                        f"{source_odf.codigo_odf} conecta con {target_odf.codigo_odf} por {descriptor}"
                        f" / puertos origen {detail_fields.get('Puertos origen', detail_fields.get('Puertos origen conocidos', '-'))}"
                        f" / puertos destino {detail_fields.get('Puertos destino', detail_fields.get('Puertos destino conocidos', '-'))}"
                    )
                )

            def make_card(model, detail_type='Card de ruta'):
                room = model['room']
                activo = model['activo']
                fields = [
                    {'label': 'Cuarto', 'value': room.codigo},
                    {'label': 'Rol', 'value': model['subtitle']},
                    {'label': 'Activo', 'value': activo['activo_codigo'] if activo else 'No determinado automaticamente'},
                    {'label': 'Puerto FO', 'value': activo['puerto_fo'] if activo else '-'},
                    {'label': 'ODFs del cuarto', 'value': ', '.join(model['odfs']) if model['odfs'] else 'Sin ODF inferido'},
                    {'label': 'Entrada troncal', 'value': ' | '.join(model['entries']) if model['entries'] else 'Inicio de ruta o sin entrada'},
                    {'label': 'Salida troncal', 'value': ' | '.join(model['exits']) if model['exits'] else 'Fin de ruta o sin salida'},
                    {'label': 'Conexion local', 'value': ' | '.join(model['local_links']) if model['local_links'] else 'No modelada en base'},
                    {'label': 'Confianza', 'value': model['confidence']}
                ]
                detail = make_detail(detail_type, room.codigo, model['subtitle'], fields)
                return {
                    'id': model['id'],
                    'title': model['title'],
                    'subtitle': model['subtitle'],
                    'fields': fields,
                    'detail': detail,
                }

            cards_main = [make_card(main_card_models[room_id]) for room_id in main_room_sequence if room_id in main_card_models]

            branch_groups = []
            for record in segment_records:
                if record['segmento'].id in main_segment_ids:
                    continue
                puertos_b, conexion = calculate_puertos_b(record)
                cable_codigo = conexion.cable.codigo if conexion and conexion.cable else 'Sin cable registrado'
                branch_title = f"Segmento #{record['segmento'].id}"
                branch_anchor = record['cuarto_a'].codigo if record['cuarto_a'] and record['cuarto_a'].id in main_room_sequence else record['cuarto_b'].codigo if record['cuarto_b'] and record['cuarto_b'].id in main_room_sequence else 'Ruta independiente'
                branch_cards = []
                if record['cuarto_a']:
                    branch_cards.append({
                        'id': f"branch-{record['segmento'].id}-a",
                        'title': record['cuarto_a'].codigo,
                        'subtitle': 'Origen de derivacion',
                        'fields': [
                            {'label': 'Cuarto', 'value': record['cuarto_a'].codigo},
                            {'label': 'Activo', 'value': 'No determinado automaticamente'},
                            {'label': 'ODF', 'value': record['odf_a'].codigo_odf if record['odf_a'] else '-'},
                            {'label': 'Puertos ODF', 'value': ', '.join(record['puertos_a']) if record['puertos_a'] else '-'},
                            {'label': 'Cable hacia siguiente', 'value': cable_codigo},
                            {'label': 'Observacion', 'value': 'Derivacion inferida desde la estructura del enlace'}
                        ],
                        'detail': make_detail('Card derivacion', record['cuarto_a'].codigo, branch_title, [
                            {'label': 'Segmento', 'value': record['segmento'].id},
                            {'label': 'ODF origen', 'value': record['odf_a'].codigo_odf if record['odf_a'] else '-'},
                            {'label': 'Puertos origen', 'value': ', '.join(record['puertos_a']) if record['puertos_a'] else '-'},
                            {'label': 'Cable', 'value': cable_codigo}
                        ])
                    })
                if record['cuarto_b']:
                    branch_cards.append({
                        'id': f"branch-{record['segmento'].id}-b",
                        'title': record['cuarto_b'].codigo,
                        'subtitle': 'Destino de derivacion',
                        'fields': [
                            {'label': 'Cuarto', 'value': record['cuarto_b'].codigo},
                            {'label': 'Activo', 'value': 'No determinado automaticamente'},
                            {'label': 'ODF', 'value': record['odf_b'].codigo_odf if record['odf_b'] else '-'},
                            {'label': 'Puertos ODF', 'value': ', '.join(puertos_b) if puertos_b else '-'},
                            {'label': 'Cable recibido', 'value': cable_codigo},
                            {'label': 'Observacion', 'value': 'Derivacion inferida desde la estructura del enlace'}
                        ],
                        'detail': make_detail('Card derivacion', record['cuarto_b'].codigo, branch_title, [
                            {'label': 'Segmento', 'value': record['segmento'].id},
                            {'label': 'ODF destino', 'value': record['odf_b'].codigo_odf if record['odf_b'] else '-'},
                            {'label': 'Puertos destino', 'value': ', '.join(puertos_b) if puertos_b else '-'},
                            {'label': 'Cable', 'value': cable_codigo}
                        ])
                    })
                branch_groups.append({
                    'id': f"branch-group-{record['segmento'].id}",
                    'title': branch_title,
                    'anchor': branch_anchor,
                    'cards': branch_cards
                })

            response = {
                'enlace': {
                    'id': enlace.id,
                    'codigo_enlace': enlace.codigo_enlace,
                    'servicio': enlace.servicio.descripcion if enlace.servicio else 'Sin servicio',
                    'estado': enlace.estado
                },
                'summary': {
                    'total_segmentos': counters['segmentos'],
                    'segmentos_ruta_principal': counters['segmentos_principales'],
                    'segmentos_derivados': counters['segmentos_derivados'],
                    'total_activos': len(counters['activos']),
                    'total_cuartos': len(counters['cuartos']),
                    'total_odfs': len(counters['odfs']),
                    'total_nodos': len(nodes),
                    'total_relaciones': len(edges),
                    'enlace_completo': path_analysis['completo'],
                    'enlace_incompleto': path_analysis['incompleto'],
                    'motivo_incompleto': path_analysis['motivo']
                },
                'path': {
                    'complete': path_analysis['completo'],
                    'incomplete': path_analysis['incompleto'],
                    'reason': path_analysis['motivo'],
                    'start_room_id': path_analysis['start_room_id'],
                    'end_room_id': path_analysis['end_room_id'],
                    'room_ids': path_analysis['room_path'],
                    'odf_ids': path_analysis['odf_path'],
                    'segment_ids': path_analysis['segment_path'],
                    'reachable_room_ids': path_analysis['reachable_room_ids']
                },
                'cards': {
                    'main': cards_main,
                    'branches': branch_groups
                },
                'layout': 'hierarchical',
                'nodes': nodes,
                'edges': edges
            }
            return Response(response, status=status.HTTP_200_OK)
        except Enlace.DoesNotExist:
            return Response({'detail': 'Enlace no encontrado.'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error generando topologia del enlace {pk}: {str(e)}", exc_info=True)
            return Response(
                {'detail': f'No se pudo generar la topologia: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    def create(self, request, *args, **kwargs):
        """
        Si existe un enlace eliminado con el mismo codigo_enlace,
        se reutiliza (reactiva) en lugar de fallar por unicidad.
        """
        codigo = request.data.get('codigo_enlace')
        if codigo:
            enlace_eliminado = Enlace.objects.filter(
                codigo_enlace=codigo,
                eliminado=True
            ).first()
            if enlace_eliminado:
                previous_port_ids = [
                    enlace_eliminado.puerto_fo_extremo_a_id,
                    enlace_eliminado.puerto_fo_extremo_b_id
                ]
                serializer = self.get_serializer(enlace_eliminado, data=request.data)
                serializer.is_valid(raise_exception=True)
                serializer.save(
                    eliminado=False,
                    fecha_eliminacion=None,
                    usuario_eliminacion=None
                )
                _sincronizar_puertos_fo_estado(previous_port_ids + [
                    serializer.instance.puerto_fo_extremo_a_id,
                    serializer.instance.puerto_fo_extremo_b_id
                ])
                headers = self.get_success_headers(serializer.data)
                return Response(serializer.data, status=status.HTTP_200_OK, headers=headers)

        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        enlace = serializer.save()
        _sincronizar_puertos_fo_estado([
            enlace.puerto_fo_extremo_a_id,
            enlace.puerto_fo_extremo_b_id
        ])

    def perform_update(self, serializer):
        previous_port_ids = [
            serializer.instance.puerto_fo_extremo_a_id,
            serializer.instance.puerto_fo_extremo_b_id
        ]
        enlace = serializer.save()
        _sincronizar_puertos_fo_estado(previous_port_ids + [
            enlace.puerto_fo_extremo_a_id,
            enlace.puerto_fo_extremo_b_id
        ])
        
    def destroy(self, request, *args, **kwargs):
        """Eliminación suave de enlace y sus segmentos"""
        try:
            # OBTENER EL ENLACE INCLUSO SI ESTÁ ELIMINADO (usar get_object_or_404)
            from django.shortcuts import get_object_or_404
            enlace = get_object_or_404(Enlace, pk=kwargs.get('pk'))
            affected_port_ids = [
                enlace.puerto_fo_extremo_a_id,
                enlace.puerto_fo_extremo_b_id
            ]
            
            # Verificar que no esté ya eliminado
            if enlace.eliminado:
                return Response(
                    {"detail": "Este enlace ya está eliminado"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # 1. Marcar TODOS los segmentos de enlace como eliminados
            segmentos = SegmentoEnlace.objects.filter(enlace=enlace)
            
            total_segmentos = segmentos.count()
            segmentos_eliminados_ahora = 0
            
            for segmento in segmentos:
                # Solo procesar si no está ya eliminado
                if not segmento.segmento_eliminado:
                    # Liberar puertos ODF A del segmento
                    if segmento.puerto_1_odf_a:
                        segmento.puerto_1_odf_a.estado = 1  # Disponible
                        segmento.puerto_1_odf_a.save()
                    
                    if segmento.puerto_2_odf_a:
                        segmento.puerto_2_odf_a.estado = 1  # Disponible
                        segmento.puerto_2_odf_a.save()
                    
                    # IMPORTANTE: También liberar puertos ODF B
                    self._liberar_puertos_odf_b_segmento(segmento)
                    
                    # Marcar segmento como eliminado
                    segmento.segmento_eliminado = True
                    segmento.fecha_eliminacion = timezone.now()
                    segmento.usuario_segmento_eliminacion = request.user
                    segmento.save(update_fields=['segmento_eliminado', 'fecha_eliminacion', 'usuario_segmento_eliminacion'])
                    segmentos_eliminados_ahora += 1
            
            # 3. Marcar enlace como eliminado
            enlace.eliminado = True
            enlace.fecha_eliminacion = timezone.now()
            enlace.usuario_eliminacion = request.user
            enlace.estado = 0  # Deshabilitar también
            enlace.save(update_fields=['eliminado', 'fecha_eliminacion', 'usuario_eliminacion', 'estado'])
            _sincronizar_puertos_fo_estado(affected_port_ids)
            
            # DEBUG: Verificar que se guardaron los datos
            logger.info(f"Enlace {enlace.id} eliminado por usuario {request.user.id} ({request.user.username})")
            for segmento in segmentos:
                if segmento.segmento_eliminado:
                    logger.info(f"Segmento {segmento.id} eliminado - Fecha: {segmento.fecha_eliminacion}, Usuario: {segmento.usuario_segmento_eliminacion_id}")
            
            # Retornar también el total de segmentos eliminados
            return Response(
                {
                    "detail": f"Enlace '{enlace.codigo_enlace}' eliminado correctamente. Recursos liberados.",
                    "id": enlace.id,
                    "codigo_enlace": enlace.codigo_enlace,
                    "eliminado": True,
                    "total_segmentos": total_segmentos,
                    "segmentos_eliminados_ahora": segmentos_eliminados_ahora,
                    "fecha_eliminacion": enlace.fecha_eliminacion.isoformat() if enlace.fecha_eliminacion else None,
                    "usuario_eliminacion": {
                        "id": request.user.id,
                        "username": request.user.username,
                        "nombre_completo": f"{request.user.first_name} {request.user.last_name}".strip() or request.user.username
                    } if request.user else None
                },
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            logger.error(f"Error al eliminar enlace: {str(e)}", exc_info=True)
            return Response(
                {"detail": f"Error al eliminar enlace: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    # Acción para eliminación permanente
    @action(detail=True, methods=['delete'], url_path='eliminar-permanentemente')
    def eliminar_permanentemente(self, request, pk=None):
        """Eliminación física/permanente de un enlace ya eliminado"""
        try:
            # Obtener el enlace incluso si está eliminado
            enlace = Enlace.objects.get(pk=pk)
            
            # Verificar que esté marcado como eliminado
            if not enlace.eliminado:
                return Response(
                    {"detail": "Este enlace no está eliminado. Use eliminación suave primero."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Eliminar físicamente todos los segmentos asociados
            segmentos = SegmentoEnlace.objects.filter(enlace=enlace)
            segmentos.delete()
            
            # Guardar información antes de eliminar (para logging)
            codigo_enlace = enlace.codigo_enlace
            
            # Eliminar físicamente el enlace
            enlace.delete()
            
            logger.info(f"Enlace {codigo_enlace} eliminado permanentemente por usuario {request.user.username}")
            
            return Response(
                {
                    "detail": "Enlace eliminado permanentemente de la base de datos.",
                    "codigo_enlace": codigo_enlace
                },
                status=status.HTTP_200_OK
            )
            
        except Enlace.DoesNotExist:
            return Response(
                {"detail": "Enlace no encontrado."},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error al eliminar permanentemente enlace: {str(e)}", exc_info=True)
            return Response(
                {"detail": f"Error al eliminar permanentemente: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    # Agregar acción para obtener segmentos eliminados de un enlace
    @action(detail=True, methods=['get'], url_path='segmentos-eliminados')
    def segmentos_eliminados(self, request, pk=None):
        """Obtener todos los segmentos eliminados de un enlace con información detallada"""
        try:
            # Usar get_object_or_404 para obtener el enlace (incluidos eliminados)
            from django.shortcuts import get_object_or_404
            
            # Primero intentar obtener el enlace incluso si está eliminado
            try:
                enlace = Enlace.objects.get(pk=pk)
            except Enlace.DoesNotExist:
                return Response(
                    {"detail": "Enlace no encontrado"},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Obtener segmentos eliminados de este enlace
            segmentos = SegmentoEnlace.objects.filter(
                enlace=enlace,
                segmento_eliminado=True
            ).select_related(
                'puerto_1_odf_a__odf__cuarto',
                'puerto_2_odf_a__odf__cuarto',
                'odf_b__cuarto',
                'enlace__servicio',
                'usuario_segmento_eliminacion'
            )
            
            # Serializar los segmentos
            from .serializers import SegmentoEnlaceSerializer
            serializer = SegmentoEnlaceSerializer(segmentos, many=True)
            
            return Response({
                'enlace_id': enlace.id,
                'codigo_enlace': enlace.codigo_enlace,
                'total_segmentos': segmentos.count(),
                'segmentos': serializer.data
            })
            
        except Exception as e:
            logger.error(f"Error al obtener segmentos eliminados: {str(e)}")
            return Response(
                {"detail": f"Error al obtener segmentos: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def _liberar_puertos_odf_b_segmento(self, segmento):
        """Liberar puertos ODF B ocupados por un segmento"""
        try:
            if not segmento.odf_b_id or not segmento.puerto_1_odf_a:
                return

            # Buscar la conexión entre ODFs
            from .models import ConexionCableOdf
            odf_a_obj = segmento.puerto_1_odf_a.odf
            odf_b_obj = segmento.odf_b

            conexion = ConexionCableOdf.objects.filter(
                Q(odf_a=odf_a_obj, odf_b=odf_b_obj) |
                Q(odf_a=odf_b_obj, odf_b=odf_a_obj)
            ).first()

            if not conexion:
                return

            puertos_b_nums = []

            # Calcular puerto B equivalente para puerto_1_odf_a
            if conexion.odf_a_id == odf_a_obj.id:
                puerto_b1 = segmento.puerto_1_odf_a.numero_puerto + (conexion.num_pto_inicio_b - conexion.num_pto_inicio_a)
            else:
                puerto_b1 = segmento.puerto_1_odf_a.numero_puerto + (conexion.num_pto_inicio_a - conexion.num_pto_inicio_b)
            puertos_b_nums.append(puerto_b1)

            # Si existe segundo puerto A
            if segmento.puerto_2_odf_a:
                if conexion.odf_a_id == segmento.puerto_2_odf_a.odf_id:
                    puerto_b2 = segmento.puerto_2_odf_a.numero_puerto + (conexion.num_pto_inicio_b - conexion.num_pto_inicio_a)
                else:
                    puerto_b2 = segmento.puerto_2_odf_a.numero_puerto + (conexion.num_pto_inicio_a - conexion.num_pto_inicio_b)
                puertos_b_nums.append(puerto_b2)

            # Liberar los puertos correspondientes en PuertosOdf
            qs = PuertosOdf.objects.filter(odf_id=segmento.odf_b_id, numero_puerto__in=puertos_b_nums)
            for p in qs:
                p.estado = 1  # disponible
                p.save()
        except Exception as e:
            logger.error(f"Error al liberar puertos ODF B: {str(e)}")
    
    @action(detail=False, methods=['get'], url_path='eliminados')
    def listar_eliminados(self, request):
        """Listar solo enlaces eliminados"""
        queryset = Enlace.objects.filter(eliminado=True).select_related(
            'servicio',
            'puerto_fo_extremo_a__activo__cuarto',
            'puerto_fo_extremo_b__activo__cuarto',
            'usuario_eliminacion'
        )
        
        # Aplicar filtros similares a get_queryset
        search = request.query_params.get('search')
        if search:
            queryset = queryset.filter(
                Q(codigo_enlace__icontains=search) |
                Q(servicio__descripcion__icontains=search)
            )
        
        # Paginación
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            enlace = self.get_object()
            enlace.estado = 1
            enlace.save()
            serializer = self.get_serializer(enlace)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al habilitar enlace: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            enlace = self.get_object()
            enlace.estado = 0
            enlace.save()
            serializer = self.get_serializer(enlace)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al deshabilitar enlace: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

class HiloViewSet(viewsets.ModelViewSet):
    queryset = Hilo.objects.all().select_related('cable')
    serializer_class = HiloSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = HiloPagination 

    def get_queryset(self):
        queryset = Hilo.objects.all().select_related('cable')
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')

        if search:
            queryset = queryset.filter(
                Q(num_orden__icontains=search) |
                Q(cable__id__icontains=search)
            )

        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        return queryset

    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            hilo = self.get_object()
            hilo.estado = 1
            hilo.save()
            serializer = self.get_serializer(hilo)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al habilitar hilo: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            hilo = self.get_object()
            hilo.estado = 0
            hilo.save()
            serializer = self.get_serializer(hilo)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al deshabilitar hilo: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

class OdfViewSet(viewsets.ModelViewSet):
    queryset = Odf.objects.all().select_related('cuarto', 'tipo')
    serializer_class = OdfSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = OdfPagination 

    def get_queryset(self):
        queryset = Odf.objects.all().select_related('cuarto', 'tipo')
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        # Búsqueda mejorada en TODOS los campos visibles
        if search:
            queryset = queryset.filter(
                Q(codigo_odf__icontains=search) |
                Q(tipo__descripcion__icontains=search) |
                Q(cuarto__codigo__icontains=search) |
                Q(fabricante__icontains=search) |
                Q(cant_puertos__icontains=search) |
                Q(estado__icontains=search)
            )

        if estado is not None:
            if estado == 'all':
                # No filtrar por estado, mostrar todos
                pass
            else:
                try:
                    estado_val = int(estado)
                    queryset = queryset.filter(estado=estado_val)
                except ValueError:
                    pass

        # También deshabilitar la paginación cuando se piden todos los ODFs
        def list(self, request, *args, **kwargs):
            # Si se solicita estado=all, no paginar
            estado = request.query_params.get('estado', None)
            if estado == 'all':
                self.pagination_class = None
            return super().list(request, *args, **kwargs)

        # ORDENAMIENTO 
        if sort_by:
            # Mapeo de campos del frontend a campos del modelo
            field_mapping = {
                'codigo_odf': 'codigo_odf',
                'codigo_cuarto': 'cuarto__codigo',
                'tipo': 'tipo__descripcion',
                'cant_puertos': 'cant_puertos',
                'fabricante': 'fabricante',
                'estado': 'estado'
            }
            
            sort_fields = sort_by.split(',')
            order_by_fields = []
            
            for field in sort_fields:
                field = field.strip()
                if field.startswith('-'):  # Orden descendente
                    field_name = field[1:]
                    if field_name in field_mapping:
                        order_by_fields.append(f'-{field_mapping[field_name]}')
                else:  # Orden ascendente
                    if field in field_mapping:
                        order_by_fields.append(field_mapping[field])
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            # Orden por defecto si no hay sortBy
            queryset = queryset.order_by('codigo_odf')

        return queryset

    def create(self, request, *args, **kwargs):
        """
        Crear ODF con manejo explícito de errores de validación y duplicados.
        """
        # Estado como número entero
        data = request.data.copy()
        if 'estado' in data:
            # Convertir booleano a entero si es necesario
            if isinstance(data['estado'], bool):
                data['estado'] = 1 if data['estado'] else 0
            elif isinstance(data['estado'], str):
                data['estado'] = 1 if data['estado'].lower() in ['true', '1'] else 0
        
        serializer = self.get_serializer(data=data)
        
        try:
            serializer.is_valid(raise_exception=True)
            self.perform_create(serializer)
            headers = self.get_success_headers(serializer.data)
            return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
        except serializers.ValidationError as e:
            # Asegurar que ValidationError devuelva 400, no 500
            return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)
        except IntegrityError as e:
            # Capturar cualquier IntegrityError que escape del serializer
            error_msg = str(e).lower()
            if 'unique' in error_msg or 'duplicate' in error_msg:
                return Response(
                    {'codigo_odf': ['El código de ODF ya existe.']},
                    status=status.HTTP_400_BAD_REQUEST
                )
            # Otros errores de integridad
            logger.error(f"IntegrityError en create ODF: {str(e)}")
            return Response(
                {'detail': 'Error de integridad en la base de datos.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            # Loggear error inesperado pero no devolver 500 con HTML
            logger.error(f"Error inesperado en create ODF: {str(e)}", exc_info=True)
            return Response(
                {'detail': 'Error interno del servidor.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            odf = self.get_object()
            odf.estado = 1  # 1 para habilitado
            odf.save()
            serializer = self.get_serializer(odf)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al habilitar odf: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            odf = self.get_object()
            odf.estado = 0  # 0 para deshabilitado
            odf.save()
            serializer = self.get_serializer(odf)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al deshabilitar odf: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    def destroy(self, request, *args, **kwargs):
        odf = self.get_object()
        deps = _dependencias_activas(
            conexiones_cable_odf=ConexionCableOdf.objects.filter(
                Q(odf_a_id=odf.id) | Q(odf_b_id=odf.id)
            ).count(),
            segmentos_enlace=SegmentoEnlace.objects.filter(
                Q(odf_b_id=odf.id) |
                Q(puerto_1_odf_a__odf_id=odf.id) |
                Q(puerto_2_odf_a__odf_id=odf.id)
            ).count(),
            puertos_odf=PuertosOdf.objects.filter(odf_id=odf.id).count()
        )

        try:
            with transaction.atomic():
                res = _eliminar_odf_fisico(odf)

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'ODF "{odf.codigo_odf}" eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    **res
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el ODF por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
    @action(detail=False, methods=['get'])
    def disponibles(self, request):
        """Retorna ODF habilitados con disponibilidad según el contexto solicitado."""
        # Deshabilitar paginación para este endpoint
        self.pagination_class = None

        contexto = request.query_params.get('contexto')
        odfs = Odf.objects.filter(estado=1, cant_puertos__gt=0).select_related('cuarto', 'tipo')

        if contexto == 'conexion':
            odfs = [
                odf for odf in odfs
                if odf.puertos_disponibles_conexion() > 0
            ]
        else:
            odfs = [
                odf for odf in odfs
                if odf.puertos_disponibles() > 0
            ]

        serializer = self.get_serializer(odfs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK) 

class TipoOdfViewSet(viewsets.ModelViewSet):
    queryset = TipoOdf.objects.all()
    serializer_class = TipoOdfSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination  # Usar CustomPagination

    def get_queryset(self):
        queryset = TipoOdf.objects.all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        # Filtrado por búsqueda - BUSCAR EN TODOS LOS CAMPOS
        if search:
            queryset = queryset.filter(
                Q(descripcion__icontains=search) |
                Q(estado__icontains=search) |
                Q(id__icontains=search)
            )

        # Filtrado por estado
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        # ORDENAMIENTO - CORREGIDO
        if sort_by:
            # Mapeo de campos del frontend a campos del modelo
            field_mapping = {
                'descripcion': 'descripcion',
                'estado': 'estado',
                'id': 'id',
                '-descripcion': '-descripcion',
                '-estado': '-estado',
                '-id': '-id'
            }
            
            # Procesar múltiples campos de ordenamiento
            sort_fields = sort_by.split(',')
            order_by_fields = []
            
            for field in sort_fields:
                field = field.strip()
                if field in field_mapping:
                    order_by_fields.append(field_mapping[field])
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            # Orden por defecto
            queryset = queryset.order_by('descripcion')

        return queryset

    def create(self, request, *args, **kwargs):
        # Asegurar que los datos tengan estado por defecto
        data = request.data.copy()
        if 'estado' not in data:
            data['estado'] = 1  # Valor por defecto: habilitado
        
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        try:
            tipo_odf = self.get_object()
            tipo_odf.estado = 0
            tipo_odf.save()
            serializer = self.get_serializer(tipo_odf)
            return Response(serializer.data)
        except TipoOdf.DoesNotExist:
            return Response(
                {'error': 'Tipo de ODF no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        try:
            tipo_odf = self.get_object()
            tipo_odf.estado = 1
            tipo_odf.save()
            serializer = self.get_serializer(tipo_odf)
            return Response(serializer.data)
        except TipoOdf.DoesNotExist:
            return Response(
                {'error': 'Tipo de ODF no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    def destroy(self, request, *args, **kwargs):
        tipo_odf = self.get_object()
        deps = _dependencias_activas(
            odfs=Odf.objects.filter(tipo_id=tipo_odf.id).count()
        )

        try:
            with transaction.atomic():
                odfs = list(Odf.objects.filter(tipo_id=tipo_odf.id))
                odfs_eliminados = 0
                conexiones_eliminadas = 0
                puertos_odf_eliminados = 0
                segmentos_afectados = 0

                for odf in odfs:
                    res = _eliminar_odf_fisico(odf)
                    odfs_eliminados += 1
                    conexiones_eliminadas += res.get('conexiones_eliminadas', 0)
                    puertos_odf_eliminados += res.get('puertos_odf_eliminados', 0)
                    segmentos_afectados += res.get('segmentos_afectados', 0)

                tipo_odf.delete()

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Tipo de ODF "{tipo_odf.descripcion}" eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    'odfs_eliminados': odfs_eliminados,
                    'conexiones_eliminadas': conexiones_eliminadas,
                    'puertos_odf_eliminados': puertos_odf_eliminados,
                    'segmentos_afectados': segmentos_afectados
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el tipo de ODF por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    # Sobrescribir list para devolver estructura correcta
    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        
        # Usar paginación
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

class FabricanteOdfViewSet(viewsets.ModelViewSet):
    queryset = FabricanteOdf.objects.all()
    serializer_class = FabricanteOdfSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = FabricanteOdf.objects.all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        if search:
            queryset = queryset.filter(
                Q(descripcion__icontains=search) |
                Q(id__icontains=search)
            )

        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        if sort_by:
            field_mapping = {
                'descripcion': 'descripcion',
                'estado': 'estado',
                '-descripcion': '-descripcion',
                '-estado': '-estado'
            }

            sort_fields = sort_by.split(',')
            order_by_fields = []
            for field in sort_fields:
                field = field.strip()
                if field in field_mapping:
                    order_by_fields.append(field_mapping[field])

            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            queryset = queryset.order_by('descripcion')

        return queryset

    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        try:
            fabricante_odf = self.get_object()
            fabricante_odf.estado = 0
            fabricante_odf.save()
            serializer = self.get_serializer(fabricante_odf)
            return Response(serializer.data)
        except FabricanteOdf.DoesNotExist:
            return Response(
                {'error': 'Fabricante ODF no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        try:
            fabricante_odf = self.get_object()
            fabricante_odf.estado = 1
            fabricante_odf.save()
            serializer = self.get_serializer(fabricante_odf)
            return Response(serializer.data)
        except FabricanteOdf.DoesNotExist:
            return Response(
                {'error': 'Fabricante ODF no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    def destroy(self, request, *args, **kwargs):
        fabricante_odf = self.get_object()
        odfs_afectados = Odf.objects.filter(fabricante=fabricante_odf.descripcion)
        deps = _dependencias_activas(odfs=odfs_afectados.count())

        try:
            with transaction.atomic():
                if deps:
                    odfs_afectados.update(fabricante='')
                fabricante_odf.delete()

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Fabricante ODF "{fabricante_odf.descripcion}" eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el fabricante ODF por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

class ServicioViewSet(viewsets.ModelViewSet):
    queryset = Servicio.objects.all()
    serializer_class = ServicioSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = ServicioPagination 

    def get_queryset(self):
        queryset = Servicio.objects.all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        # Filtrado por búsqueda
        if search:
            queryset = queryset.filter(
                Q(descripcion__icontains=search)
            )

        # Filtrado por estado
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        # ORDENAMIENTO - CORREGIDO
        if sort_by:
            # Mapeo de campos del frontend a campos del modelo
            field_mapping = {
                'descripcion': 'descripcion',
                'estado': 'estado',
                '-descripcion': '-descripcion',
                '-estado': '-estado'
            }
            
            # Procesar el parámetro sortBy que viene como string
            sort_fields = []
            for field in sort_by.split(','):
                field = field.strip()
                if field in field_mapping:
                    sort_fields.append(field_mapping[field])
            
            if sort_fields:
                queryset = queryset.order_by(*sort_fields)
            else:
                # Orden por defecto si no hay campos válidos
                queryset = queryset.order_by('id')
        else:
            # Orden por defecto si no hay sortBy
            queryset = queryset.order_by('id')

        return queryset

    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            servicio = self.get_object()
            servicio.estado = 1
            servicio.save()
            serializer = self.get_serializer(servicio)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al habilitar servicio: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            servicio = self.get_object()
            servicio.estado = 0
            servicio.save()
            serializer = self.get_serializer(servicio)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al deshabilitar servicio: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    def destroy(self, request, *args, **kwargs):
        servicio = self.get_object()
        deps = _dependencias_activas(
            enlaces=Enlace.objects.filter(servicio_id=servicio.id).count()
        )

        try:
            with transaction.atomic():
                enlaces = Enlace.objects.filter(servicio_id=servicio.id)
                enlaces_afectados = 0
                segmentos_afectados = set()
                mensaje = f'Se eliminó el servicio "{servicio.descripcion}". Debe editar o eliminar este segmento.'

                for enlace in enlaces:
                    enlace.servicio_id = None
                    enlace.estado = 0
                    enlace.save(update_fields=['servicio', 'estado'])
                    enlaces_afectados += 1
                    segmentos_afectados |= _marcar_segmentos_por_enlace_en_revision(enlace.id, mensaje)

                servicio.delete()

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Servicio "{servicio.descripcion}" eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    'enlaces_afectados': enlaces_afectados,
                    'segmentos_afectados': len(segmentos_afectados)
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el servicio por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

class ConexionCableOdfViewSet(viewsets.ModelViewSet):
    queryset = ConexionCableOdf.objects.all().select_related('cable', 'odf_a', 'odf_b')
    serializer_class = ConexionCableOdfSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = ConexionCableOdfPagination
    
    search_fields = [
        'cable__codigo',
        'odf_a__codigo_odf', 
        'odf_b__codigo_odf',
        'num_hilo_inicio',
        'num_pto_inicio_a',
        'num_pto_inicio_b'
    ]
    
    ordering_fields = [
        'id',
        'cable__codigo',
        'cant_hilos',
        'num_hilo_inicio',
        'odf_a__codigo_odf',
        'odf_b__codigo_odf',
        'num_pto_inicio_a',
        'num_pto_inicio_b'
    ]
    
    ordering = ['id']

    def get_queryset(self):
        queryset = ConexionCableOdf.objects.select_related('cable', 'odf_a', 'odf_b')
        search = self.request.query_params.get('search')
        odf_a_id = self.request.query_params.get('odf_a_id')
        odf_b_id = self.request.query_params.get('odf_b_id')
        
        # Filtro por odf_a_id
        if odf_a_id:
            queryset = queryset.filter(
                Q(odf_a_id=odf_a_id) | Q(odf_b_id=odf_a_id)
            )
        
        # Filtro por odf_b_id
        if odf_b_id:
            queryset = queryset.filter(
                Q(odf_a_id=odf_b_id) | Q(odf_b_id=odf_b_id)
            )
        
        # Filtro de búsqueda
        if search:
            queryset = queryset.filter(
                Q(cable__codigo__icontains=search) | 
                Q(cable__tipo__tipo__icontains=search) |
                Q(odf_a__codigo_odf__icontains=search) |
                Q(odf_a__tipo__descripcion__icontains=search) |
                Q(odf_a__cuarto__descripcion__icontains=search) |
                Q(odf_b__codigo_odf__icontains=search) |
                Q(odf_b__tipo__descripcion__icontains=search) |
                Q(odf_b__cuarto__descripcion__icontains=search)
            )
        
        # ORDENAMIENTO - CORREGIDO
        sort_by = self.request.query_params.get('sortBy')
        if sort_by:
            field_mapping = {
                'cable': 'cable__codigo',
                'cant_hilos': 'cant_hilos',
                'num_hilo_inicio': 'num_hilo_inicio',
                'odf_a': 'odf_a__codigo_odf',
                'odf_b': 'odf_b__codigo_odf',
                'num_pto_inicio_a': 'num_pto_inicio_a',
                'num_pto_inicio_b': 'num_pto_inicio_b',
                'id': 'id'
            }
            
            sort_fields = []
            for field in sort_by.split(','):
                field = field.strip()
                if field.startswith('-'):
                    field_name = field[1:]
                    if field_name in field_mapping:
                        sort_fields.append(f'-{field_mapping[field_name]}')
                else:
                    if field in field_mapping:
                        sort_fields.append(field_mapping[field])
            
            if sort_fields:
                queryset = queryset.order_by(*sort_fields)
            else:
                queryset = queryset.order_by('id')
        else:
            queryset = queryset.order_by('id')
        
        return queryset

    def destroy(self, request, *args, **kwargs):
        """
        Eliminación física de una conexión cable-ODF.
        No elimina el cable asociado.
        """
        try:
            conexion = self.get_object()
            odf_a_id = conexion.odf_a_id
            odf_b_id = conexion.odf_b_id

            with transaction.atomic():
                segmentos_afectados_ids = _marcar_segmentos_en_revision_por_conexion(odf_a_id, odf_b_id)
                total_afectados = len(segmentos_afectados_ids)

                conexion.delete()

            return Response(
                {
                    'detail': 'Conexión cable ODF eliminada correctamente',
                    'segmentos_afectados': total_afectados
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar la conexión por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as exc:
            return Response(
                {'detail': f'Error inesperado eliminando conexión cable ODF: {str(exc)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'], url_path='por-odfs')
    def conexiones_por_odfs(self, request):
        """Obtener conexiones de cable entre dos ODFs específicos o todas las de un ODF"""
        odf_a_id = request.GET.get('odf_a_id')
        odf_b_id = request.GET.get('odf_b_id')
        
        if not odf_a_id and not odf_b_id:
            return Response(
                {'error': 'Se requiere al menos un ODF'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            if odf_a_id and odf_b_id:
                # Caso: buscar conexión específica entre dos ODFs
                conexiones = ConexionCableOdf.objects.filter(
                    Q(odf_a_id=odf_a_id, odf_b_id=odf_b_id) |
                    Q(odf_a_id=odf_b_id, odf_b_id=odf_a_id)
                ).select_related('cable', 'odf_a', 'odf_b')
            elif odf_a_id:
                # Caso: buscar todas las conexiones de un ODF A
                conexiones = ConexionCableOdf.objects.filter(
                    Q(odf_a_id=odf_a_id) | Q(odf_b_id=odf_a_id)
                ).select_related('cable', 'odf_a', 'odf_b')
            else:
                # Caso: buscar todas las conexiones de un ODF B
                conexiones = ConexionCableOdf.objects.filter(
                    Q(odf_a_id=odf_b_id) | Q(odf_b_id=odf_b_id)
                ).select_related('cable', 'odf_a', 'odf_b')
            
            resultado = []
            for conexion in conexiones:
                if conexion.cable.estado != 1:
                    continue
                    
                # Determinar qué ODF es A y cuál es B en esta conexión
                if conexion.odf_a_id == int(odf_a_id) if odf_a_id else int(odf_b_id):
                    odf_conectado = conexion.odf_b
                else:
                    odf_conectado = conexion.odf_a
                
                resultado.append({
                    'id': conexion.id,
                    'codigo_cable': conexion.cable.codigo,
                    'num_pto_inicio_a': conexion.num_pto_inicio_a,
                    'num_pto_inicio_b': conexion.num_pto_inicio_b,
                    'cant_hilos': conexion.cant_hilos,
                    'odf_a_id': conexion.odf_a_id,
                    'odf_b_id': conexion.odf_b_id,
                    'odf_conectado_id': odf_conectado.id if odf_conectado else None,
                    'descripcion': f"Cable {conexion.cable.codigo} ({conexion.num_pto_inicio_a}-{conexion.num_pto_inicio_a + conexion.cant_hilos - 1} → {conexion.num_pto_inicio_b}-{conexion.num_pto_inicio_b + conexion.cant_hilos - 1})"
                })
            
            return Response(resultado)
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_400_BAD_REQUEST
            )
            
    @action(detail=False, methods=['get'], url_path='por-odf-a')
    def por_odf_a(self, request):
        """
        Endpoint para el requisito 10.1:
        Obtener todos los ODFs que tienen conexión con un ODF A específico
        """
        odf_a_id = request.query_params.get('odf_a_id')
        
        if not odf_a_id:
            return Response(
                {'error': 'Se requiere odf_a_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Buscar todas las conexiones donde este ODF sea A o B
            conexiones = ConexionCableOdf.objects.filter(
                Q(odf_a_id=odf_a_id) | Q(odf_b_id=odf_a_id)
            ).select_related('odf_a', 'odf_b')
            
            # Recopilar los ODFs conectados (excluyendo el ODF A)
            odfs_conectados = []
            for conexion in conexiones:
                # Determinar cuál es el ODF conectado (el que NO es el ODF A)
                if conexion.odf_a_id == int(odf_a_id):
                    odf_conectado = conexion.odf_b
                    es_odf_a_en_conexion = True
                else:
                    odf_conectado = conexion.odf_a
                    es_odf_a_en_conexion = False
                
                # Información de la conexión para el cálculo posterior
                odfs_conectados.append({
                    'id': conexion.id,  # ID de la conexión
                    'odf_conectado_id': odf_conectado.id,
                    'codigo_odf': odf_conectado.codigo_odf,
                    'tipo': odf_conectado.tipo.descripcion if odf_conectado.tipo else 'Sin tipo',
                    'cuarto': odf_conectado.cuarto.codigo if odf_conectado.cuarto else 'Sin cuarto',
                    'puertos_disponibles': odf_conectado.puertos_disponibles() if odf_conectado else 0,
                    'cant_puertos': odf_conectado.cant_puertos if odf_conectado else 0,
                    'estado': odf_conectado.estado,
                    # Información de mapeo de puertos para cálculo
                    'es_odf_a_en_conexion': es_odf_a_en_conexion,
                    'num_pto_inicio_a': conexion.num_pto_inicio_a,
                    'num_pto_inicio_b': conexion.num_pto_inicio_b,
                    'cant_hilos': conexion.cant_hilos
                })
            
            return Response(odfs_conectados)
            
        except Exception as e:
            logger.error(f"Error en por_odf_a: {str(e)}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['get'], url_path='info-completa')
    def info_completa_conexion(self, request, pk=None):
        """Obtener información completa de una conexión específica"""
        try:
            if not pk or pk == 'undefined':
                return Response(
                    {'error': 'ID de conexión no válido'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            conexion = self.get_object()
            
            info = {
                'id': conexion.id,
                'codigo_cable': conexion.cable.codigo,
                'num_pto_inicio_a': conexion.num_pto_inicio_a,
                'num_pto_inicio_b': conexion.num_pto_inicio_b,
                'cant_hilos': conexion.cant_hilos,
                'odf_a': conexion.odf_a.codigo_odf,
                'cuarto_odf_a': conexion.odf_a.cuarto.codigo if conexion.odf_a.cuarto else '',
                'odf_b': conexion.odf_b.codigo_odf,
                'cuarto_odf_b': conexion.odf_b.cuarto.codigo if conexion.odf_b.cuarto else '',
                'odf_a_id': conexion.odf_a_id,
                'odf_b_id': conexion.odf_b_id
            }
            
            return Response(info)
            
        except ConexionCableOdf.DoesNotExist:
            return Response(
                {'error': 'Conexión no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

class SegmentoEnlaceViewSet(viewsets.ModelViewSet):
    queryset = SegmentoEnlace.objects.filter(segmento_eliminado=False).select_related(
        'puerto_1_odf_a__odf__cuarto',
        'puerto_2_odf_a__odf__cuarto',
        'odf_b__cuarto',
        'enlace__servicio'
    )
    serializer_class = SegmentoEnlaceSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination

    def get_queryset(self):
        queryset = SegmentoEnlace.objects.filter(segmento_eliminado=False)
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        odf_a_id = self.request.query_params.get('odf_a_id')
        requiere_revision = self.request.query_params.get('requiere_revision')
        
        # Aplicar select_related para optimizar
        queryset = queryset.select_related(
            'puerto_1_odf_a__odf__cuarto',
            'puerto_2_odf_a__odf__cuarto',
            'odf_b__cuarto',
            'enlace__servicio'
        )
        
        # Filtro por ODF A (para formulario)
        if odf_a_id:
            try:
                odf_a_id_int = int(odf_a_id)
                queryset = queryset.filter(
                    Q(puerto_1_odf_a__odf_id=odf_a_id_int) |
                    Q(puerto_2_odf_a__odf_id=odf_a_id_int)
                )
            except ValueError:
                pass
        
        # Filtro por búsqueda - AMPLIADO para buscar en todos los campos (10.11)
        if search:
            queryset = queryset.filter(
                Q(puerto_1_odf_a__odf__codigo_odf__icontains=search) |
                Q(puerto_2_odf_a__odf__codigo_odf__icontains=search) |
                Q(puerto_1_odf_a__odf__cuarto__codigo__icontains=search) |
                Q(puerto_2_odf_a__odf__cuarto__codigo__icontains=search) |
                Q(odf_b__codigo_odf__icontains=search) |
                Q(odf_b__cuarto__codigo__icontains=search) |
                Q(enlace__codigo_enlace__icontains=search) |
                Q(enlace__servicio__descripcion__icontains=search) |
                Q(fecha_modificacion__icontains=search)
            )

        # Filtro por estado
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        # Filtro por revisión requerida
        if requiere_revision in ['1', 'true', 'True', 'yes', 'on']:
            queryset = queryset.filter(requiere_revision=True)

        # ORDENAMIENTO 
        sort_by = self.request.query_params.get('sortBy')
        if sort_by:
            field_mapping = {
                'cc_a': 'puerto_1_odf_a__odf__cuarto__codigo',
                'odf_a_formatted': 'puerto_1_odf_a__odf__codigo_odf',
                'cc_b': 'odf_b__cuarto__codigo',
                'odf_b_formatted': 'odf_b__codigo_odf',
                'enlace': 'enlace__codigo_enlace',
                'fecha_modificacion': 'fecha_modificacion',
                'estado': 'estado',
                'requiere_revision': 'requiere_revision'
            }
            
            sort_fields = []
            for field in sort_by.split(','):
                field = field.strip()
                if field.startswith('-'):
                    field_name = field[1:]
                    if field_name in field_mapping:
                        sort_fields.append(f'-{field_mapping[field_name]}')
                else:
                    if field in field_mapping:
                        sort_fields.append(field_mapping[field])
            
            if sort_fields:
                queryset = queryset.order_by(*sort_fields)
            else:
                queryset = queryset.order_by('-fecha_modificacion')
        else:
            queryset = queryset.order_by('-fecha_modificacion')

        return queryset

    # MÉTODO PARA OBTENER PUERTOS ODF A FILTRADOS POR CONEXIONES
    @action(detail=False, methods=['get'], url_path='puertos-odf-a-disponibles')
    def puertos_odf_a_disponibles(self, request):
        """
        Endpoint para requisito 10.13:
        Obtener puertos del ODF A que:
        1. Estén en una conexión cable-ODF (con cualquier ODF B)
        2. Estén disponibles (no ocupados por otros segmentos)
        """
        odf_a_id = request.query_params.get('odf_a_id')
        odf_b_id = request.query_params.get('odf_b_id')
        conexion_id = request.query_params.get('conexion_id')
        
        if not odf_a_id:
            return Response(
                {'error': 'Se requiere odf_a_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            odf_a_id_int = int(odf_a_id)
            odf_a = Odf.objects.get(id=odf_a_id_int)
            
            # 1. Obtener TODAS las conexiones cable-ODF que involucren este ODF A
            conexiones = ConexionCableOdf.objects.filter(
                Q(odf_a_id=odf_a_id_int) | Q(odf_b_id=odf_a_id_int)
            ).select_related('cable')
            
            # Si se especifica ODF B, filtrar por conexiones con ese ODF B
            if odf_b_id:
                try:
                    odf_b_id_int = int(odf_b_id)
                    conexiones = conexiones.filter(
                        Q(odf_a_id=odf_b_id_int) | Q(odf_b_id=odf_b_id_int)
                    )
                except ValueError:
                    pass
            
            # Si se especifica conexión específica
            if conexion_id:
                try:
                    conexion_id_int = int(conexion_id)
                    conexiones = conexiones.filter(id=conexion_id_int)
                except ValueError:
                    pass
            
            if not conexiones.exists():
                return Response({
                    'odf_a_id': odf_a_id_int,
                    'odf_a_codigo': odf_a.codigo_odf,
                    'conexiones_encontradas': 0,
                    'puertos_disponibles': []
                })
            
            # 2. Para cada conexión, determinar el rango de puertos en ODF A
            puertos_en_conexion = []
            
            for conexion in conexiones:
                # Determinar si ODF A es el A o B en la conexión
                if conexion.odf_a_id == odf_a_id_int:
                    inicio_puerto = conexion.num_pto_inicio_a
                    es_odf_a_en_conexion = True
                    direccion = "A->B"
                else:
                    inicio_puerto = conexion.num_pto_inicio_b
                    es_odf_a_en_conexion = False
                    direccion = "B->A"
                
                # Calcular rango de puertos (rango completo de la conexión)
                fin_puerto = inicio_puerto + conexion.cant_hilos - 1
                
                # Obtener TODOS los puertos físicos del ODF A en este rango
                puertos_fisicos = PuertosOdf.objects.filter(
                    odf_id=odf_a_id_int,
                    numero_puerto__range=[inicio_puerto, fin_puerto]
                ).order_by('numero_puerto')
                
                for puerto_fisico in puertos_fisicos:
                    # 3. Verificar si el puerto está ocupado por otro segmento
                    segmentos_ocupantes = SegmentoEnlace.objects.filter(
                        segmento_eliminado=False,
                        estado=1
                    ).filter(
                        Q(puerto_1_odf_a_id=puerto_fisico.id) |
                        Q(puerto_2_odf_a_id=puerto_fisico.id)
                    )
                    
                    # Excluir el segmento actual si estamos editando
                    exclude_segmento_id = request.query_params.get('exclude_segmento_id')
                    if exclude_segmento_id:
                        try:
                            exclude_id = int(exclude_segmento_id)
                            segmentos_ocupantes = segmentos_ocupantes.exclude(id=exclude_id)
                        except ValueError:
                            pass
                    
                    esta_ocupado = segmentos_ocupantes.exists()
                    esta_disponible = (not esta_ocupado) and (puerto_fisico.estado == 1)
                    
                    # 4. Determinar el puerto equivalente en el otro extremo
                    puerto_equivalente = None
                    if es_odf_a_en_conexion:
                        # Si ODF A es el A en la conexión, el equivalente en B es:
                        puerto_equivalente = puerto_fisico.numero_puerto + (conexion.num_pto_inicio_b - conexion.num_pto_inicio_a)
                    else:
                        # Si ODF A es el B en la conexión, el equivalente en A es:
                        puerto_equivalente = puerto_fisico.numero_puerto + (conexion.num_pto_inicio_a - conexion.num_pto_inicio_b)
                    
                    # Determinar el ODF del otro extremo
                    if es_odf_a_en_conexion:
                        odf_otro_extremo = conexion.odf_b
                    else:
                        odf_otro_extremo = conexion.odf_a
                    
                    puertos_en_conexion.append({
                        'id': puerto_fisico.id,
                        'numero_puerto': puerto_fisico.numero_puerto,
                        'estado': puerto_fisico.estado,
                        'esta_ocupado': esta_ocupado,
                        'esta_disponible': esta_disponible,
                        'conexion_id': conexion.id,
                        'codigo_cable': conexion.cable.codigo if conexion.cable else None,
                        'es_odf_a_en_conexion': es_odf_a_en_conexion,
                        'direccion': direccion,
                        'rango_inicio': inicio_puerto,
                        'rango_fin': fin_puerto,
                        'puerto_equivalente': puerto_equivalente,
                        'odf_otro_extremo_id': odf_otro_extremo.id if odf_otro_extremo else None,
                        'odf_otro_extremo_codigo': odf_otro_extremo.codigo_odf if odf_otro_extremo else None,
                        'cant_hilos_conexion': conexion.cant_hilos
                    })
            
            # 5. Filtrar solo puertos disponibles (no ocupados y habilitados)
            puertos_disponibles = [
                p for p in puertos_en_conexion 
                if p['esta_disponible']
            ]
            
            # 6. Ordenar por número de puerto
            puertos_disponibles.sort(key=lambda x: x['numero_puerto'])
            
            # 7. Si hay puertos duplicados (mismo puerto en múltiples conexiones), mantener solo uno
            puertos_unicos = {}
            for puerto in puertos_disponibles:
                if puerto['id'] not in puertos_unicos:
                    puertos_unicos[puerto['id']] = puerto
                else:
                    # Si el puerto está en múltiples conexiones, agregar información adicional
                    puerto_existente = puertos_unicos[puerto['id']]
                    if 'conexiones_multiples' not in puerto_existente:
                        puerto_existente['conexiones_multiples'] = []
                    puerto_existente['conexiones_multiples'].append({
                        'conexion_id': puerto['conexion_id'],
                        'codigo_cable': puerto['codigo_cable'],
                        'odf_otro_extremo_codigo': puerto['odf_otro_extremo_codigo']
                    })
            
            puertos_finales = list(puertos_unicos.values())
            
            return Response({
                'odf_a_id': odf_a_id_int,
                'odf_a_codigo': odf_a.codigo_odf,
                'conexiones_encontradas': conexiones.count(),
                'total_puertos_en_conexiones': len(puertos_en_conexion),
                'total_puertos_disponibles': len(puertos_finales),
                'puertos_disponibles': puertos_finales
            })
            
        except Odf.DoesNotExist:
            return Response(
                {'error': 'ODF A no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error en puertos_odf_a_disponibles: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Error interno: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    # MÉTODO PARA VALIDAR PUERTO ESPECÍFICO
    @action(detail=False, methods=['post'], url_path='validar-puerto-odf-a')
    def validar_puerto_odf_a(self, request):
        """
        Validar si un puerto específico del ODF A está disponible
        y pertenece a una conexión cable-ODF con ODF B
        """
        puerto_id = request.data.get('puerto_id')
        odf_a_id = request.data.get('odf_a_id')
        odf_b_id = request.data.get('odf_b_id')
        conexion_id = request.data.get('conexion_id')
        exclude_segmento_id = request.data.get('exclude_segmento_id')
        
        if not puerto_id or not odf_a_id:
            return Response(
                {'error': 'Se requiere puerto_id y odf_a_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            puerto = PuertosOdf.objects.get(id=puerto_id, odf_id=odf_a_id)
            
            # 1. Verificar que el puerto esté en una conexión con ODF B
            conexiones = ConexionCableOdf.objects.filter(
                Q(odf_a_id=odf_a_id) | Q(odf_b_id=odf_a_id)
            )
            
            if odf_b_id:
                conexiones = conexiones.filter(
                    Q(odf_a_id=odf_b_id) | Q(odf_b_id=odf_b_id)
                )
            
            if conexion_id:
                conexiones = conexiones.filter(id=conexion_id)
            
            puerto_en_conexion = False
            conexion_valida = None
            
            for conexion in conexiones:
                # Determinar rango de puertos
                if conexion.odf_a_id == int(odf_a_id):
                    inicio = conexion.num_pto_inicio_a
                    fin = inicio + conexion.cant_hilos - 1
                else:
                    inicio = conexion.num_pto_inicio_b
                    fin = inicio + conexion.cant_hilos - 1
                
                if inicio <= puerto.numero_puerto <= fin:
                    puerto_en_conexion = True
                    conexion_valida = {
                        'id': conexion.id,
                        'codigo_cable': conexion.cable.codigo,
                        'inicio_rango': inicio,
                        'fin_rango': fin
                    }
                    break
            
            if not puerto_en_conexion:
                return Response({
                    'valido': False,
                    'error': 'El puerto no pertenece a ninguna conexión cable-ODF con el ODF B seleccionado',
                    'puerto_id': puerto_id,
                    'numero_puerto': puerto.numero_puerto
                })
            
            # 2. Verificar que el puerto no esté ocupado por otro segmento
            segmentos_ocupantes = SegmentoEnlace.objects.filter(
                segmento_eliminado=False,
                estado=1
            ).filter(
                Q(puerto_1_odf_a_id=puerto_id) |
                Q(puerto_2_odf_a_id=puerto_id)
            )
            
            if exclude_segmento_id:
                segmentos_ocupantes = segmentos_ocupantes.exclude(id=exclude_segmento_id)
            
            esta_ocupado = segmentos_ocupantes.exists()
            
            if esta_ocupado:
                return Response({
                    'valido': False,
                    'error': 'El puerto ya está ocupado por otro segmento de enlace',
                    'puerto_id': puerto_id,
                    'numero_puerto': puerto.numero_puerto,
                    'segmentos_ocupantes': list(segmentos_ocupantes.values_list('id', flat=True))
                })
            
            # 3. Verificar estado del puerto
            if puerto.estado != 1:
                return Response({
                    'valido': False,
                    'error': f'El puerto no está habilitado (estado: {puerto.estado})',
                    'puerto_id': puerto_id,
                    'numero_puerto': puerto.numero_puerto,
                    'estado': puerto.estado
                })
            
            return Response({
                'valido': True,
                'puerto_id': puerto_id,
                'numero_puerto': puerto.numero_puerto,
                'conexion_valida': conexion_valida,
                'esta_disponible': True
            })
            
        except PuertosOdf.DoesNotExist:
            return Response(
                {'error': 'Puerto no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Error en validar_puerto_odf_a: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Error interno: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

    def perform_create(self, serializer):
        # Validar que los puertos ODF A estén en conexión con ODF B
        data = serializer.validated_data
        
        if data.get('puerto_1_odf_a') and data.get('odf_b'):
            puerto = data['puerto_1_odf_a']
            odf_a = puerto.odf
            odf_b = data['odf_b']
            
            # Verificar conexión
            conexion = ConexionCableOdf.objects.filter(
                Q(odf_a=odf_a, odf_b=odf_b) |
                Q(odf_a=odf_b, odf_b=odf_a)
            ).first()
            
            if not conexion:
                raise serializers.ValidationError({
                    'puerto_1_odf_a': 'El puerto seleccionado no pertenece a una conexión con el ODF B'
                })
            
            # Verificar rango
            if conexion.odf_a == odf_a:
                inicio = conexion.num_pto_inicio_a
                fin = inicio + conexion.cant_hilos - 1
            else:
                inicio = conexion.num_pto_inicio_b
                fin = inicio + conexion.cant_hilos - 1
            
            if not (inicio <= puerto.numero_puerto <= fin):
                raise serializers.ValidationError({
                    'puerto_1_odf_a': f'El puerto {puerto.numero_puerto} no está en el rango válido ({inicio}-{fin}) de la conexión'
                })
        
        serializer.save(
            fecha_modificacion=timezone.now(),
            requiere_revision=False,
            motivo_revision=None
        )

    def perform_update(self, serializer):
        # Misma validación que en create
        data = serializer.validated_data
        
        if data.get('puerto_1_odf_a') and data.get('odf_b'):
            puerto = data['puerto_1_odf_a']
            odf_a = puerto.odf
            odf_b = data['odf_b']
            
            # Verificar conexión
            conexion = ConexionCableOdf.objects.filter(
                Q(odf_a=odf_a, odf_b=odf_b) |
                Q(odf_a=odf_b, odf_b=odf_a)
            ).first()
            
            if not conexion:
                raise serializers.ValidationError({
                    'puerto_1_odf_a': 'El puerto seleccionado no pertenece a una conexión con el ODF B'
                })
            
            # Verificar rango
            if conexion.odf_a == odf_a:
                inicio = conexion.num_pto_inicio_a
                fin = inicio + conexion.cant_hilos - 1
            else:
                inicio = conexion.num_pto_inicio_b
                fin = inicio + conexion.cant_hilos - 1
            
            if not (inicio <= puerto.numero_puerto <= fin):
                raise serializers.ValidationError({
                    'puerto_1_odf_a': f'El puerto {puerto.numero_puerto} no está en el rango válido ({inicio}-{fin}) de la conexión'
                })
        
        serializer.save(
            fecha_modificacion=timezone.now(),
            requiere_revision=False,
            motivo_revision=None
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        
        # Liberar los puertos ocupados
        if instance.puerto_1_odf_a:
            instance.puerto_1_odf_a.estado = 1  # 1 = disponible
            instance.puerto_1_odf_a.save()
        
        if instance.puerto_2_odf_a:
            instance.puerto_2_odf_a.estado = 1
            instance.puerto_2_odf_a.save()
        
        return super().destroy(request, *args, **kwargs)

    # También agregar para las acciones enable/disable:
    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            segmento = self.get_object()
            if segmento.requiere_revision:
                return Response(
                    {"detail": "El segmento requiere revisión porque perdió su conexión cable-ODF. Debe editarlo o eliminarlo."},
                    status=status.HTTP_400_BAD_REQUEST
                )
            segmento.estado = 1
            segmento.fecha_modificacion = timezone.now()
            segmento.save()
            
            # Ocupar los puertos
            if segmento.puerto_1_odf_a:
                segmento.puerto_1_odf_a.estado = 2
                segmento.puerto_1_odf_a.save()
            
            if segmento.puerto_2_odf_a:
                segmento.puerto_2_odf_a.estado = 2
                segmento.puerto_2_odf_a.save()
            
            serializer = self.get_serializer(segmento)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al habilitar segmento: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            segmento = self.get_object()
            segmento.estado = 0
            segmento.fecha_modificacion = timezone.now()
            segmento.save()
            
            # Liberar los puertos
            if segmento.puerto_1_odf_a:
                segmento.puerto_1_odf_a.estado = 1
                segmento.puerto_1_odf_a.save()
            
            if segmento.puerto_2_odf_a:
                segmento.puerto_2_odf_a.estado = 1
                segmento.puerto_2_odf_a.save()
            
            serializer = self.get_serializer(segmento)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al deshabilitar segmento: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'], url_path='por-odf-a')
    def por_odf_a(self, request):
        """Obtener segmentos por ODF A"""
        odf_a_id = request.query_params.get('odf_a_id')
        
        if not odf_a_id:
            return Response(
                {'error': 'Se requiere odf_a_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            segmentos = SegmentoEnlace.objects.filter(
                puerto_1_odf_a__odf_id=odf_a_id
            ).select_related(
                'puerto_1_odf_a__odf__cuarto',
                'puerto_2_odf_a__odf__cuarto',
                'odf_b__cuarto',
                'enlace__servicio'
            )
            
            serializer = self.get_serializer(segmentos, many=True)
            return Response(serializer.data)
            
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

class PuertosOdfViewSet(viewsets.ModelViewSet):
    queryset = PuertosOdf.objects.select_related('odf').all()
    serializer_class = PuertosOdfSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = CustomPagination 

    def get_queryset(self):
        queryset = PuertosOdf.objects.select_related('odf')
        
        # FILTRO por odf_id
        odf_id = self.request.query_params.get('odf_id')
        if odf_id:
            try:
                odf_id_int = int(odf_id)
                queryset = queryset.filter(odf_id=odf_id_int)
            except ValueError:
                pass
        
        # FILTRO por estado
        estado = self.request.query_params.get('estado')
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass
        
        # ORDENAR por numero_puerto
        queryset = queryset.order_by('numero_puerto')
        return queryset

    @action(detail=True, methods=['post'], url_path='enable')
    def enable(self, request, pk=None):
        try:
            puerto = self.get_object()
            puerto.estado = 1
            puerto.save()
            serializer = self.get_serializer(puerto)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al habilitar puerto ODF: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'], url_path='disable')
    def disable(self, request, pk=None):
        try:
            puerto = self.get_object()
            puerto.estado = 0
            puerto.save()
            serializer = self.get_serializer(puerto)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Exception as e:
            return Response(
                {"detail": f"Error al deshabilitar puerto ODF: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
            
    @action(detail=False, methods=['get'])
    def por_odf(self, request):
        """Endpoint para obtener puertos por ODF específico"""
        odf_id = request.query_params.get('odf_id')
        
        if not odf_id:
            return Response(
                {'error': 'Se requiere odf_id'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            odf_id_int = int(odf_id)
            puertos = PuertosOdf.objects.filter(odf_id=odf_id_int).order_by('numero_puerto')
            
            # Serializar datos
            data = []
            for puerto in puertos:
                data.append({
                    'id': puerto.id,
                    'numero_puerto': puerto.numero_puerto,
                    'estado': puerto.estado,
                    'odf_id': puerto.odf_id,
                    'odf_codigo': puerto.odf.codigo_odf if puerto.odf else None
                })
            
            return Response(data)
            
        except ValueError:
            return Response(
                {'error': 'odf_id debe ser un número'},
                status=status.HTTP_400_BAD_REQUEST
            )
            
            
class ValidarPuertosOdfBView(APIView):
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        """Validar si los puertos en ODF B están ocupados"""
        odf_b_id = request.data.get('odf_b_id')
        puertos_b = request.data.get('puertos_b', [])
        
        if not odf_b_id or not puertos_b:
            return Response({
                'error': 'Se requiere odf_b_id y puertos_b'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            odf_b = Odf.objects.get(id=odf_b_id)
            
            # Buscar segmentos que usen estos puertos en ODF B
            # Esto requiere un cálculo inverso: encontrar qué puertos en ODF A 
            # corresponden a estos puertos en ODF B a través de conexiones
            
            puertos_ocupados = []
            
            for puerto_b_num in puertos_b:
                # Buscar conexiones que involucren este ODF B
                conexiones = ConexionCableOdf.objects.filter(
                    Q(odf_a=odf_b) | Q(odf_b=odf_b)
                )
                
                for conexion in conexiones:
                    # Determinar el mapeo de puertos
                    if conexion.odf_a_id == odf_b_id:
                        # ODF B es el A en la conexión
                        rango_a_inicio = conexion.num_pto_inicio_a
                        rango_a_fin = conexion.num_pto_inicio_a + conexion.cant_hilos - 1
                        rango_b_inicio = conexion.num_pto_inicio_b
                        
                        # Verificar si el puerto B está en el rango de A
                        if rango_a_inicio <= puerto_b_num <= rango_a_fin:
                            # Calcular puerto equivalente en ODF A (el otro extremo)
                            puerto_a_num = rango_b_inicio + (puerto_b_num - rango_a_inicio)
                            
                            # Verificar si hay segmentos usando ese puerto en ODF A
                            if conexion.odf_b:
                                segmentos = SegmentoEnlace.objects.filter(
                                    Q(puerto_1_odf_a__odf=conexion.odf_b, 
                                      puerto_1_odf_a__numero_puerto=puerto_a_num) |
                                    Q(puerto_2_odf_a__odf=conexion.odf_b,
                                      puerto_2_odf_a__numero_puerto=puerto_a_num)
                                )
                                
                                if segmentos.exists():
                                    puertos_ocupados.append(puerto_b_num)
                    else:
                        # ODF B es el B en la conexión
                        rango_b_inicio = conexion.num_pto_inicio_b
                        rango_b_fin = conexion.num_pto_inicio_b + conexion.cant_hilos - 1
                        
                        # Verificar si el puerto B está en el rango de B
                        if rango_b_inicio <= puerto_b_num <= rango_b_fin:
                            # Este puerto B está dentro del rango de la conexión
                            puertos_ocupados.append(puerto_b_num)
            
            return Response({
                'puertos_ocupados': puertos_ocupados,
                'todos_disponibles': len(puertos_ocupados) == 0
            })
            
        except Odf.DoesNotExist:
            return Response({
                'error': 'ODF B no encontrado'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
            
            
class ModeloActivoViewSet(viewsets.ModelViewSet):
    queryset = ModeloActivo.objects.all()
    serializer_class = ModeloActivoSerializer
    pagination_class = ModeloActivoPagination

    def get_queryset(self):
        queryset = ModeloActivo.objects.all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        # Filtrado por búsqueda
        if search:
            queryset = queryset.filter(
                Q(descripcion__icontains=search) |
                Q(id__icontains=search)
            )

        # Filtrado por estado
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        # ORDENAMIENTO
        if sort_by:
            field_mapping = {
                'descripcion': 'descripcion',
                'estado': 'estado',
                '-descripcion': '-descripcion',
                '-estado': '-estado'
            }
            
            sort_fields = sort_by.split(',')
            order_by_fields = []
            
            for field in sort_fields:
                field = field.strip()
                if field in field_mapping:
                    order_by_fields.append(field_mapping[field])
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            queryset = queryset.order_by('descripcion')

        return queryset
    
    def create(self, request, *args, **kwargs):
        # Asegurar que los datos tengan estado por defecto
        data = request.data.copy()
        if 'estado' not in data:
            data['estado'] = 1
        
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        try:
            modelo_activo = self.get_object()
            modelo_activo.estado = 0
            modelo_activo.save()
            serializer = self.get_serializer(modelo_activo)
            return Response(serializer.data)
        except ModeloActivo.DoesNotExist:
            return Response(
                {'error': 'Modelo de activo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        try:
            modelo_activo = self.get_object()
            modelo_activo.estado = 1
            modelo_activo.save()
            serializer = self.get_serializer(modelo_activo)
            return Response(serializer.data)
        except ModeloActivo.DoesNotExist:
            return Response(
                {'error': 'Modelo de activo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    def destroy(self, request, *args, **kwargs):
        modelo_activo = self.get_object()
        deps = _dependencias_activas(
            activos=Activo.objects.filter(modelo_id=modelo_activo.id).count()
        )

        try:
            with transaction.atomic():
                activos_actualizados = Activo.objects.filter(modelo_id=modelo_activo.id).update(modelo_id=None)
                modelo_activo.delete()

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Modelo de activo "{modelo_activo.descripcion}" eliminado correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    'activos_actualizados': activos_actualizados
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar el modelo de activo por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )

class MarcaActivoViewSet(viewsets.ModelViewSet):
    queryset = MarcaActivo.objects.all()
    serializer_class = MarcaActivoSerializer
    pagination_class = MarcaActivoPagination

    def get_queryset(self):
        queryset = MarcaActivo.objects.all()
        search = self.request.query_params.get('search')
        estado = self.request.query_params.get('estado')
        sort_by = self.request.query_params.get('sortBy')

        # Filtrado por búsqueda
        if search:
            queryset = queryset.filter(
                Q(descripcion__icontains=search) |
                Q(id__icontains=search)
            )

        # Filtrado por estado
        if estado is not None:
            try:
                estado_val = int(estado)
                queryset = queryset.filter(estado=estado_val)
            except ValueError:
                pass

        # ORDENAMIENTO
        if sort_by:
            field_mapping = {
                'descripcion': 'descripcion',
                'estado': 'estado',
                '-descripcion': '-descripcion',
                '-estado': '-estado'
            }
            
            sort_fields = sort_by.split(',')
            order_by_fields = []
            
            for field in sort_fields:
                field = field.strip()
                if field in field_mapping:
                    order_by_fields.append(field_mapping[field])
            
            if order_by_fields:
                queryset = queryset.order_by(*order_by_fields)
        else:
            queryset = queryset.order_by('descripcion')

        return queryset
    
    def create(self, request, *args, **kwargs):
        # Asegurar que los datos tengan estado por defecto
        data = request.data.copy()
        if 'estado' not in data:
            data['estado'] = 1
        
        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)
    
    @action(detail=True, methods=['post'])
    def disable(self, request, pk=None):
        try:
            marca_activo = self.get_object()
            marca_activo.estado = 0
            marca_activo.save()
            serializer = self.get_serializer(marca_activo)
            return Response(serializer.data)
        except MarcaActivo.DoesNotExist:
            return Response(
                {'error': 'Marca de activo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'])
    def enable(self, request, pk=None):
        try:
            marca_activo = self.get_object()
            marca_activo.estado = 1
            marca_activo.save()
            serializer = self.get_serializer(marca_activo)
            return Response(serializer.data)
        except MarcaActivo.DoesNotExist:
            return Response(
                {'error': 'Marca de activo no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    def destroy(self, request, *args, **kwargs):
        marca_activo = self.get_object()
        deps = _dependencias_activas(
            activos=Activo.objects.filter(marca_id=marca_activo.id).count()
        )

        try:
            with transaction.atomic():
                activos_actualizados = Activo.objects.filter(marca_id=marca_activo.id).update(marca_id=None)
                marca_activo.delete()

            return Response(
                {
                    'detail': _detalle_eliminacion_con_dependencias(
                        f'Marca de activo "{marca_activo.descripcion}" eliminada correctamente.',
                        deps
                    ),
                    'dependencias': deps,
                    'activos_actualizados': activos_actualizados
                },
                status=status.HTTP_200_OK
            )
        except IntegrityError as exc:
            return Response(
                {'detail': f'No se pudo eliminar la marca de activo por integridad referencial: {str(exc)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
