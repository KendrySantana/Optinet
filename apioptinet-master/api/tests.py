from django.test import TestCase
from rest_framework import status
from rest_framework.test import APITestCase, APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    Cuarto, TipoActivo, Activo, MarcaActivo, ModeloActivo,
    Cable, TipoCable, Hilo, Odf, TipoOdf, PuertosOdf,
    Enlace, Servicio, PuertoFo, SegmentoEnlace, Usuario,
    ConexionCableOdf
)


class TestModelos(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cuarto = Cuarto.objects.create(codigo="CUARTO-01", piso="1", descripcion="Cuarto principal", estado=1)
        cls.tipo_activo = TipoActivo.objects.create(descripcion="Switch", estado=1)
        cls.tipo_cable = TipoCable.objects.create(tipo="FO", estado=1)
        cls.tipo_odf = TipoOdf.objects.create(descripcion="ODF 48 puertos", estado=1)
        cls.marca = MarcaActivo.objects.create(descripcion="Cisco", estado=1)
        cls.modelo = ModeloActivo.objects.create(descripcion="C2960", estado=1)

    def test_crear_cuarto(self):
        cuarto = Cuarto.objects.get(codigo="CUARTO-01")
        self.assertEqual(cuarto.piso, "1")
        self.assertIn("Cuarto", str(cuarto))

    def test_crear_tipo_activo(self):
        tipo = TipoActivo.objects.get(descripcion="Switch")
        self.assertEqual(tipo.estado, 1)

    def test_crear_activo_completo(self):
        activo = Activo.objects.create(
            codigo="ACT-001",
            tipo=self.tipo_activo,
            cuarto=self.cuarto,
            marca=self.marca,
            modelo=self.modelo,
            estado=1,
        )
        self.assertEqual(activo.codigo, "ACT-001")
        self.assertEqual(activo.tipo.descripcion, "Switch")
        self.assertEqual(activo.cuarto.codigo, "CUARTO-01")
        self.assertEqual(activo.marca.descripcion, "Cisco")
        self.assertEqual(activo.modelo.descripcion, "C2960")

    def test_crear_cable_con_hilos(self):
        cable = Cable.objects.create(codigo="CBL-001", cant_hilos=12, tipo=self.tipo_cable, estado=1)
        for i in range(1, 13):
            Hilo.objects.create(cable=cable, num_orden=i, estado=1)
        self.assertEqual(Hilo.objects.filter(cable=cable).count(), 12)
        self.assertEqual(cable.hilos_disponibles(), 12)

    def test_crear_odf_con_puertos(self):
        odf = Odf.objects.create(
            codigo_odf="ODF-001", tipo=self.tipo_odf, cuarto=self.cuarto,
            cant_puertos=24, estado="1",
        )
        for i in range(1, 25):
            PuertosOdf.objects.create(odf=odf, numero_puerto=i, estado=1)
        self.assertEqual(odf.puertos_disponibles(), 24)
        self.assertEqual(PuertosOdf.objects.filter(odf=odf).count(), 24)

    def test_crear_enlace_y_segmentos(self):
        activo_a = Activo.objects.create(codigo="ACT-A", tipo=self.tipo_activo, cuarto=self.cuarto, estado=1)
        activo_b = Activo.objects.create(codigo="ACT-B", tipo=self.tipo_activo, cuarto=self.cuarto, estado=1)
        puerto_a = PuertoFo.objects.create(activo=activo_a, num_puerto=1, estado=1)
        puerto_b = PuertoFo.objects.create(activo=activo_b, num_puerto=1, estado=1)
        odf_a = Odf.objects.create(
            codigo_odf="ODF-A", tipo=self.tipo_odf, cuarto=self.cuarto,
            cant_puertos=24, estado="1",
        )
        odf_b = Odf.objects.create(
            codigo_odf="ODF-B", tipo=self.tipo_odf, cuarto=self.cuarto,
            cant_puertos=24, estado="1",
        )
        p_odf_a = PuertosOdf.objects.create(odf=odf_a, numero_puerto=1, estado=1)
        p_odf_b = PuertosOdf.objects.create(odf=odf_b, numero_puerto=1, estado=1)
        servicio = Servicio.objects.create(descripcion="Enlace fibra", estado=1)
        enlace = Enlace.objects.create(
            codigo_enlace="ENL-001", servicio=servicio,
            puerto_fo_extremo_a=puerto_a, puerto_fo_extremo_b=puerto_b,
            estado=1,
        )
        segmento = SegmentoEnlace.objects.create(
            puerto_1_odf_a=p_odf_a, odf_b=odf_b, enlace=enlace, estado=1,
        )
        self.assertEqual(enlace.codigo_enlace, "ENL-001")
        self.assertEqual(segmento.enlace, enlace)
        self.assertEqual(segmento.puerto_1_odf_a, p_odf_a)


class TestAutenticacion(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.password = "testpass123"
        self.usuario = Usuario.objects.create_user(
            username="testuser", email="test@example.com",
            password=self.password, is_active=True,
        )

    def _login(self, username, password):
        return self.client.post("/api/auth/login/", {"username": username, "password": password})

    def test_login_exitoso(self):
        response = self._login("testuser", self.password)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_login_fallido(self):
        response = self._login("testuser", "wrongpass")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_login_requiere_campos(self):
        response = self._login("", "")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_refresh_token(self):
        refresh = RefreshToken.for_user(self.usuario)
        response = self.client.post("/api/auth/refresh/", {"refresh": str(refresh)})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_acceso_sin_token(self):
        response = self.client.get("/api/cuarto/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_acceso_con_token_valido(self):
        refresh = RefreshToken.for_user(self.usuario)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")
        response = self.client.get("/api/cuarto/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class TestAPICrud(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = "admin123"
        cls.admin = Usuario.objects.create_user(
            username="admin", email="admin@test.com",
            password=cls.password, is_active=True, is_staff=True, is_superuser=True,
        )
        cls.cuarto = Cuarto.objects.create(codigo="CR-01", piso="1", descripcion="Sala", estado=1)
        cls.tipo_activo = TipoActivo.objects.create(descripcion="Router", estado=1)
        cls.tipo_cable = TipoCable.objects.create(tipo="FO", estado=1)
        cls.tipo_odf = TipoOdf.objects.create(descripcion="ODF 24", estado=1)

    def setUp(self):
        self.client = APIClient()
        refresh = RefreshToken.for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

    def test_listar_cuartos(self):
        Cuarto.objects.create(codigo="CR-02", piso="2", descripcion="Oficina", estado=1)
        response = self.client.get("/api/cuarto/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.data.get("items", response.data)
        self.assertTrue(len(data) >= 2)

    def test_crear_cuarto(self):
        response = self.client.post("/api/cuarto/", {
            "codigo": "CR-NUEVO", "piso": "3", "descripcion": "Nuevo", "estado": 1,
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["codigo"], "CR-NUEVO")

    def test_editar_cuarto(self):
        response = self.client.patch(f"/api/cuarto/{self.cuarto.id}/", {"descripcion": "Actualizado"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.cuarto.refresh_from_db()
        self.assertEqual(self.cuarto.descripcion, "Actualizado")

    def test_eliminar_cuarto(self):
        response = self.client.delete(f"/api/cuarto/{self.cuarto.id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(Cuarto.objects.filter(id=self.cuarto.id).exists())

    def test_listar_activos_con_filtros(self):
        Activo.objects.create(
            codigo="RT-001", tipo=self.tipo_activo, cuarto=self.cuarto,
            estado=1,
        )
        response = self.client.get("/api/activo/", {"search": "RT-001", "estado": 1})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_crear_cable(self):
        response = self.client.post("/api/cable/", {
            "codigo": "CBL-TEST", "cant_hilos": 24,
            "tipo_id": self.tipo_cable.id, "estado": 1,
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["codigo"], "CBL-TEST")

    def test_crear_enlace(self):
        activo_a = Activo.objects.create(codigo="ACT-E1", tipo=self.tipo_activo, cuarto=self.cuarto, estado=1)
        activo_b = Activo.objects.create(codigo="ACT-E2", tipo=self.tipo_activo, cuarto=self.cuarto, estado=1)
        puerto_a = PuertoFo.objects.create(activo=activo_a, num_puerto=1, estado=1)
        puerto_b = PuertoFo.objects.create(activo=activo_b, num_puerto=1, estado=1)
        servicio = Servicio.objects.create(descripcion="Servicio prueba", estado=1)
        response = self.client.post("/api/enlace/", {
            "codigo_enlace": "ENL-TEST",
            "servicio_id": servicio.id,
            "puerto_fo_extremo_a_id": puerto_a.id,
            "puerto_fo_extremo_b_id": puerto_b.id,
            "estado": 1,
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["codigo_enlace"], "ENL-TEST")


class TestReglasNegocio(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = Usuario.objects.create_user(
            username="admin", email="admin@test.com",
            password="admin123", is_active=True, is_staff=True, is_superuser=True,
        )
        cls.cuarto = Cuarto.objects.create(codigo="CR-BASE", piso="1", descripcion="Base", estado=1)
        cls.tipo_activo = TipoActivo.objects.create(descripcion="Switch", estado=1)
        cls.tipo_odf = TipoOdf.objects.create(descripcion="ODF 24", estado=1)
        cls.tipo_cable = TipoCable.objects.create(tipo="FO", estado=1)

    def setUp(self):
        self.client = APIClient()
        refresh = RefreshToken.for_user(self.admin)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {refresh.access_token}")

    def _crear_enlace_completo(self):
        activo_a = Activo.objects.create(codigo="ACT-A", tipo=self.tipo_activo, cuarto=self.cuarto, estado=1)
        activo_b = Activo.objects.create(codigo="ACT-B", tipo=self.tipo_activo, cuarto=self.cuarto, estado=1)
        puerto_a = PuertoFo.objects.create(activo=activo_a, num_puerto=1, estado=1)
        puerto_b = PuertoFo.objects.create(activo=activo_b, num_puerto=1, estado=1)
        odf_a = Odf.objects.create(
            codigo_odf="ODF-RE-01", tipo=self.tipo_odf, cuarto=self.cuarto,
            cant_puertos=24, estado="1",
        )
        odf_b = Odf.objects.create(
            codigo_odf="ODF-RE-02", tipo=self.tipo_odf, cuarto=self.cuarto,
            cant_puertos=24, estado="1",
        )
        p_odf_a = PuertosOdf.objects.create(odf=odf_a, numero_puerto=1, estado=2)
        p_odf_b = PuertosOdf.objects.create(odf=odf_b, numero_puerto=1, estado=2)
        cable = Cable.objects.create(codigo="CBL-RE-01", cant_hilos=12, tipo=self.tipo_cable, estado=1)
        ConexionCableOdf.objects.create(
            cable=cable, odf_a=odf_a, odf_b=odf_b,
            num_hilo_inicio=1, cant_hilos=4,
            num_pto_inicio_a=1, num_pto_inicio_b=1,
        )
        servicio = Servicio.objects.create(descripcion="Enlace test", estado=1)
        enlace = Enlace.objects.create(
            codigo_enlace="ENL-RE-01", servicio=servicio,
            puerto_fo_extremo_a=puerto_a, puerto_fo_extremo_b=puerto_b,
            estado=1,
        )
        segmento = SegmentoEnlace.objects.create(
            puerto_1_odf_a=p_odf_a, odf_b=odf_b, enlace=enlace, estado=1,
        )
        return {
            "activo_a": activo_a, "activo_b": activo_b,
            "puerto_a": puerto_a, "puerto_b": puerto_b,
            "odf_a": odf_a, "odf_b": odf_b,
            "p_odf_a": p_odf_a, "p_odf_b": p_odf_b,
            "enlace": enlace, "segmento": segmento,
            "servicio": servicio,
        }

    def test_eliminar_odf_con_dependencias(self):
        data = self._crear_enlace_completo()
        response = self.client.delete(f"/api/odf/{data['odf_a'].id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data["segmento"].refresh_from_db()
        self.assertTrue(data["segmento"].requiere_revision)

    def test_eliminar_activo_con_puertos(self):
        data = self._crear_enlace_completo()
        response = self.client.delete(f"/api/activo/{data['activo_a'].id}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(PuertoFo.objects.filter(id=data["puerto_a"].id).exists())
        data["segmento"].refresh_from_db()
        self.assertTrue(data["segmento"].requiere_revision)

    def test_crear_enlace_puertos_duplicados(self):
        activo = Activo.objects.create(codigo="ACT-UNICO", tipo=self.tipo_activo, cuarto=self.cuarto, estado=1)
        puerto = PuertoFo.objects.create(activo=activo, num_puerto=1, estado=1)
        servicio = Servicio.objects.create(descripcion="Test duplicado", estado=1)
        response = self.client.post("/api/enlace/", {
            "codigo_enlace": "ENL-DUP",
            "servicio_id": servicio.id,
            "puerto_fo_extremo_a_id": puerto.id,
            "puerto_fo_extremo_b_id": puerto.id,
            "estado": 1,
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
