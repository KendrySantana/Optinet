OptiNet
Sistema para la gestión de la infraestructura de fibra óptica en Refinería Cienfuegos S.A.
========

Esta es una introducción al proyecto...

Instalando dependencias
-----------------------

Para instalar los paquetes de los cuales depende la aplicación, ejecutar
el siguiente comando en la raíz del frontend:

```bash
$> npm install
```

Iniciando proyecto en desarrollo
--------------------------------

Para los desarrolladores iniciar el proyecto sin necesidad de configurar
un servidor ni construir la aplicación para publicarla, ejecutar el siguiente
comando en la raíz del frontend:

```bash
$> npm run serve
```

NOTA: La aplicación estará disponible en `localhost:8080`, a menos que el puerto
no esté disponible, en cuyo caso, en los logs de la consola dirá en qué puerto
se está ejecutando la aplicación.

Desplegando proyecto en PRODUCCION
----------------------------------

Para construir la aplicación para su despliegue en el entorno de PRODUCCION,
ejecutar el siguiente comando:

```bash
$> npm run build
```

El virtualhost se debe configurar para que su raíz sea el directorio
`dist` que se genera en la raíz del frontend.

Desplegando proyecto en TESTING
---------------------------------- 

Similar al despliege en PRODUCCION, pero primeramente se debe duplicar
el fichero `.env.production` y agregarle .local al final del nombre.
Editar el nuevo fichero y modificar la URL correspondiente para el acceso
al backend en TESTING.
