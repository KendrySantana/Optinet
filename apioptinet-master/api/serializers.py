from rest_framework import serializers
from django.contrib.auth.hashers import make_password, is_password_usable
import re
from django.db.models import Q 
from django.utils import timezone
from .models import *
from .enlace_path import analizar_camino_enlace


class UsuarioSerializer(serializers.ModelSerializer):
    """
    - Creación SIN password (se obtiene de LDAP después)
    - Campos se obtienen automáticamente de LDAP
    - Password se actualiza en el login
    """
    
    # ========== CAMPOS DE LECTURA (se llenan de LDAP) ==========
    email = serializers.EmailField(read_only=True, allow_blank=True)
    first_name = serializers.CharField(read_only=True, allow_blank=True)
    last_name = serializers.CharField(read_only=True, allow_blank=True)
    
    # Información de organización y roles
    organizacion_nombre = serializers.CharField(
        source='organizacion.nombre', 
        read_only=True,
        default=''
    )
    
    # CAMPO para obtener el ID de la organización
    organizacion_id = serializers.PrimaryKeyRelatedField(
        source='organizacion',
        read_only=True
    )
    
    roles = serializers.SerializerMethodField(read_only=True)
    organizaciones = serializers.SerializerMethodField(read_only=True)
    
    # ========== CAMPOS DE ESCRITURA (solo lo necesario) ==========
    # IMPORTANTE: password NO está en los campos - se maneja aparte
    organizacion_id = serializers.PrimaryKeyRelatedField(
        queryset=Organizacion.objects.all(),
        source='organizacion',
        required=False,
        help_text="ID de la organización principal"
    )
    
    roles_ids = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        many=True,
        write_only=True,
        required=True,
        help_text="Lista de IDs de roles a asignar"
    )
    
    class Meta:
        model = Usuario
        fields = [
            # Información básica (se llena de LDAP)
            'id', 'username', 'email', 'first_name', 'last_name',
            'is_active', 'date_joined', 'is_superuser', 'is_staff',
            
            # Campos de lectura
            'organizacion_nombre', 'organizacion_id', 'roles', 'organizaciones',
            
            # Campos de escritura (solo estos en creación)
            'organizacion_id', 'roles_ids',
        ]
        read_only_fields = ['email', 'first_name', 'last_name', 'date_joined', 'is_superuser', 'is_staff', 'organizacion_nombre']
        extra_kwargs = {
            'username': {
                'required': True,
                'min_length': 3,
                'help_text': 'Nombre de usuario (debe existir en LDAP)'
            },
        }
    
    # ========== MÉTODOS DE LECTURA ==========
    
    def get_roles(self, obj):
        """Obtener lista de nombres de roles del usuario"""
        roles_qs = UserRolOrganizacion.objects.filter(usuario=obj).values_list(
            'rol__name', flat=True
        ).distinct()
        return list(roles_qs)
    
    def get_organizaciones(self, obj):
        """Obtener lista de nombres de organizaciones del usuario"""
        orgs_qs = UserRolOrganizacion.objects.filter(usuario=obj).values_list(
            'organizacion__nombre', flat=True
        ).distinct()
        return list(orgs_qs)
    
    # ========== VALIDACIONES ==========
    
    def validate_username(self, value):
        """Validar que el usuario no exista ya en BD"""
        if self.instance is None:  # Solo en creación
            if Usuario.objects.filter(username=value).exists():
                raise serializers.ValidationError(
                    "El usuario ya existe en el sistema."
                )
        return value
    
    # ========== CREACIÓN (FLUJO ESPECIAL) ==========
    
    def create(self, validated_data):
        """
        Crear usuario ESPECIAL con lógica de superusuario para administradores
        """
        # Extraer datos para relaciones
        roles_ids = validated_data.pop('roles_ids', [])
        organizacion = validated_data.pop('organizacion', None)
        username = validated_data.get('username')
        
        # 1. Buscar usuario en LDAP para obtener datos
        from api.backends import LDAPJWTAuthBackend
        backend = LDAPJWTAuthBackend()
        ldap_info = backend.get_ldap_user_data(username)
        
        # Verificar si hay rol de administrador
        es_administrador = False
        for rol in roles_ids:
            if isinstance(rol, Group) and rol.name == 'administrador':
                es_administrador = True
                break
            elif isinstance(rol, int):
                # Si es ID, verificar el nombre
                try:
                    grupo = Group.objects.get(id=rol)
                    if grupo.name == 'administrador':
                        es_administrador = True
                        break
                except Group.DoesNotExist:
                    pass
        
        # Datos del usuario
        user_data = {
            'username': username,
            'email': '',
            'first_name': '',
            'last_name': '',
            'is_superuser': es_administrador,
            'is_staff': es_administrador,  # Los administradores también son staff
        }
        
        if ldap_info and ldap_info.get('exists'):
            user_data['email'] = ldap_info.get('email', '')
            user_data['first_name'] = ldap_info.get('first_name', '')
            user_data['last_name'] = ldap_info.get('last_name', '')
            user_type = 'ldap'
            message = "Usuario creado exitosamente (datos obtenidos de LDAP)"
        else:
            user_type = 'local'
            message = "Usuario creado pero no encontrado en LDAP - acceso limitado"
        
        # Crear usuario con superusuario si es administrador
        user = Usuario.objects.create(**user_data)
        user.set_unusable_password()
        
        # Asignar organización
        if organizacion:
            user.organizacion = organizacion
        
        user.save()
        
        # Crear asignaciones (UserRolOrganizacion)
        asignaciones_creadas = []
        for rol in roles_ids:
            if organizacion:
                asignacion = UserRolOrganizacion.objects.create(
                    usuario=user,
                    rol=rol,
                    organizacion=organizacion
                )
                asignaciones_creadas.append(asignacion.id)
        
        # Agregar contexto para la respuesta
        self.context['user_type'] = user_type
        self.context['message'] = message
        self.context['asignaciones'] = asignaciones_creadas
        self.context['es_administrador'] = es_administrador
        
        return user
    
    def update(self, instance, validated_data):
        """
        Actualizar usuario incluyendo roles, organización y superusuario
        """
        # Extraer datos para relaciones
        roles_ids = validated_data.pop('roles_ids', None)
        organizacion = validated_data.pop('organizacion', None)
        
        # Actualizar organización si se proporciona
        if organizacion is not None:
            instance.organizacion = organizacion
        
        # Actualizar roles si se proporcionan
        if roles_ids is not None:
            # Verificar si hay rol de administrador
            es_administrador = False
            for rol in roles_ids:
                if isinstance(rol, Group) and rol.name == 'administrador':
                    es_administrador = True
                    break
                elif isinstance(rol, int):
                    try:
                        grupo = Group.objects.get(id=rol)
                        if grupo.name == 'administrador':
                            es_administrador = True
                            break
                    except Group.DoesNotExist:
                        pass
            
            # Actualizar superusuario y staff
            instance.is_superuser = es_administrador
            instance.is_staff = es_administrador
            
            # Eliminar asignaciones existentes
            UserRolOrganizacion.objects.filter(usuario=instance).delete()
            
            # Crear nuevas asignaciones
            org = instance.organizacion or organizacion
            if org:
                for rol in roles_ids:
                    UserRolOrganizacion.objects.create(
                        usuario=instance,
                        rol=rol,
                        organizacion=org
                    )
        
        # Guardar cambios
        instance.save()
        
        return instance
    
    # ========== MÉTODOS AUXILIARES ==========
    
    def _extract_from_ldap(self, ldap_attrs, field_name):
        """Extraer valor de atributos LDAP"""
        if field_name in ldap_attrs and ldap_attrs[field_name]:
            value = ldap_attrs[field_name][0]
            if isinstance(value, bytes):
                return value.decode('utf-8')
            return value
        return ''
    
    # ========== REPRESENTACIÓN PARA FRONTEND ==========
    
    def to_representation(self, instance):
        """Formato especial para el frontend"""
        representation = super().to_representation(instance)
        
        # Verificar si es usuario LDAP (tiene datos) o local
        has_ldap_data = bool(instance.email or instance.first_name or instance.last_name)
        is_ldap_user = has_ldap_data or instance.has_usable_password()
        
        # Obtener el ID de la organización directamente del modelo
        organizacion_id = instance.organizacion.id if instance.organizacion else None
        
        # Estructura que espera el frontend
        formatted = {
            'id': representation['id'],
            'username': representation['username'],
            'email': representation['email'] or '',
            'first_name': representation['first_name'] or '',
            'last_name': representation['last_name'] or '',
            'is_active': representation['is_active'],
            'organizacion': representation['organizacion_nombre'] or '',
            'organizacion_id': organizacion_id,
            'roles': representation['roles'],
            'organizaciones': representation['organizaciones'],
            'user_type': 'ldap' if is_ldap_user else 'local',
            'has_ldap_data': has_ldap_data,
        }
        
        # Agregar mensaje de creación si existe
        if hasattr(self, 'context') and 'message' in self.context:
            formatted['message'] = self.context['message']
        
        return formatted
    
class UsuarioCreateSerializer(serializers.Serializer):
    """
    Serializer ESPECÍFICO para creación de usuarios desde Vue
    Solo acepta los campos que pide el frontend
    """
    username = serializers.CharField(
        required=True,
        min_length=3,
        max_length=150,
        help_text="Nombre de usuario (debe existir en LDAP)"
    )
    
    organizacion_id = serializers.PrimaryKeyRelatedField(
        queryset=Organizacion.objects.all(),
        required=True,
        help_text="ID de la organización"
    )
    
    roles_ids = serializers.PrimaryKeyRelatedField(
        queryset=Group.objects.all(),
        many=True,
        required=True,
        help_text="Lista de IDs de roles"
    )
    
    def validate_username(self, value):
        """Validar que el usuario no exista ya en BD"""
        if Usuario.objects.filter(username=value).exists():
            raise serializers.ValidationError(
                "El usuario ya existe en el sistema."
            )
        return value
    
    def create(self, validated_data):
        """
        Crear usuario usando el UsuarioSerializer completo
        """
        # Usar el UsuarioSerializer para la creación real
        user_serializer = UsuarioSerializer(
            data={
                'username': validated_data['username'],
                'organizacion_id': validated_data['organizacion_id'].id,
                'roles_ids': [r.id for r in validated_data['roles_ids']]
            },
            context=self.context
        )
        
        user_serializer.is_valid(raise_exception=True)
        user = user_serializer.save()
        
        # Pasar el contexto del UsuarioSerializer a la respuesta
        if hasattr(user_serializer, 'context'):
            self.context.update(user_serializer.context)
        
        return user

class RolOrganizacionSerializer(serializers.ModelSerializer):
    rol_name = serializers.CharField(source='rol.name', read_only=True)

    class Meta:
        model = UserRolOrganizacion
        fields = ['rol', 'rol_name', 'organizacion_id']

class RolSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group  # o Rol si usas un modelo Rol
        fields = ['id', 'name']

class OrganizacionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Organizacion
        fields = ['id', 'nombre']

class CuartoSerializer(serializers.ModelSerializer):
    # La ubicación geográfica se asigna exclusivamente desde el SIG
    # (PATCH /api/gis/cuartos/<id>/ubicacion/); nunca desde el CRUD del cuarto.
    latitud = serializers.ReadOnlyField()
    longitud = serializers.ReadOnlyField()

    class Meta:
        model = Cuarto
        fields = '__all__'

class ActivoSerializer(serializers.ModelSerializer):
    # Campos read-only para mostrar información (compatibles con frontend)
    tipo = serializers.CharField(source='tipo.descripcion', read_only=True)
    cuarto = serializers.CharField(source='cuarto.codigo', read_only=True)
    marca_nombre = serializers.CharField(source='marca.descripcion', read_only=True)
    modelo_nombre = serializers.CharField(source='modelo.descripcion', read_only=True)

    # Campos write-only para crear/actualizar
    tipo_id = serializers.PrimaryKeyRelatedField(
        queryset=TipoActivo.objects.all(), 
        source='tipo', 
        write_only=True,
        required=True,
        allow_null=False
    )
    cuarto_id = serializers.PrimaryKeyRelatedField(
        queryset=Cuarto.objects.all(), 
        source='cuarto', 
        write_only=True,
        required=True,
        allow_null=False
    )
    marca_id = serializers.PrimaryKeyRelatedField(
        queryset=MarcaActivo.objects.filter(estado=1),  # Solo marcas habilitadas
        source='marca', 
        write_only=True,
        required=False,
        allow_null=True
    )
    modelo_id = serializers.PrimaryKeyRelatedField(
        queryset=ModeloActivo.objects.filter(estado=1),  # Solo modelos habilitados
        source='modelo', 
        write_only=True,
        required=False,
        allow_null=True
    )

    # Campos extra para el formulario
    tipo_nombre = serializers.CharField(source='tipo.descripcion', read_only=True)
    cuarto_codigo = serializers.CharField(source='cuarto.codigo', read_only=True)

    def validate_codigo(self, value):
        """
        Validar que el código sea único y no esté vacío
        """
        if not value or value.strip() == '':
            raise serializers.ValidationError("El código del activo es requerido")
        
        # Si es creación (no tiene instancia) o si el código cambió
        if self.instance is None:
            # Creación: verificar que no exista
            if Activo.objects.filter(codigo=value).exists():
                raise serializers.ValidationError("El código de activo ya existe.")
        else:
            # Actualización: verificar que no exista en otro registro
            if Activo.objects.filter(codigo=value).exclude(id=self.instance.id).exists():
                raise serializers.ValidationError("El código de activo ya existe.")
        
        return value
    
    def validate(self, data):
        """Validaciones generales"""
        errors = {}
        
        # Validar campos requeridos
        if 'tipo' not in data:
            errors['tipo_id'] = ['El tipo de activo es requerido']
        
        if 'cuarto' not in data:
            errors['cuarto_id'] = ['El cuarto es requerido']
        
        # Validar que marca y modelo sean válidos si se proporcionan
        marca = data.get('marca')
        modelo = data.get('modelo')
        
        if marca and marca.estado != 1:
            errors['marca_id'] = ['La marca seleccionada no está habilitada']
        
        if modelo and modelo.estado != 1:
            errors['modelo_id'] = ['El modelo seleccionado no está habilitado']
        
        if errors:
            raise serializers.ValidationError(errors)
        
        return data
    class Meta:
        model = Activo
        fields = [
            'id', 'codigo', 'descripcion', 
            'tipo', 'tipo_id', 'tipo_nombre',  # Mantener 'tipo' para compatibilidad
            'cuarto', 'cuarto_id', 'cuarto_codigo',
            'marca', 'marca_id', 'marca_nombre',
            'modelo', 'modelo_id', 'modelo_nombre',
            'estado'
        ]

    def to_representation(self, instance):
        """Formatear la respuesta para el frontend"""
        representation = super().to_representation(instance)
        
        # Asegurar que los campos necesarios estén presentes
        if 'tipo_id' not in representation:
            representation['tipo_id'] = instance.tipo_id if instance.tipo else None
        
        if 'cuarto_id' not in representation:
            representation['cuarto_id'] = instance.cuarto_id if instance.cuarto else None
            
        if 'marca_id' not in representation:
             representation['marca_id'] = instance.marca_id if instance.marca else None
             
        if 'modelo_id' not in representation:
            representation['modelo_id'] = instance.modelo_id if instance.modelo else None
        
        return representation

class TipoActivoSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = TipoActivo
        fields = ['id', 'descripcion', 'estado']
    
    def create(self, validated_data):
        # Asegurar que estado tenga un valor por defecto
        if 'estado' not in validated_data:
            validated_data['estado'] = 1  # Valor por defecto: habilitado
        return super().create(validated_data)

class CableSerializer(serializers.ModelSerializer):
    tipo = serializers.CharField(source='tipo.tipo', read_only=True)
    tipo_id = serializers.PrimaryKeyRelatedField(queryset=TipoCable.objects.all(), source='tipo', write_only=False,required=False)
    tipo_nombre = serializers.SerializerMethodField()
    hilos_ocupados = serializers.SerializerMethodField()
    hilos_disponibles = serializers.SerializerMethodField()

    class Meta:
        model = Cable
        fields = ['id', 'codigo', 'tipo', 'tipo_id', 'tipo_nombre', 'cant_hilos', 'hilos_ocupados', 'hilos_disponibles', 'estado']

    def get_tipo_nombre(self, obj):
        return obj.tipo.tipo if obj.tipo else None

    def get_hilos_ocupados(self, obj):
        return obj.hilos_ocupados()

    def get_hilos_disponibles(self, obj):
        return obj.hilos_disponibles()
        
    def validate_codigo(self, value):
        # Verificar si es creación (no tiene instancia) o actualización
        if self.instance is None:
            # Creación: verificar que no exista
            if Cable.objects.filter(codigo=value).exists():
                raise serializers.ValidationError("El código de cable ya existe.")
        else:
            # Actualización: verificar que no exista en otro registro
            if Cable.objects.filter(codigo=value).exclude(id=self.instance.id).exists():
                raise serializers.ValidationError("El código de cable ya existe.")
        return value

class TipoCableSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoCable
        fields = ['id', 'tipo', 'estado']

    def create(self, validated_data):
        # Asegurar que estado tenga un valor por defecto
        if 'estado' not in validated_data:
            validated_data['estado'] = 1  # Valor por defecto: habilitado
        return super().create(validated_data)

class EnlaceSerializer(serializers.ModelSerializer):
    # Campos read-only para mostrar información
    servicio_info = serializers.SerializerMethodField(read_only=True)
    puerto_fo_extremo_a_info = serializers.SerializerMethodField(read_only=True)
    puerto_fo_extremo_b_info = serializers.SerializerMethodField(read_only=True)
    servicio_descripcion = serializers.CharField(source='servicio.descripcion', read_only=True)
    
    # Nueva información de cuartos
    cuarto_a_info = serializers.SerializerMethodField(read_only=True)
    cuarto_b_info = serializers.SerializerMethodField(read_only=True)
    
    # Campos write-only para crear/actualizar
    servicio_id = serializers.PrimaryKeyRelatedField(
        queryset=Servicio.objects.all(),
        source='servicio',
        write_only=True,
        required=False,
        allow_null=True
    )
    puerto_fo_extremo_a_id = serializers.PrimaryKeyRelatedField(
        queryset=PuertoFo.objects.all(),
        source='puerto_fo_extremo_a',
        write_only=True
    )
    puerto_fo_extremo_b_id = serializers.PrimaryKeyRelatedField(
        queryset=PuertoFo.objects.all(),
        source='puerto_fo_extremo_b',
        write_only=True
    )
    # campos para eliminación
    eliminado = serializers.BooleanField(read_only=True)
    fecha_eliminacion = serializers.DateTimeField(read_only=True)
    usuario_eliminacion_info = serializers.SerializerMethodField(read_only=True)
    
    # información sobre segmentos
    tiene_segmentos = serializers.SerializerMethodField(read_only=True)
    total_segmentos = serializers.SerializerMethodField(read_only=True)
    

    class Meta:
        model = Enlace
        fields = [
            'id', 'codigo_enlace', 'servicio',
            'servicio_info', 'servicio_id',
            'puerto_fo_extremo_a_info', 'puerto_fo_extremo_a_id', 'puerto_fo_extremo_a',
            'puerto_fo_extremo_b_info', 'puerto_fo_extremo_b_id', 'puerto_fo_extremo_b',
            'servicio_descripcion',
            'cuarto_a_info', 'cuarto_b_info',
            'estado',
            'eliminado', 'fecha_eliminacion', 'usuario_eliminacion_info', 'tiene_segmentos', 'total_segmentos'
        ]
        
    def get_usuario_eliminacion_info(self, obj):
        if obj.usuario_eliminacion:
            return {
                'id': obj.usuario_eliminacion.id,
                'username': obj.usuario_eliminacion.username,
                'nombre_completo': f"{obj.usuario_eliminacion.first_name} {obj.usuario_eliminacion.last_name}".strip() or obj.usuario_eliminacion.username,
                'email': obj.usuario_eliminacion.email
            }
        return None

    def get_servicio_info(self, obj):
        if obj.servicio:
            return obj.servicio.descripcion
        return None

    def get_puerto_fo_extremo_a_info(self, obj):
        if obj.puerto_fo_extremo_a:
            activo_desc = obj.puerto_fo_extremo_a.activo.descripcion if obj.puerto_fo_extremo_a.activo else ''
            activo_codigo = obj.puerto_fo_extremo_a.activo.codigo if obj.puerto_fo_extremo_a.activo else ''
            cuarto_id = obj.puerto_fo_extremo_a.activo.cuarto_id if obj.puerto_fo_extremo_a.activo else None
            cuarto_codigo = obj.puerto_fo_extremo_a.activo.cuarto.codigo if obj.puerto_fo_extremo_a.activo and obj.puerto_fo_extremo_a.activo.cuarto else ''
            return {
                'num_puerto': obj.puerto_fo_extremo_a.num_puerto,
                'activo_descripcion': activo_desc,
                'activo_codigo': activo_codigo,
                'cuarto_id': cuarto_id,
                'cuarto_codigo': cuarto_codigo
            }
        return None

    def get_puerto_fo_extremo_b_info(self, obj):
        if obj.puerto_fo_extremo_b:
            activo_desc = obj.puerto_fo_extremo_b.activo.descripcion if obj.puerto_fo_extremo_b.activo else ''
            activo_codigo = obj.puerto_fo_extremo_b.activo.codigo if obj.puerto_fo_extremo_b.activo else ''
            cuarto_id = obj.puerto_fo_extremo_b.activo.cuarto_id if obj.puerto_fo_extremo_b.activo else None
            cuarto_codigo = obj.puerto_fo_extremo_b.activo.cuarto.codigo if obj.puerto_fo_extremo_b.activo and obj.puerto_fo_extremo_b.activo.cuarto else ''
            return {
                'num_puerto': obj.puerto_fo_extremo_b.num_puerto,
                'activo_descripcion': activo_desc,
                'activo_codigo': activo_codigo,
                'cuarto_id': cuarto_id,
                'cuarto_codigo': cuarto_codigo
            }
        return None

    def get_cuarto_a_info(self, obj):
        if obj.puerto_fo_extremo_a and obj.puerto_fo_extremo_a.activo and obj.puerto_fo_extremo_a.activo.cuarto:
            return obj.puerto_fo_extremo_a.activo.cuarto.codigo
        return None

    def get_cuarto_b_info(self, obj):
        if obj.puerto_fo_extremo_b and obj.puerto_fo_extremo_b.activo and obj.puerto_fo_extremo_b.activo.cuarto:
            return obj.puerto_fo_extremo_b.activo.cuarto.codigo
        return None
        
    def get_tiene_segmentos(self, obj):
        return SegmentoEnlace.objects.filter(enlace=obj).exists()
    
    def get_total_segmentos(self, obj):
        return SegmentoEnlace.objects.filter(enlace=obj, segmento_eliminado=False).count()

    def get_completitud_enlace(self, obj):
        return analizar_camino_enlace(obj)

    def validate_codigo_enlace(self, value):
        """Validar que el código no exista (excepto si es el mismo registro en edición)"""
        if self.instance:
            if Enlace.objects.filter(codigo_enlace=value, eliminado=False).exclude(id=self.instance.id).exists():
                raise serializers.ValidationError("Ya existe un enlace activo con este código.")
        else:
            if Enlace.objects.filter(codigo_enlace=value, eliminado=False).exists():
                raise serializers.ValidationError("Ya existe un enlace activo con este código.")
        return value

    def validate(self, data):
        instance = self.instance
        puerto_a = data.get("puerto_fo_extremo_a")
        puerto_b = data.get("puerto_fo_extremo_b")

        # En actualizaciones parciales se conservan los extremos actuales.
        if puerto_a is None and instance is not None:
            puerto_a = instance.puerto_fo_extremo_a
        if puerto_b is None and instance is not None:
            puerto_b = instance.puerto_fo_extremo_b

        if puerto_a and puerto_b and puerto_a == puerto_b:
            raise serializers.ValidationError("Los puertos extremo A y B deben ser diferentes.")

        if puerto_a and puerto_b and puerto_a.activo_id and puerto_a.activo_id == puerto_b.activo_id:
            raise serializers.ValidationError(
                "Los puertos extremo A y B no pueden pertenecer al mismo activo."
            )

        for extremo, puerto in (("A", puerto_a), ("B", puerto_b)):
            if not puerto:
                continue

            if puerto.estado == 0:
                raise serializers.ValidationError({
                    f"puerto_fo_extremo_{extremo.lower()}_id": [
                        f"El puerto FO del extremo {extremo} está deshabilitado."
                    ]
                })

            en_uso = Enlace.objects.filter(eliminado=False).filter(
                Q(puerto_fo_extremo_a=puerto) | Q(puerto_fo_extremo_b=puerto)
            )
            if instance is not None and instance.pk:
                en_uso = en_uso.exclude(pk=instance.pk)
            if en_uso.exists():
                raise serializers.ValidationError({
                    f"puerto_fo_extremo_{extremo.lower()}_id": [
                        f"El puerto FO del extremo {extremo} ya está en uso por otro enlace."
                    ]
                })

        return data

    class Meta:
        model = Enlace
        fields = '__all__' 

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        
        puerto_a_info = self.get_puerto_fo_extremo_a_info(instance)
        puerto_b_info = self.get_puerto_fo_extremo_b_info(instance)
        
        # Estructura limpia para el frontend
        completitud = self.get_completitud_enlace(instance)

        formatted = {
            'id': instance.id,
            'codigo_enlace': instance.codigo_enlace,
            'servicio': self.get_servicio_info(instance),
            'servicio_id': instance.servicio_id,
            'puerto_fo_extremo_a': f"Cuarto: {puerto_a_info['cuarto_codigo'] if puerto_a_info else ''} - Activo: {puerto_a_info['activo_codigo'] if puerto_a_info else ''} - Puerto: {puerto_a_info['num_puerto'] if puerto_a_info else ''}" if puerto_a_info else None,
            'puerto_fo_extremo_a_id': instance.puerto_fo_extremo_a_id,
            'puerto_fo_extremo_a_info': puerto_a_info,
            'puerto_fo_extremo_b': f"Cuarto: {puerto_b_info['cuarto_codigo'] if puerto_b_info else ''} - Activo: {puerto_b_info['activo_codigo'] if puerto_b_info else ''} - Puerto: {puerto_b_info['num_puerto'] if puerto_b_info else ''}" if puerto_b_info else None,
            'puerto_fo_extremo_b_id': instance.puerto_fo_extremo_b_id,
            'puerto_fo_extremo_b_info': puerto_b_info,
            'cuarto_a': self.get_cuarto_a_info(instance),
            'cuarto_b': self.get_cuarto_b_info(instance),
            'estado': instance.estado,
            'enlace_incompleto': completitud['incompleto'],
            'motivo_incompleto': completitud['motivo'],
            'total_segmentos': completitud['total_segmentos'],
            'eliminado': instance.eliminado,
            'fecha_eliminacion': instance.fecha_eliminacion,
            'usuario_eliminacion_info': self.get_usuario_eliminacion_info(instance)
        }
        
        return formatted


class HiloSerializer(serializers.ModelSerializer):
    cable = serializers.CharField(source='cable.tipo_id', read_only=True)
    cable_id = serializers.PrimaryKeyRelatedField(
        queryset=Cable.objects.all(), 
        source='cable', 
        write_only=True,
        required=False
    )
    
    class Meta:
        model = Hilo
        fields = ['id', 'num_orden', 'cable', 'cable_id', 'estado']


class OdfSerializer(serializers.ModelSerializer):
    codigo_cuarto = serializers.CharField(source='cuarto.codigo', read_only=True)
    tipo = serializers.CharField(source='tipo.descripcion', read_only=True)
    cuarto_id = serializers.PrimaryKeyRelatedField(queryset=Cuarto.objects.all(), source='cuarto', read_only=False,required=False)
    tipo_id = serializers.PrimaryKeyRelatedField(queryset=TipoOdf.objects.all(), source='tipo', read_only=False,required=False, allow_null=True)
    tipo_nombre = serializers.SerializerMethodField()
    puertos_ocupados = serializers.SerializerMethodField()
    puertos_disponibles = serializers.SerializerMethodField()
    puertos_conectados = serializers.SerializerMethodField()
    puertos_disponibles_conexion = serializers.SerializerMethodField()

    class Meta:
        model = Odf
        fields = ['id', 'codigo_odf', 'tipo', 'tipo_id', 'tipo_nombre', 'codigo_cuarto', 'cuarto_id', 'cant_puertos',
                  'puertos_ocupados', 'puertos_disponibles', 'puertos_conectados',
                  'puertos_disponibles_conexion', 'fabricante', 'estado']

    def get_tipo_nombre(self, obj):
        return obj.tipo.descripcion if obj.tipo else None

    def get_codigo_cuarto(self, obj):
        return obj.cuarto.codigo if obj.cuarto else None

    def get_puertos_ocupados(self, obj):
        return obj.puertos_ocupados()

    def get_puertos_disponibles(self, obj):
        return obj.puertos_disponibles()

    def get_puertos_conectados(self, obj):
        return obj.puertos_conectados()

    def get_puertos_disponibles_conexion(self, obj):
        return obj.puertos_disponibles_conexion()

    def validate_codigo_odf(self, value):
        """
        Validar que el código ODF sea único y no vacío.
        """
        if value is None or str(value).strip() == '':
            raise serializers.ValidationError("El código de ODF es requerido.")

        codigo = str(value).strip()

        if self.instance is None:
            if Odf.objects.filter(codigo_odf=codigo).exists():
                raise serializers.ValidationError("El código de ODF ya existe.")
        else:
            if Odf.objects.filter(codigo_odf=codigo).exclude(id=self.instance.id).exists():
                raise serializers.ValidationError("El código de ODF ya existe.")

        return codigo

    def create(self, validated_data):
        """
        Crear ODF con manejo explícito de IntegrityError por duplicados.
        """
        try:
            return super().create(validated_data)
        except IntegrityError as e:
            # Capturar error de duplicado a nivel de base de datos
            error_msg = str(e).lower()
            if 'unique' in error_msg or 'duplicate' in error_msg or 'duplicado' in error_msg:
                raise serializers.ValidationError({
                    'codigo_odf': ['El código de ODF ya existe.']
                })
            # Si es otro tipo de IntegrityError, relanzar
            raise

    def update(self, instance, validated_data):
        """
        Actualizar ODF con manejo explícito de IntegrityError por duplicados.
        """
        try:
            return super().update(instance, validated_data)
        except IntegrityError as e:
            error_msg = str(e).lower()
            if 'unique' in error_msg or 'duplicate' in error_msg or 'duplicado' in error_msg:
                raise serializers.ValidationError({
                    'codigo_odf': ['El código de ODF ya existe.']
                })
            raise

class TipoOdfSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoOdf
        fields = ['id', 'descripcion', 'estado']

class FabricanteOdfSerializer(serializers.ModelSerializer):
    class Meta:
        model = FabricanteOdf
        fields = ['id', 'descripcion', 'estado']

class ServicioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Servicio
        fields = '__all__'

class PuertoFoSerializer(serializers.ModelSerializer):
    # Campos de lectura para mostrar información
    activo_descripcion = serializers.CharField(source='activo.descripcion', read_only=True)
    activo_codigo = serializers.CharField(source='activo.codigo', read_only=True)
    cuarto_id = serializers.IntegerField(source='activo.cuarto_id', read_only=True)
    cuarto_codigo = serializers.CharField(source='activo.cuarto.codigo', read_only=True)
    tipo_activo = serializers.CharField(source='activo.tipo.descripcion', read_only=True)
    activo_estado = serializers.IntegerField(source='activo.estado', read_only=True)
    
    # Campo para escritura (solo para creación/actualización)
    activo_input = serializers.PrimaryKeyRelatedField(
        queryset=Activo.objects.all(),
        source='activo',
        write_only=True,
        required=True,
        help_text="ID del activo al que pertenece el puerto FO"
    )

    class Meta:
        model = PuertoFo
        fields = [
            'id', 'num_puerto', 'activo', 'activo_input', 
            'activo_descripcion', 'activo_codigo', 'tipo_activo', 
            'cuarto_id', 'cuarto_codigo', 'activo_estado', 'estado'
        ]
        read_only_fields = ['activo', 'activo_descripcion', 'activo_codigo', 'tipo_activo', 'cuarto_id', 'cuarto_codigo', 'activo_estado']
        # IMPORTANTE: Deshabilitar validadores automáticos para evitar conflictos
        validators = []

    def validate(self, data):
        """
        Validación personalizada para verificar que no exista un puerto
        con el mismo número para el mismo activo
        """
        num_puerto = data.get('num_puerto')
        activo = data.get('activo')

        # Un puerto en uso por un enlace no puede deshabilitarse ni moverse a
        # otro activo: el enlace quedaría apuntando a un puerto inconsistente.
        if self.instance is not None:
            en_uso = Enlace.objects.filter(eliminado=False).filter(
                Q(puerto_fo_extremo_a=self.instance) |
                Q(puerto_fo_extremo_b=self.instance)
            ).exists()
            if en_uso:
                if activo is not None and activo.id != self.instance.activo_id:
                    raise serializers.ValidationError({
                        'activo_input': [
                            'No se puede cambiar el activo de un puerto en uso por un enlace.'
                        ]
                    })
                if data.get('estado') == 0:
                    raise serializers.ValidationError({
                        'estado': [
                            'No se puede deshabilitar un puerto en uso por un enlace.'
                        ]
                    })
        
        if num_puerto is not None and activo is not None:
            # Verificar si ya existe un puerto con el mismo número para este activo
            # Excluir la instancia actual si estamos en modo edición
            queryset = PuertoFo.objects.filter(
                num_puerto=num_puerto,
                activo=activo
            )
            
            # Si estamos actualizando (tiene instancia), excluir el registro actual
            if self.instance:
                queryset = queryset.exclude(id=self.instance.id)
            
            if queryset.exists():
                raise serializers.ValidationError({
                    'num_puerto': ['Ya existe un puerto con este número para el activo seleccionado']
                })
        
        return data

    def create(self, validated_data):
        """Crear un nuevo puerto FO con validación de unicidad"""
        try:
            return super().create(validated_data)
        except Exception as e:
            # Capturar errores de unicidad de la base de datos
            if 'UNIQUE constraint' in str(e) or 'duplicate key' in str(e).lower():
                raise serializers.ValidationError({
                    'num_puerto': ['Ya existe un puerto con este número para el activo seleccionado']
                })
            raise e

    def update(self, instance, validated_data):
        """Actualizar un puerto FO existente con validación de unicidad"""
        try:
            return super().update(instance, validated_data)
        except Exception as e:
            # Capturar errores de unicidad de la base de datos
            if 'UNIQUE constraint' in str(e) or 'duplicate key' in str(e).lower():
                raise serializers.ValidationError({
                    'num_puerto': ['Ya existe un puerto con este número para el activo seleccionado']
                })
            raise e

    def to_representation(self, instance):
        """Formatear la respuesta para que sea compatible con el frontend"""
        representation = super().to_representation(instance)
        en_uso = Enlace.objects.filter(
            eliminado=False
        ).filter(
            Q(puerto_fo_extremo_a_id=instance.id) |
            Q(puerto_fo_extremo_b_id=instance.id)
        ).exists()
        
        # Mantener compatibilidad con el frontend
        representation['activo'] = instance.activo.id if instance.activo else None
        representation['activo_descripcion'] = instance.activo.descripcion if instance.activo else ''
        representation['activo_codigo'] = instance.activo.codigo if instance.activo else ''
        representation['estado'] = 2 if en_uso else instance.estado
        
        return representation

class ConexionCableOdfSerializer(serializers.ModelSerializer):
    # Campos read-only para mostrar información
    cable_info = serializers.SerializerMethodField(read_only=True)
    odf_a_info = serializers.SerializerMethodField(read_only=True)
    odf_b_info = serializers.SerializerMethodField(read_only=True)
    # Campos adicionales para mostrar solo códigos
    cable_codigo = serializers.CharField(source='cable.codigo', read_only=True)
    odf_a_codigo = serializers.CharField(source='odf_a.codigo_odf', read_only=True)
    odf_b_codigo = serializers.CharField(source='odf_b.codigo_odf', read_only=True)
    
    # Campos write-only para crear/actualizar
    cable_id = serializers.PrimaryKeyRelatedField(
        queryset=Cable.objects.all(),
        source='cable',
        write_only=True,
        required=False,
        allow_null=True
    )
    odf_a_id = serializers.PrimaryKeyRelatedField(
        queryset=Odf.objects.all(),
        source='odf_a',
        write_only=True,
        required=False,
        allow_null=True
    )
    odf_b_id = serializers.PrimaryKeyRelatedField(
        queryset=Odf.objects.all(),
        source='odf_b',
        write_only=True,
        required=False,
        allow_null=True
    )
    odf_a_obj = OdfSerializer(source='odf_a', read_only=True)
    odf_b_obj = OdfSerializer(source='odf_b', read_only=True)
    # CAMPOS PARA RANGOS
    rango_puertos_a = serializers.SerializerMethodField(read_only=True)
    rango_puertos_b = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ConexionCableOdf
        fields = [
            'id',
            'cable_info', 'cable_id', 'cable_codigo',  
            'odf_a_info', 'odf_a_id', 'odf_a_codigo', 'odf_a_obj',
            'odf_b_info', 'odf_b_id', 'odf_b_codigo', 'odf_b_obj',
            'num_hilo_inicio', 'cant_hilos',
            'num_pto_inicio_a', 'num_pto_inicio_b',
            'rango_puertos_a', 'rango_puertos_b'
        ]

    # -------------------------------
    # VALIDACIONES PERSONALIZADAS
    # -------------------------------
    def validate(self, data):
        odf_a = data.get('odf_a')
        odf_b = data.get('odf_b')
        num_pto_inicio_a = data.get('num_pto_inicio_a')
        num_pto_inicio_b = data.get('num_pto_inicio_b')
        cant_hilos = data.get('cant_hilos')

        # --- Validar que el puerto/rango A exista físicamente dentro del ODF ---
        if odf_a and num_pto_inicio_a:
            if num_pto_inicio_a > odf_a.cant_puertos:
                raise serializers.ValidationError({
                    'num_pto_inicio_a': f"El puerto de inicio A ({num_pto_inicio_a}) excede el número total de puertos ({odf_a.cant_puertos}) del ODF A ({odf_a.codigo_odf})."
                })
            if cant_hilos:
                fin_a = num_pto_inicio_a + cant_hilos - 1
                if fin_a > odf_a.cant_puertos:
                    raise serializers.ValidationError({
                        'cant_hilos': f"El rango A ({num_pto_inicio_a}-{fin_a}) excede el número total de puertos ({odf_a.cant_puertos}) del ODF A ({odf_a.codigo_odf})."
                    })

        # --- Validar que el puerto/rango B exista físicamente dentro del ODF ---
        if odf_b and num_pto_inicio_b:
            if num_pto_inicio_b > odf_b.cant_puertos:
                raise serializers.ValidationError({
                    'num_pto_inicio_b': f"El puerto de inicio B ({num_pto_inicio_b}) excede el número total de puertos ({odf_b.cant_puertos}) del ODF B ({odf_b.codigo_odf})."
                })
            if cant_hilos:
                fin_b = num_pto_inicio_b + cant_hilos - 1
                if fin_b > odf_b.cant_puertos:
                    raise serializers.ValidationError({
                        'cant_hilos': f"El rango B ({num_pto_inicio_b}-{fin_b}) excede el número total de puertos ({odf_b.cant_puertos}) del ODF B ({odf_b.codigo_odf})."
                    })

        return data

    # -------------------------------
    #  MÉTODOS AUXILIARES
    # -------------------------------
    
    def get_rango_puertos_a(self, obj):
        if obj.num_pto_inicio_a and obj.cant_hilos:
            inicio = obj.num_pto_inicio_a
            fin = inicio + obj.cant_hilos - 1
            return f"{inicio} - {fin}"
        return f"{obj.num_pto_inicio_a}" if obj.num_pto_inicio_a else None
      
    def get_rango_puertos_b(self, obj):
        if obj.num_pto_inicio_b and obj.cant_hilos:
            inicio = obj.num_pto_inicio_b
            fin = inicio + obj.cant_hilos - 1
            return f"{inicio} - {fin}"
        return f"{obj.num_pto_inicio_b}" if obj.num_pto_inicio_b else None
    
    def get_cable_info(self, obj):
        if obj.cable:
            tipo = obj.cable.tipo.tipo if obj.cable.tipo else 'Sin tipo'
            return f"Cable {obj.cable.codigo} - {tipo}"
        return None

    def get_odf_a_info(self, obj):
        if obj.odf_a:
            tipo_odf = obj.odf_a.tipo.descripcion if obj.odf_a.tipo else 'Sin tipo'
            cuarto = obj.odf_a.cuarto.codigo if obj.odf_a.cuarto else 'Sin cuarto'
            return f"ODF {obj.odf_a.codigo_odf} - {tipo_odf} ({cuarto})"
        return None

    def get_odf_b_info(self, obj):
        if obj.odf_b:
            tipo_odf = obj.odf_b.tipo.descripcion if obj.odf_b.tipo else 'Sin tipo'
            cuarto = obj.odf_b.cuarto.codigo if obj.odf_b.cuarto else 'Sin cuarto'
            return f"ODF {obj.odf_b.codigo_odf} - {tipo_odf} ({cuarto})"
        return None

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        
        # Estructura limpia para el frontend
        return {
            'id': instance.id,
            'cable': self.get_cable_info(instance),
            'cable_codigo': instance.cable.codigo if instance.cable else None, 
            'cable_id': instance.cable.id if instance.cable else None,
            'odf_a': self.get_odf_a_info(instance),
            'odf_a_codigo': instance.odf_a.codigo_odf if instance.odf_a else None,
            'odf_a_codigo_completo': instance.odf_a.codigo_odf if instance.odf_a else None,
            'odf_a_id': instance.odf_a.id if instance.odf_a else None,
            'odf_a_obj': {  # Objeto completo del ODF A
                'id': instance.odf_a.id if instance.odf_a else None,
                'codigo_odf': instance.odf_a.codigo_odf if instance.odf_a else None,
                'tipo_nombre': instance.odf_a.tipo.descripcion if instance.odf_a and instance.odf_a.tipo else 'Sin tipo',
                'codigo_cuarto': instance.odf_a.cuarto.codigo if instance.odf_a and instance.odf_a.cuarto else 'Sin cuarto',
                'puertos_disponibles': instance.odf_a.puertos_disponibles() if instance.odf_a else 0,
                'cant_puertos': instance.odf_a.cant_puertos if instance.odf_a else 0,
                'estado': instance.odf_a.estado if instance.odf_a else 0
            } if instance.odf_a else None,
            'odf_b': self.get_odf_b_info(instance),
            'odf_b_codigo': instance.odf_b.codigo_odf if instance.odf_b else None,
            'odf_b_codigo_completo': instance.odf_b.codigo_odf if instance.odf_b else None,
            'odf_b_id': instance.odf_b.id if instance.odf_b else None,
            'odf_b_obj': {  # Objeto completo del ODF B
                'id': instance.odf_b.id if instance.odf_b else None,
                'codigo_odf': instance.odf_b.codigo_odf if instance.odf_b else None,
                'tipo_nombre': instance.odf_b.tipo.descripcion if instance.odf_b and instance.odf_b.tipo else 'Sin tipo',
                'codigo_cuarto': instance.odf_b.cuarto.codigo if instance.odf_b and instance.odf_b.cuarto else 'Sin cuarto',
                'puertos_disponibles': instance.odf_b.puertos_disponibles() if instance.odf_b else 0,
                'cant_puertos': instance.odf_b.cant_puertos if instance.odf_b else 0,
                'estado': instance.odf_b.estado if instance.odf_b else 0
            } if instance.odf_b else None,
            'num_hilo_inicio': instance.num_hilo_inicio,
            'cant_hilos': instance.cant_hilos,
            'num_pto_inicio_a': instance.num_pto_inicio_a,
            'num_pto_inicio_b': instance.num_pto_inicio_b,
            'rango_puertos_a': self.get_rango_puertos_a(instance),
            'rango_puertos_b': self.get_rango_puertos_b(instance),  
        }


class SegmentoEnlaceSerializer(serializers.ModelSerializer):
    # Campos read-only para mostrar información
    puerto_1_odf_a_info = serializers.SerializerMethodField(read_only=True)
    puerto_2_odf_a_info = serializers.SerializerMethodField(read_only=True)
    odf_b_info = serializers.SerializerMethodField(read_only=True)
    enlace_info = serializers.SerializerMethodField(read_only=True)
    
    # NUEVOS CAMPOS PARA LOS REQUISITOS
    cc_a = serializers.SerializerMethodField(read_only=True)  # Cuarto comunicación ODF A
    cc_b = serializers.SerializerMethodField(read_only=True)  # Cuarto comunicación ODF B
    odf_a_formatted = serializers.SerializerMethodField(read_only=True)  # Formato "Puerto 1,2 - ODF X"
    odf_b_formatted = serializers.SerializerMethodField(read_only=True)  # Formato "Puerto 1,2 - ODF X"
    
    segmento_eliminado = serializers.BooleanField(read_only=True)
    fecha_eliminacion = serializers.DateTimeField(read_only=True)
    requiere_revision = serializers.BooleanField(read_only=True)
    motivo_revision = serializers.CharField(read_only=True)
    
    usuario_eliminacion_info = serializers.SerializerMethodField(read_only=True)
    
    # Campos write-only para crear/actualizar
    puerto_1_odf_a_id = serializers.PrimaryKeyRelatedField(
        queryset=PuertosOdf.objects.all(),
        source='puerto_1_odf_a',
        write_only=True
    )
    puerto_2_odf_a_id = serializers.PrimaryKeyRelatedField(
        queryset=PuertosOdf.objects.all(),
        source='puerto_2_odf_a',
        write_only=True,
        required=False,
        allow_null=True
    )
    odf_b_id = serializers.PrimaryKeyRelatedField(
        queryset=Odf.objects.all(),
        source='odf_b',
        write_only=True
    )
    enlace_id = serializers.PrimaryKeyRelatedField(
        queryset=Enlace.objects.all(),
        source='enlace',
        write_only=True,
        required=False,
        allow_null=True
    )
    
    def get_usuario_eliminacion_info(self, obj):
        """Obtener información del usuario que eliminó el segmento"""
        if obj.usuario_segmento_eliminacion:
            return {
                'id': obj.usuario_segmento_eliminacion.id,
                'username': obj.usuario_segmento_eliminacion.username,
                'nombre_completo': f"{obj.usuario_segmento_eliminacion.first_name} {obj.usuario_segmento_eliminacion.last_name}".strip() or obj.usuario_segmento_eliminacion.username
            }
        return None

    class Meta:
        model = SegmentoEnlace
        fields = [
            'id', 
            'puerto_1_odf_a_info', 'puerto_1_odf_a_id', 
            'puerto_2_odf_a_info', 'puerto_2_odf_a_id',
            'odf_b_info', 'odf_b_id',
            'enlace_info', 'enlace_id', 
            'fecha_modificacion', 'estado',
            'cc_a', 'cc_b', 'odf_a_formatted', 'odf_b_formatted', 
            'segmento_eliminado', 'fecha_eliminacion', 'usuario_eliminacion_info',
            'requiere_revision', 'motivo_revision'
        ]
        read_only_fields = ('fecha_modificacion', 'segmento_eliminado', 'fecha_eliminacion', 'requiere_revision', 'motivo_revision')

    def get_usuario_eliminacion_info(self, obj):
        """Obtener información del usuario que eliminó el segmento"""
        if obj.usuario_segmento_eliminacion:
            return {
                'id': obj.usuario_segmento_eliminacion.id,
                'username': obj.usuario_segmento_eliminacion.username,
                'nombre_completo': f"{obj.usuario_segmento_eliminacion.first_name} {obj.usuario_segmento_eliminacion.last_name}".strip() or obj.usuario_segmento_eliminacion.username,
                'email': obj.usuario_segmento_eliminacion.email
            }
        return None

    def get_puerto_1_odf_a_info(self, obj):
        if obj.puerto_1_odf_a:
            odf = obj.puerto_1_odf_a.odf
            return f"Puerto {obj.puerto_1_odf_a.numero_puerto} - ODF {odf.codigo_odf if odf else 'N/A'}"
        return None

    def get_puerto_2_odf_a_info(self, obj):
        if obj.puerto_2_odf_a:
            odf = obj.puerto_2_odf_a.odf
            return f"Puerto {obj.puerto_2_odf_a.numero_puerto} - ODF {odf.codigo_odf if odf else 'N/A'}"
        return None

    def get_odf_b_info(self, obj):
        if obj.odf_b:
            tipo_odf = obj.odf_b.tipo.descripcion if obj.odf_b.tipo else 'Sin tipo'
            cuarto = obj.odf_b.cuarto.codigo if obj.odf_b.cuarto else 'Sin cuarto'
            return f"ODF {obj.odf_b.codigo_odf} - {tipo_odf} ({cuarto})"
        return None

    def get_enlace_info(self, obj):
        if obj.enlace:
            return f"Enlace {obj.enlace.codigo_enlace} - {obj.enlace.servicio.descripcion if obj.enlace.servicio else 'Sin servicio'}"
        return None

    # NUEVOS MÉTODOS PARA LOS REQUISITOS
    def get_cc_a(self, obj):
        """Obtener cuarto de comunicaciones del ODF A"""
        if obj.puerto_1_odf_a and obj.puerto_1_odf_a.odf and obj.puerto_1_odf_a.odf.cuarto:
            return obj.puerto_1_odf_a.odf.cuarto.codigo
        return None

    def get_cc_b(self, obj):
        """Obtener cuarto de comunicaciones del ODF B"""
        if obj.odf_b and obj.odf_b.cuarto:
            return obj.odf_b.cuarto.codigo
        return None

    def get_odf_a_formatted(self, obj):
        """Formato: 'Puerto 1,2 - ODF OF-T62-1'"""
        puertos = []
        if obj.puerto_1_odf_a:
            puertos.append(str(obj.puerto_1_odf_a.numero_puerto))
        if obj.puerto_2_odf_a:
            puertos.append(str(obj.puerto_2_odf_a.numero_puerto))
        
        odf_codigo = obj.puerto_1_odf_a.odf.codigo_odf if obj.puerto_1_odf_a and obj.puerto_1_odf_a.odf else 'N/A'
        
        if puertos:
            return f"Puerto {','.join(puertos)} - ODF {odf_codigo}"
        return f"ODF {odf_codigo}"

    def get_odf_b_formatted(self, obj):
        """Formato: 'Puerto 1,2 - ODF OF-T62-1' (para ODF B)"""
        # Necesitamos calcular los puertos equivalentes en ODF B
        puertos_b = []
        
        # Calcular puertos B basados en la conexión de cable
        if obj.puerto_1_odf_a and obj.odf_b:
            # Buscar la conexión de cable entre los ODFs
            # Usar self.Meta.model para evitar problemas de importación circular
            from .models import ConexionCableOdf  # ← IMPORTAR DENTRO DEL MÉTODO
            
            conexion = ConexionCableOdf.objects.filter(
                Q(odf_a=obj.puerto_1_odf_a.odf, odf_b=obj.odf_b) |
                Q(odf_a=obj.odf_b, odf_b=obj.puerto_1_odf_a.odf)
            ).first()
            
            if conexion:
                # Calcular puerto B1
                if conexion.odf_a_id == obj.puerto_1_odf_a.odf_id:
                    puerto_b1 = obj.puerto_1_odf_a.numero_puerto + (conexion.num_pto_inicio_b - conexion.num_pto_inicio_a)
                else:
                    puerto_b1 = obj.puerto_1_odf_a.numero_puerto + (conexion.num_pto_inicio_a - conexion.num_pto_inicio_b)
                puertos_b.append(str(puerto_b1))
                
                # Calcular puerto B2 si existe
                if obj.puerto_2_odf_a:
                    if conexion.odf_a_id == obj.puerto_2_odf_a.odf_id:
                        puerto_b2 = obj.puerto_2_odf_a.numero_puerto + (conexion.num_pto_inicio_b - conexion.num_pto_inicio_a)
                    else:
                        puerto_b2 = obj.puerto_2_odf_a.numero_puerto + (conexion.num_pto_inicio_a - conexion.num_pto_inicio_b)
                    puertos_b.append(str(puerto_b2))
        
        odf_codigo = obj.odf_b.codigo_odf if obj.odf_b else 'N/A'
        
        if puertos_b:
            return f"Puerto {','.join(puertos_b)} - ODF {odf_codigo}"
        return f"ODF {odf_codigo}"

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        
        # Estructura limpia para el frontend
        formatted = {
            'id': instance.id,
            'puerto_1_odf_a': self.get_puerto_1_odf_a_info(instance),
            'puerto_1_odf_a_id': instance.puerto_1_odf_a_id,
            'puerto_2_odf_a': self.get_puerto_2_odf_a_info(instance),
            'puerto_2_odf_a_id': instance.puerto_2_odf_a_id,
            'odf_b': self.get_odf_b_info(instance),
            'odf_b_id': instance.odf_b_id,
            'enlace': self.get_enlace_info(instance),
            'enlace_id': instance.enlace_id,
            'fecha_modificacion': instance.fecha_modificacion,
            'estado': instance.estado,
            # NUEVOS CAMPOS
            'cc_a': self.get_cc_a(instance),
            'cc_b': self.get_cc_b(instance),
            'odf_a_formatted': self.get_odf_a_formatted(instance),
            'odf_b_formatted': self.get_odf_b_formatted(instance),
            # CAMPOS DE ELIMINACIÓN
            'segmento_eliminado': instance.segmento_eliminado,
            'fecha_eliminacion': instance.fecha_eliminacion,
            'usuario_eliminacion_info': self.get_usuario_eliminacion_info(instance),
            # CAMPOS DE REVISIÓN
            'requiere_revision': instance.requiere_revision,
            'motivo_revision': instance.motivo_revision
        }
        
        return formatted

    def _marcar_puertos_odf_b_ocupados(self, segmento):
        """
        Dado un segmento recién creado o actualizado, calcular
        los puertos en ODF B correspondientes y marcarlos como ocupados (estado=2).
        """
        try:
            if not segmento.odf_b_id or not segmento.puerto_1_odf_a:
                return

            # Buscar la conexión entre el ODF del puerto A y el ODF B del segmento
            odf_a_obj = segmento.puerto_1_odf_a.odf
            odf_b_obj = segmento.odf_b

            conexion = ConexionCableOdf.objects.filter(
                Q(odf_a=odf_a_obj, odf_b=odf_b_obj) |
                Q(odf_a=odf_b_obj, odf_b=odf_a_obj)
            ).first()

            if not conexion:
                return

            puertos_b_nums = []

            # Calcular puerto B equivalente para el puerto_1_odf_a
            if conexion.odf_a_id == odf_a_obj.id:
                puerto_b1 = segmento.puerto_1_odf_a.numero_puerto + (conexion.num_pto_inicio_b - conexion.num_pto_inicio_a)
            else:
                puerto_b1 = segmento.puerto_1_odf_a.numero_puerto + (conexion.num_pto_inicio_a - conexion.num_pto_inicio_b)
            puertos_b_nums.append(puerto_b1)

            # Si existe segundo puerto A, calcular su pareja en B
            if segmento.puerto_2_odf_a:
                if conexion.odf_a_id == segmento.puerto_2_odf_a.odf_id:
                    puerto_b2 = segmento.puerto_2_odf_a.numero_puerto + (conexion.num_pto_inicio_b - conexion.num_pto_inicio_a)
                else:
                    puerto_b2 = segmento.puerto_2_odf_a.numero_puerto + (conexion.num_pto_inicio_a - conexion.num_pto_inicio_b)
                puertos_b_nums.append(puerto_b2)

            # Marcar los puertos correspondientes en PuertosOdf
            qs = PuertosOdf.objects.filter(odf_id=segmento.odf_b_id, numero_puerto__in=puertos_b_nums)
            for p in qs:
                p.estado = 2  # ocupado
                p.save()
        except Exception:
            # No detener la creación por este error; loggear en producción si lo deseas
            pass


    def _liberar_puertos_odf_b_de_segmento(self, segmento, puertos_b_numeros_antiguos):
        """
        Liberar puertos de ODF B (estado=1) que estaban ocupados por un segmento anterior.
        `puertos_b_numeros_antiguos` debe ser lista de números de puerto (int).
        """
        try:
            if not segmento.odf_b_id or not puertos_b_numeros_antiguos:
                return
            qs = PuertosOdf.objects.filter(odf_id=segmento.odf_b_id, numero_puerto__in=puertos_b_numeros_antiguos)
            for p in qs:
                p.estado = 1
                p.save()
        except Exception:
            pass


    def create(self, validated_data):
        # Actualizar la fecha de modificación
        validated_data['fecha_modificacion'] = timezone.now()
        
        # Crear el segmento
        segmento = super().create(validated_data)
        
        # Ocupar puertos A (ya estaba implementado)
        if segmento.puerto_1_odf_a:
            segmento.puerto_1_odf_a.estado = 2  # 2 = ocupado
            segmento.puerto_1_odf_a.save()
        
        if segmento.puerto_2_odf_a:
            segmento.puerto_2_odf_a.estado = 2
            segmento.puerto_2_odf_a.save()

        # Ocupar también los puertos correspondientes en ODF B
        self._marcar_puertos_odf_b_ocupados(segmento)
        
        return segmento


    def update(self, instance, validated_data):
        # Guardar puertos y ODF B actuales para liberar después si cambian
        puerto1_anterior = instance.puerto_1_odf_a
        puerto2_anterior = instance.puerto_2_odf_a
        odf_b_anterior = instance.odf_b

        # Si existe, calcular puertos B antiguos para liberarlos luego
        puertos_b_antiguos = []
        try:
            if odf_b_anterior and puerto1_anterior:
                conexion_old = ConexionCableOdf.objects.filter(
                    Q(odf_a=puerto1_anterior.odf, odf_b=odf_b_anterior) |
                    Q(odf_a=odf_b_anterior, odf_b=puerto1_anterior.odf)
                ).first()
                if conexion_old:
                    if conexion_old.odf_a_id == puerto1_anterior.odf_id:
                        puertob1_old = puerto1_anterior.numero_puerto + (conexion_old.num_pto_inicio_b - conexion_old.num_pto_inicio_a)
                    else:
                        puertob1_old = puerto1_anterior.numero_puerto + (conexion_old.num_pto_inicio_a - conexion_old.num_pto_inicio_b)
                    puertos_b_antiguos.append(puertob1_old)
                    if puerto2_anterior:
                        if conexion_old.odf_a_id == puerto2_anterior.odf_id:
                            puertob2_old = puerto2_anterior.numero_puerto + (conexion_old.num_pto_inicio_b - conexion_old.num_pto_inicio_a)
                        else:
                            puertob2_old = puerto2_anterior.numero_puerto + (conexion_old.num_pto_inicio_a - conexion_old.num_pto_inicio_b)
                        puertos_b_antiguos.append(puertob2_old)
        except Exception:
            puertos_b_antiguos = []

        # Actualizar la fecha de modificación
        validated_data['fecha_modificacion'] = timezone.now()
        
        # Actualizar el segmento
        segmento = super().update(instance, validated_data)
        
        # Liberar puertos A anteriores si han cambiado
        if puerto1_anterior and puerto1_anterior != segmento.puerto_1_odf_a:
            puerto1_anterior.estado = 1  # 1 = disponible
            puerto1_anterior.save()
        
        if puerto2_anterior and puerto2_anterior != segmento.puerto_2_odf_a:
            puerto2_anterior.estado = 1
            puerto2_anterior.save()
        
        # Ocupar los nuevos puertos A
        if segmento.puerto_1_odf_a:
            segmento.puerto_1_odf_a.estado = 2
            segmento.puerto_1_odf_a.save()
        
        if segmento.puerto_2_odf_a:
            segmento.puerto_2_odf_a.estado = 2
            segmento.puerto_2_odf_a.save()

        # Liberar puertos B antiguos (si existían)
        if puertos_b_antiguos:
            try:
                self._liberar_puertos_odf_b_de_segmento(segmento, puertos_b_antiguos)
            except Exception:
                pass

        # Marcar los puertos B nuevos como ocupados
        self._marcar_puertos_odf_b_ocupados(segmento)
        
        return segmento

class PuertosOdfSerializer(serializers.ModelSerializer):
    odf_codigo = serializers.CharField(source='odf.codigo_odf', read_only=True)
    
    class Meta:
        model = PuertosOdf
        fields = ['id', 'numero_puerto', 'estado', 'odf_id', 'odf_codigo']
        
        
class ModeloActivoSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModeloActivo
        fields = ['id', 'descripcion', 'estado']
    
    def create(self, validated_data):
        # Asegurar que estado tenga un valor por defecto
        if 'estado' not in validated_data:
            validated_data['estado'] = 1
        return super().create(validated_data)

class MarcaActivoSerializer(serializers.ModelSerializer):
    class Meta:
        model = MarcaActivo
        fields = ['id', 'descripcion', 'estado']
    
    def create(self, validated_data):
        # Asegurar que estado tenga un valor por defecto
        if 'estado' not in validated_data:
            validated_data['estado'] = 1
        return super().create(validated_data)
