# This is an auto-generated Django model module.
# You'll have to do the following manually to clean this up:
#   * Rearrange models' order
#   * Make sure each model has one field with primary_key=True
#   * Make sure each ForeignKey and OneToOneField has `on_delete` set to the desired behavior
#   * Remove `managed = True` lines if you wish to allow Django to create, modify, and delete the table
# Feel free to rename the models, but don't rename db_table values or field names.
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager, Group, Permission
from django.utils import timezone

# === USUARIO PERSONALIZADO ===
class UsuarioManager(BaseUserManager):
    def create_user(self, username, email=None, password=None, **extra_fields):
        if not username:
            raise ValueError('El usuario debe tener un nombre de usuario')
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(username, email, password, **extra_fields)

class Usuario(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(blank=True, null=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    organizacion = models.ForeignKey('Organizacion', on_delete=models.SET_NULL, null=True, blank=True)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

    objects = UsuarioManager()

    def __str__(self):
        return self.username

# === ORGANIZACIONES Y ROLES ===
class Organizacion(models.Model):
    nombre = models.CharField(max_length=255)

    def __str__(self):
        return self.nombre

class UserRolOrganizacion(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE)
    organizacion = models.ForeignKey(Organizacion, on_delete=models.CASCADE)
    rol = models.ForeignKey(Group, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('usuario', 'organizacion', 'rol')


class Activo(models.Model):
    codigo = models.CharField(max_length=150, unique=True, blank=True, null=True)
    tipo = models.ForeignKey('TipoActivo', models.DO_NOTHING)
    descripcion = models.CharField(max_length=255, blank=True, null=True)
    cuarto = models.ForeignKey('Cuarto', models.DO_NOTHING)
    marca = models.ForeignKey('MarcaActivo', models.DO_NOTHING, blank=True, null=True)
    modelo = models.ForeignKey('ModeloActivo', models.DO_NOTHING, blank=True, null=True)
    estado = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'activo'

class Cable(models.Model):
    cant_hilos = models.SmallIntegerField()
    tipo = models.ForeignKey('TipoCable', models.DO_NOTHING, blank=True, null=True)
    estado = models.IntegerField()
    codigo = models.CharField(unique=True, max_length=150)

    class Meta:
        managed = True
        db_table = 'cable'

    # Conteo de hilos ocupados por conexiones (suma de cant_hilos en ConexionCableOdf)
    def hilos_ocupados(self):
        # Suma las conexiones que apunten a este cable
        from django.db.models import Sum
        total = self.conexioncableodf_set.aggregate(s=Sum('cant_hilos'))['s'] or 0
        return int(total)

    def hilos_disponibles(self):
        # cant_hilos es el total físico del cable
        ocupado = self.hilos_ocupados()
        total = int(self.cant_hilos or 0)
        disponibles = total - ocupado
        return max(disponibles, 0)



class ConexionCableOdf(models.Model):
    cable = models.ForeignKey(Cable, models.DO_NOTHING, blank=True, null=True)
    odf_a = models.ForeignKey('Odf', models.DO_NOTHING, blank=True, null=True)
    odf_b = models.ForeignKey('Odf', models.DO_NOTHING, related_name='conexioncableodf_odf_b_set', blank=True, null=True)
    num_hilo_inicio = models.IntegerField(blank=True, null=True)
    cant_hilos = models.IntegerField(blank=True, null=True)
    num_pto_inicio_a = models.IntegerField(blank=True, null=True)
    num_pto_inicio_b = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'conexion_cable_odf'

    def rango_hilos(self):
        # Retorna (inicio, fin) del hilo en el cable, si hay num_hilo_inicio y cant_hilos
        if self.num_hilo_inicio is None or self.cant_hilos is None:
            return None
        inicio = int(self.num_hilo_inicio)
        fin = inicio + int(self.cant_hilos) - 1
        return (inicio, fin)


class Cuarto(models.Model):
    codigo = models.CharField(max_length=150, unique=True)  # ← Cambiado
    piso = models.CharField(max_length=50, blank=True, null=True)  # ← También a CharField
    descripcion = models.TextField(blank=True, null=True)
    estado = models.IntegerField()
    # Coordenadas geográficas para el módulo SIG (GIS).
    # Se dejan nulas para no romper los cuartos existentes sin ubicación.
    latitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitud = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)

    class Meta:
        managed = True
        db_table = 'cuarto'


class Enlace(models.Model):
    servicio = models.ForeignKey('Servicio', models.DO_NOTHING, blank=True, null=True)
    puerto_fo_extremo_a = models.ForeignKey('PuertoFo', models.DO_NOTHING, blank=True, null=True)
    puerto_fo_extremo_b = models.ForeignKey('PuertoFo', models.DO_NOTHING, related_name='enlace_puerto_fo_extremo_b_set', blank=True, null=True)
    estado = models.IntegerField()
    codigo_enlace = models.CharField(unique=True, max_length=150)
    # Campos para eliminación suave
    eliminado = models.BooleanField(default=False)
    fecha_eliminacion = models.DateTimeField(null=True, blank=True)
    usuario_eliminacion = models.ForeignKey('Usuario', on_delete=models.SET_NULL, null=True, blank=True, related_name='FK26_enlace_usuario_eliminacion')

    class Meta:
        managed = True
        db_table = 'enlace'


class Hilo(models.Model):
    num_orden = models.IntegerField(blank=True, null=True, db_comment='N�mero de orden en el cable')
    cable = models.ForeignKey(Cable, models.DO_NOTHING, blank=True, null=True)
    estado = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'hilo'


class Odf(models.Model):
    tipo = models.ForeignKey('TipoOdf', models.DO_NOTHING)
    cuarto = models.ForeignKey('Cuarto', models.DO_NOTHING)
    fabricante = models.CharField(max_length=255, blank=True, null=True)
    cant_puertos = models.IntegerField(blank=True, null=True)
    estado = models.CharField(max_length=50, blank=True, null=True)
    codigo_odf = models.CharField(max_length=150, blank=False, null=False, unique=True)

    class Meta:
        managed = True
        db_table = 'odf'

    def puertos_ocupados(self):
        """
        Un puerto ODF está realmente ocupado cuando un segmento de enlace lo usa.
        La conexión cable-ODF solo define el rango físico/mapeo disponible y no debe
        marcar puertos como ocupados por sí sola.
        """
        return self.puertosodf_set.filter(estado=2).count()

    def puertos_disponibles(self):
        total = int(self.cant_puertos or 0)
        ocupados = self.puertos_ocupados()
        disponibles = total - ocupados
        return max(disponibles, 0)

    def puertos_conectados(self):
        """
        Cantidad de puertos del ODF ya asignados a conexiones cable-ODF.
        Esto define capacidad disponible para crear nuevas conexiones, y es
        independiente de la ocupación real por segmentos de enlace.
        """
        puertos_mapeados = set()

        for conexion in self.conexioncableodf_set.all():
            if conexion.num_pto_inicio_a and conexion.cant_hilos:
                inicio = int(conexion.num_pto_inicio_a)
                fin = inicio + int(conexion.cant_hilos) - 1
                puertos_mapeados.update(range(inicio, fin + 1))

        for conexion in self.conexioncableodf_odf_b_set.all():
            if conexion.num_pto_inicio_b and conexion.cant_hilos:
                inicio = int(conexion.num_pto_inicio_b)
                fin = inicio + int(conexion.cant_hilos) - 1
                puertos_mapeados.update(range(inicio, fin + 1))

        total = int(self.cant_puertos or 0)
        return min(len(puertos_mapeados), total)

    def puertos_disponibles_conexion(self):
        """
        Puertos aún disponibles para crear nuevas conexiones cable-ODF.
        """
        total = int(self.cant_puertos or 0)
        conectados = self.puertos_conectados()
        disponibles = total - conectados
        return max(disponibles, 0)


class PuertoFo(models.Model):
    num_puerto = models.IntegerField(blank=True, null=True)
    activo = models.ForeignKey(Activo, models.DO_NOTHING)
    estado = models.IntegerField(db_comment='0- deshabilitado 1-habilitado libre 2-habilitado en uso\r\n')

    class Meta:
        managed = True
        db_table = 'puerto_fo'
        unique_together = (('activo', 'num_puerto'),)


class PuertosOdf(models.Model):
    numero_puerto = models.IntegerField()
    odf = models.ForeignKey(Odf, models.DO_NOTHING)
    estado = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'puertos_odf'


class SegmentoEnlace(models.Model):
    puerto_1_odf_a = models.ForeignKey(PuertosOdf, models.DO_NOTHING, db_column='puerto_1_odf_a', null=True,)
    puerto_2_odf_a = models.ForeignKey(PuertosOdf, models.DO_NOTHING, db_column='puerto_2_odf_a', related_name='segmentoenlace_puerto_2_odf_a_set', blank=True, null=True)
    enlace = models.ForeignKey(Enlace, models.DO_NOTHING, blank=True, null=True)
    odf_b = models.ForeignKey(Odf, models.DO_NOTHING, null=True, db_column='odf_b')
    fecha_modificacion = models.DateTimeField(blank=True, null=True)
    estado = models.IntegerField()
    requiere_revision = models.BooleanField(default=False)
    motivo_revision = models.CharField(max_length=255, blank=True, null=True)
    # Campos para eliminación suave
    segmento_eliminado = models.BooleanField(default=False)
    fecha_eliminacion = models.DateTimeField(null=True, blank=True)
    usuario_segmento_eliminacion = models.ForeignKey('Usuario', on_delete=models.SET_NULL, null=True, blank=True, related_name='FK_Segmentoenlace_usuario_eliminacion')

    class Meta:
        managed = True
        db_table = 'segmento_enlace'


class Servicio(models.Model):
    descripcion = models.CharField(max_length=200, blank=True, null=True)
    estado = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'servicio'


class TipoActivo(models.Model):
    descripcion = models.CharField(max_length=255)
    estado = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'tipo_activo'


class TipoCable(models.Model):
    tipo = models.CharField(max_length=50)
    estado = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'tipo_cable'


class TipoOdf(models.Model):
    descripcion = models.CharField(max_length=50)
    estado = models.IntegerField()

    class Meta:
        managed = True
        db_table = 'tipo_odf'


class FabricanteOdf(models.Model):
    descripcion = models.CharField(max_length=100)
    estado = models.IntegerField(default=1)

    class Meta:
        managed = True
        db_table = 'fabricante_odf'



class ModeloActivo(models.Model):
    descripcion = models.CharField(max_length=50)
    estado = models.IntegerField(default=1)

    class Meta:
        managed = True
        db_table = 'modelo_activo'

class MarcaActivo(models.Model):
    descripcion = models.CharField(max_length=50)
    estado = models.IntegerField(default=1)

    class Meta:
        managed = True
        db_table = 'marca_activo'
