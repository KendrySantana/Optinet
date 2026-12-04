# 📘 Proyecto Optinet – Backend Django(version 5.2) + Frontend Vue 2

Este documento describe los pasos para crear, configurar y ejecutar el proyecto **Optinet**, compuesto por un **backend en Django** y un **frontend en Vue.js (versión 2)**.  
Incluye también los comandos equivalentes para **Windows y Linux**, así como la instalación y configuración del cliente Vue.

---

## 🐍 Configuración del entorno Django (Python version 3.13.5)

### 1️⃣ Crear y activar el entorno virtual

Abre tu terminal y navega a la carpeta donde quieres crear el proyecto.

#### Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

#### Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

---

### 2️⃣ Instalar Django

```bash
pip install django
```

---

## 📁 Estructura de Proyecto Sugerida

```
mi_proyecto/
¦
+-- backend/               # Proyecto Django
¦   +-- manage.py
¦   +-- backend/           # Configuración del proyecto Django
¦   ¦   +-- __init__.py
¦   ¦   +-- settings.py
¦   ¦   +-- urls.py
¦   ¦   +-- wsgi.py
¦   ¦
¦   +-- api/               # Aplicación Django (puede haber más apps)
¦   ¦   +-- __init__.py
¦   ¦   +-- models.py
¦   ¦   +-- serializers.py
¦   ¦   +-- views.py
¦   ¦   +-- urls.py
¦   ¦   +-- admin.py
¦   ¦
¦   +-- requirements.txt   # Requisitos Python
¦
+-- frontend/              # Proyecto Vue.js (Vite o Vue CLI)
¦   +-- public/
¦   +-- src/
¦   ¦   +-- components/
¦   ¦   +-- views/
¦   ¦   +-- App.vue
¦   ¦   +-- main.js
¦   +-- .env
¦   +-- package.json
¦   +-- vue.config.js      # Configuración para el proxy a Django (opcional)
¦
+-- README.md
+-- .gitignore
```

---

## ⚙️ Crear el proyecto Django

```bash
django-admin startproject optinet
cd optinet
```

---

## 🧩 Instalar conector de MySQL

```bash
pip install mysqlclient
```

En `apioptinet/settings.py`, configura la base de datos:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'nombre_de_tu_base',
        'USER': 'tu_usuario',
        'PASSWORD': 'tu_contraseña',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

---

## ⚙️ Configurar `vue.config.js`

```js
module.exports = {
  transpileDependencies: [
    'vuetify',
    'vue-echarts',
    'resize-detector'
  ],
  configureWebpack: {
    devtool: 'source-map'
  },
  devServer: {
    proxy: {
      '^/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        pathRewrite: { '^/api': '/api' },
      }
    },
    historyApiFallback: true,
  },
  outputDir: '../backend/static/dist',
  assetsDir: 'static'
}
```

---

## ▶️ Probar que todo funciona

```bash
python manage.py runserver
```
Abre tu navegador en [http://127.0.0.1:8000/](http://127.0.0.1:8000/)  
Deberías ver la página de bienvenida de Django.

---

## 🧱 Crear la aplicación `apioptinet`

```bash
python manage.py startapp apioptinet
```

Registrar la app en `settings.py`:

```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    ...
    'optinet_app',
]
```

---

## 📦 Instalar dependencias

```bash
pip install djangorestframework django-cors-headers
pip install djangorestframework djangorestframework-simplejwt
pip install ldap3
```

---

## ⚙️ Configurar LDAP y JWT

En `settings.py`:

```python
class LDAPSearchConfig:
    def __init__(self, base_dn, scope, filterstr):
        self.base_dn = base_dn
        self.scope = scope
        self.filterstr = filterstr

AUTH_LDAP_SERVER_URI = "ldap://your-ad-server"

AUTH_LDAP_BIND_DN = "CN=binduser,CN=Users,DC=example,DC=com"
AUTH_LDAP_BIND_PASSWORD = "password"
AUTH_LDAP_USER_SEARCH = LDAPSearchConfig(
    "CN=Users,DC=example,DC=com",
    "SUBTREE",
    "(sAMAccountName=%(user)s)",
)

AUTHENTICATION_BACKENDS = [
    'api.backends.LDAPJWTAuthBackend',
    'django.contrib.auth.backends.ModelBackend',
]

INSTALLED_APPS = [
    ...
    'rest_framework',
    'rest_framework_simplejwt',
    'corsheaders',
    'api',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    ...
]

CORS_ALLOW_ALL_ORIGINS = True

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ]
}
```

---

## 🔗 Configurar rutas en `apioptinet/urls.py`

```python
from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),

    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
```

---

## 🔒 Proteger vistas en Django

```python
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def perfil_usuario(request):
    user = request.user
    return Response({
        'username': user.username,
        'email': user.email
    })
```

---

## ⚙️ Configurar `.env` (frontend)

```
VUE_APP_API_URL=http://localhost:8000/api
```

---

## 💻 Frontend: Autenticación y conexión

En el login de Vue, una vez autenticado en Django (por JWT o LDAP), puedes obtener el rol del usuario desde `auth_assignment`:

```python
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def perfil_usuario(request):
    usuario = AuthUser.objects.get(username=request.user.username)
    roles = AuthAssignment.objects.filter(user=usuario).values_list('item_name__name', flat=True)
    return Response({
        'username': usuario.username,
        'roles': list(roles)
    })
```

Ajustar el `main.js` (Vue 2) para que lea la API desde `.env`.

---

## 🧰 Generar modelos desde la base de datos

```bash
python manage.py inspectdb > optinet_app/models.py
```

Esto genera clases de modelo basadas en tablas existentes.  
Si deseas que Django administre alguna tabla, cambia `managed = False` a `True`.

---

## ▶️ Ejecutar servidor

```bash
python manage.py runserver
```

Abre [http://127.0.0.1:8000/](http://127.0.0.1:8000/)  
y deberías ver tu interfaz Vue funcionando dentro de Django.

---

## 🧩 Instalación y creación del cliente Vue 2

### 🪟 En Windows:

```bash
npm install -g @vue/cli
vue create frontend
cd frontend
npm install
npm run serve
```

### 🐧 En Linux:

```bash
sudo npm install -g @vue/cli
vue create frontend
cd frontend
npm install
npm run serve
```

---

## 🧱 Para desarrollo y GitLab

En el frontend:

```bash
npm run build
```

Esto genera los archivos para producción.

---

## 🐳 Despliegue independiente (Docker recomendado)

### Backend/Dockerfile

```dockerfile
FROM python:3.13
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["gunicorn", "backend.wsgi", "--bind", "0.0.0.0:8000"]
```

### Frontend/Dockerfile

```dockerfile
FROM node:18
WORKDIR /app
COPY . .
RUN npm install && npm run build
RUN npm install -g serve
CMD ["serve", "-s", "dist"]
```

---

✅ **Proyecto listo para ejecutar tanto en Windows como en Linux.**
