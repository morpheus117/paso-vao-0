# ¿Paso VAO 0?

[Abrir demostración](https://morpheus117.github.io/paso-vao-0/) · La página pública es estática. No consulta la API, no recibe datos en directo y no registra el service worker. Despliega solo docs en GitHub Pages. Para regenerar la demo tras modificar las fuentes, ejecuta npm ci y npm run pages. Para la aplicación completa con servidor sigue las instrucciones locales.

Consulta previa para turismos particulares. **No hay ningún acceso validado en esta versión.** Sin verificación, no entres solo por lo que diga la aplicación. La señalización física prevalece. No manipules el teléfono al conducir.

## Instalación local

Linux, Python 3.12 y Node 24, desde esta carpeta. No se requieren cuentas.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
npm ci
npm run build
.venv/bin/uvicorn api:app --host 127.0.0.1 --port 8000
```

Abre http://127.0.0.1:8000 y /docs. El servidor sirve dist, no el árbol de fuentes. La PWA y el GPS requieren localhost o HTTPS. El GPS solo propone accesos bajo petición, sin persistir ni enviar coordenadas. El service worker guarda únicamente recursos de interfaz. No hay historial de decisiones. Exporta NAP_TIMEOUT_SECONDS en el proceso si necesitas alterar los 4 s por defecto. No se carga .env automáticamente.

```sh
.venv/bin/pytest -q
node --test gps.test.mjs
bash check.sh
.venv/bin/python samples.py > samples.json
npm run build
```

check.sh levanta temporalmente el puerto 8163, escribe real.json y prueba Chromium Linux con Playwright y axe. Usa CHROMIUM para indicar otro ejecutable. Ejecuta las pruebas del navegador solo en entorno aislado con la app local. Las muestras se generan aparte. No existe parámetro para activar la demo en la API.

## Arquitectura

DATEX II → proveedor por autoridad → extracción y validación de perfil → caché de observaciones → reglas por acceso → FastAPI → PWA React y Tailwind.

El transporte HTTPS opcional se limita a diagnóstico global. Cada proveedor implementa fetch(corridor) y devuelve Snapshot. DGT.fetch agrega diagnósticos sin crear señales operativas. SCT y Euskadi están desconectados. No se reciben URLs ni credenciales del navegador. La caché agrupa solicitudes concurrentes por corredor durante 30 s por proceso. El motor reevalúa la edad al responder. Límite local de 60 consultas por IP y minuto. Antes de escalar, coordinar límites y caché entre procesos y configurar proxies de confianza.

GET /api/vao-status?corridor=A6-IN admite access opcional solo si figura en inventory.json. Ver esquema JSON completo en openapi.json, respuesta HTTP local en real.json y salida sintética del motor en demo.json. updated indica actualización del servidor, no del PMV. observed es la observación por señal. ageSeconds usa la más antigua y null significa que falta. fresh solo indica vigencia temporal. Un 422 indica selección desconocida y 429 exceso de solicitudes.

- UNKNOWN bloquea la recomendación. Nunca equivale a apertura ni a permiso para 2+. Caducidad desde 60 s, fechas futuras, paneles ausentes, repetidos o apagados, incidencias, pictogramas sin resolver, mensajes ambiguos y conflictos bloquean el verde.
- CLOSED y REVERSE tienen prioridad para señales operativas identificadas y frescas. TWO exige indicación exclusiva de 2+ en todo el conjunto. SOLO requiere autorización expresa de 0 con un ocupante en todos los paneles. El vocabulario de pruebas no es una transcripción de señales reales. El reconocimiento por lista cerrada rechaza texto adicional y excepciones ambiguas.
- El cliente invalida al desconectar, salir de la vista, cambiar la consulta o expirar. Las muestras estáticas de laboratorio están marcadas DEMO y nunca cambian la decisión principal.

## Normativa y cobertura

Revisión de fuentes del ejercicio 2026. La fecha de consulta local está en real.json. La política operativa sigue sin aprobarse. En rules.py el fin de revisión en None impide autorizar. No confundir revisión interna con vencimiento legal. Revisar cambios y resolución 2027 antes de habilitar una versión.

[DGT, resolución de 14 de enero, C.1 y disposición final](https://www.boe.es/buscar/act.php?id=BOE-A-2026-1255) y [nota DGT](https://www.dgt.es/export/sites/web-DGT/.galleries/downloads/nota_prensa/2026/20260122_Nota_de_prensa.pdf). Publicada el 20/01, vigente desde 30/01/2026 y prorrogable hasta la siguiente resolución según su disposición final. Para turismos particulares con adhesivo V-25 0 visible, circular solo por esta excepción exige indicación en los PMV de acceso. La regla de dos ocupantes no acredita que el carril esté abierto. El motor exige además mención inequívoca de ocupación individual como criterio técnico conservador.

| Competencia de tráfico | Selección interna | Tramo normativo, sin validar PMV |
|---|---|---|
| DGT | A6-IN Madrid y A6-OUT A Coruña | A-6 central PK 6–20 según señal variable. No se deduce sentido activo por horario |
| DGT | GR-UP y GR-DOWN | GR-3211 derecho, creciente 0,115–1,410 y decreciente 0,105–1,530 según señales |
| SCT | C58-IN Barcelona y C58-OUT Ripollet | C-58CC entre Ripollet y Barcelona, apertura por señalización de acceso |

Otros tramos de C.1 fuera del selector, sin constatación de apertura ni cobertura digital. Sevilla, puente de la Señorita y A-8057 del 2,800 al 0,000. Málaga, ramal A-357 enlace 61 hacia Campillos y A-7056 hacia PTA. Palma, Ma-19 decreciente 2,600–6,500 condicionada al final de las obras. Madrid, A-2 decreciente 23,500–4,300 y creciente 6,100–14,600. Valencia, V-21 creciente 10,101–16,470 y decreciente 16,710–10,390.

[Cataluña, ISP/300/2026, apartados 4 de efectos y 6 del anexo](https://www.boe.es/diario_boe/txt.php?id=BOE-A-2026-6095), DOGC 9602 de 11/02, efectos ocho días después y prórroga hasta la norma de 2027. [SCT, información de 06/07/2026](https://transit.gencat.cat/es/informacio-viaria/gestio-del-transit-i-mesures/carril-bus-vao/). Con el carril abierto, los turismos elegibles con distintivo 0 o ECO registrado y visible abajo a la derecha del parabrisas pueden ir únicamente con conductor. La fecha de la política SCT es la de la ficha. Falta un motor específico de apertura SCT. No extrapolar la condición estatal ni atribuir señalización catalana o vasca a DGT. País Vasco sin ruta ni política habilitada.

## NAP y pasos para integrar

El [catálogo PMV](https://nap.dgt.es/es/dataset?tags=pmv) distingue dos recursos de la red estatal fuera de Cataluña y País Vasco. Estos enlaces son fichas, no endpoints de descarga.

1. [Localizaciones](https://nap.dgt.es/es/dataset/paneles-dgt-localizaciones-datex2-v3-7), vms_datex2_v37.xml, perfil XSD y DeviceProfile.pdf. Inventario, sin decisión dinámica.
2. [Tiempo Real, ficha del recurso](https://nap.dgt.es/es/dataset/paneles-dgt-tiempo-real-datex2-v3-7/resource/5912966f-1128-469c-9326-10682c140dcc), datex2_v37.xml, application/xml DATEX2 3.7. Hay publicación de estados. No se ha comprobado el contenido vivo ni un subconjunto específico BUS-VAO.
3. [Incidencias DGT 3.7](https://nap.dgt.es/es/dataset/incidencias-dgt-datex2-v3-7). La ausencia de una incidencia nunca prueba apertura.

No se verificó si la descarga requiere autenticación. Abrir la ficha y comprobar el enlace de recurso y términos. Si exige cuenta, usar personalmente el [registro NAP](https://nap.dgt.es/es/user/register) con usuario, correo, finalidad y contraseña. Consultar a nap@dgt.es por condiciones de consumo automatizado, URL HTTPS, autenticación, cuotas, licencia, perfiles y diccionarios de PMV. No se ha solicitado ninguna clave. No usar credenciales de envío de DGT 3.0 como supuestas claves de lectura.

### Criterios para activar cada acceso

- Obtener muestras oficiales y validar contra los XSD del publicador. [Modelo VMS de DATEX II](https://docs.datex2.eu/v3.1/level2user/vms.html) describe VmsStatus y mensajes indexados. No prueba cómo serializa DGT 3.7. adapters.inspect_feed busca campos por nombre local en XML 2.3 y 3.x, conserva líneas, códigos, ubicación y restricciones candidatas. No resuelve referencias, fases, unidades, traducciones ni catálogos de pictogramas. No interpretar distanceAlong directamente como PK. fixtures contiene fragmentos inventados sin conformidad XSD y JSON de prueba propio, sin evidencia de JSON oficial.
- Comprobar en el entorno final el transporte HTTPS de destino fijo en servidor, sin redirecciones, con control de tamaño durante lectura, plazo total y secretos solo del servidor. Validar identificadores, unidades, estado operativo, dirección, geometría, accesos cubiertos, incidencias y fecha auténtica de observación. No sustituirla por hora de descarga o último cambio. Sin estos controles mantener el proveedor desactivado.
- Cruzar tablas y verificar sobre el terreno todos los paneles exigibles por entrada. No hay IDs, sentidos activos, PK de paneles, textos ni pictogramas BUS-VAO confirmados. inventory.json es público y vacío. Cada registro futuro requiere route, id, label, panels (IDs únicos), revision y validated. Filtrar el snapshot del corredor al acceso exacto antes de decidir si hay varias entradas. Establecer vigencia de revisión y política territorial, probar caídas, desfases, cierres y lectura de señales reales antes de activar. Una entrada nueva no basta para habilitar permisos.
- Verificación realizada con casos sintéticos y servidor local. Pendientes pruebas de campo, instalación en dispositivos físicos, lector de pantalla y conformidad integral de accesibilidad.

## Conexión observacional opcional

Por defecto todas las URL están vacías. Ejecutar las pruebas sin configuración externa. Para el servidor local, copiar .env.example a .env con permisos 600, editarlo con valores propios de confianza y exportarlos antes de iniciar el proceso. Usar un gestor de secretos en un despliegue. No usar variables VITE_ ni introducir claves en las URLs.

```sh
set -a
. ./.env
set +a
.venv/bin/uvicorn api:app --host 127.0.0.1 --port 8000
```

- NAP_STATUS_URL, NAP_LOCATIONS_URL y NAP_INCIDENTS_URL admiten independientemente la ruta directa exacta al XML oficial previamente verificada por el operador. No copiar la ficha HTML. nap.py solo acepta https://nap.dgt.es con ruta, sin puerto explícito, consulta, fragmento, usuario ni redirección. Si el recurso está en otro dominio, dejarlo desconectado hasta revisar el origen y la separación de credenciales. No se aceptan URLs de clientes.
- NAP_BEARER_TOKEN se envía como Authorization Bearer a todos los recursos configurados únicamente si se define. Utilizar solo si el proveedor confirma ese mecanismo y el mismo ámbito para todos ellos. No hay registro de cabeceras ni devolución de cuerpos o mensajes de error remotos. El cliente verifica TLS y omite proxies del entorno.
- NAP_MAX_BYTES limita cada recurso entre 1 y 4 000 000 bytes, incluidos los cuerpos sin Content-Length. Solo acepta HTTP 200 y contenido sin comprimir. NAP_TIMEOUT_SECONDS entre 0.1 y 30 segundos limita la descarga y el plazo global del proveedor. Valor recomendado 4 s. Si se supera el plazo global la API comunica un error genérico. La interfaz deja de esperar a los 6 s.
- Consultar /api/vao-status?corridor=A6-IN y leer evidence.error. Cada recurso devuelve un recuento global de registros candidatos y registros con líneas o un fallo saneado. No representa el corredor consultado. No hay asociación de señales, ni activación por variables. La caché es de 30 s por corredor. Reiniciar tras cambiar configuración.
- Ejemplo sintético en diagnostico-demo.json generado con MockTransport y fixtures/demo3.xml. Los tests no consultan el NAP.

## GPS de proximidad

Cada entrada requiere además latitude y longitude numéricas WGS84 y coordinatesVerified en true. Sin inventario completo con validated y coordinatesVerified verdaderos se pide selección manual. La distancia se calcula en el dispositivo con Haversine. Se exige precisión positiva hasta 30 m, un único candidato en todo el inventario dentro de 100 m más el margen de error, y que la distancia más ese margen no supere 100 m. Son umbrales internos conservadores. El candidato debe coincidir con la ruta ya elegida y el usuario debe confirmarlo. El GPS no establece el sentido. Los puntos de prueba de gps.test.mjs son ficticios.

## Verificación de la revisión

36 pruebas Python, 9 pruebas GPS Node, compilación Vite, recorrido móvil en Chromium, comprobación axe y recarga offline. Una advertencia de obsolescencia de Starlette al usar httpx en TestClient. No se verificaron descargas con recursos vivos ni la geolocalización física.

## Uso y despliegue

El estado responde a la pregunta «¿puedo entrar solo con etiqueta 0?». Verde indica permiso individual expreso. Rojo indica cierre o sentido contrario. Ámbar requiere dos ocupantes o más. Gris significa que no hay confirmación. Usa la pantalla en parado.

La aplicación completa consulta al abrir, cada 60 segundos en primer plano y al volver a la pestaña o recuperar conexión. useStatus.js cancela la petición anterior, descarta respuestas de otra selección y retira el resultado al vencer su observación. El navegador puede suspender temporizadores en segundo plano. La demo pública permanece aislada y solo muestra ejemplos en el laboratorio.

Para desplegar la aplicación completa en un servidor con Docker, desde la raíz del proyecto:

```sh
docker build -t paso-vao .
docker run --rm -p 127.0.0.1:8000:8000 paso-vao
curl -fsS 'http://127.0.0.1:8000/api/vao-status?corridor=A6-IN'
```

Publica el puerto local mediante un proxy HTTPS del mismo origen. Desactiva caché para /api y evita registrar datos de usuarios. Para diagnóstico, añade --env-file .env antes del nombre de la imagen. No incluyas .env en el repositorio. Para actualizar Pages ejecuta npm run pages y confirma docs completo, incluidas las bajas de archivos antiguos, en main. El origen configurado es main /docs.

### Punto de integración

Implementa Provider.fetch(corridor) de adapters.py y registra la instancia en providers para su autoridad. api.load centraliza timeout, caché y concurrencia. Devuelve rules.Snapshot con updated UTC y un Panel por señal con id, corridor, access, observed con zona, text literal y operational comprobado. Incluye incidencias, pictogramas y PK cuando se conozcan. Usa complete=True solo cuando se haya validado todo el conjunto. Si falta evidencia, devuelve complete=False con error saneado. Nunca pases textos de diagnóstico como paneles. Prueba el proveedor con un doble local antes de activar inventario y política. Si existen varias entradas, separa por acceso antes de decide conservando solo incidencias verificadas para el tramo y bloqueando asignaciones dudosas.

### Coordinación de agentes

[Issue #1](https://github.com/morpheus117/paso-vao-0/issues/1) conserva el contexto. Dot revisa cada hora novedades de GitHub y actualiza el bloque delimitado. Los informes de QA se contrastan antes de convertirse en tareas de Codex. Las correcciones deben incluir prueba de regresión, commit y evidencia para repetir la revisión. El seguimiento por sí solo no fusiona cambios. [Instrucciones para Meta Muse](agents/meta-muse.md) y [plantilla de QA](.github/ISSUE_TEMPLATE/qa.md). La ejecución de Meta Muse se configura en su plataforma externa.

## Piloto independiente en Render Free

[Desplegar con Render](https://render.com/deploy?repo=https://github.com/morpheus117/paso-vao-0). La plantilla render.yaml solicita un único servicio web Docker Free, sin base de datos ni disco, en Frankfurt. Confirmar que el coste previsto es cero. No activar recursos de pago. La interfaz completa y la API se sirven en el mismo dominio. El control de salud solicita la raíz. Los despliegues posteriores son manuales. El [plan gratuito](https://render.com/docs/free) se suspende por inactividad y comparte límites entre servicios del espacio. El primer arranque puede exceder el plazo del cliente. Mantener «Sin verificar» hasta obtener una respuesta vigente. La demo de GitHub Pages continúa separada.

## Control de calidad del proveedor

Ejecutar `.venv/bin/python inventory.py` para validar inventory.json. [Esquema](inventory.schema.json). La API rechaza al iniciar identificadores duplicados o compartidos entre entradas del mismo sentido, campos inesperados, listas vacías y coordenadas incompletas. La validación estructural no certifica el terreno. Los perfiles experimentales de extracción separan los registros anidados y rechazan versiones desconocidas. Quedan pendientes el XSD de explotación y la interpretación contrastada de los PMV reales.

La respuesta incluye X-VAO-Reason. En caso de UNKNOWN se registra solo el corredor admitido y la causa categórica, sin IP, coordenadas, texto de panel ni secretos. La caché dura 30 segundos, la vigencia máxima 60 y la interfaz consulta cada minuto. El límite de 60 peticiones por minuto usa la dirección que resuelve Uvicorn. Para despliegues tras proxy, configurar FORWARDED_ALLOW_IPS solo con direcciones o redes verificadas del proxy que sustituya las cabeceras entrantes. Nunca usar un comodín ni confiar directamente en X-Forwarded-For. Sin esa lista los usuarios de un mismo proxy pueden compartir cupo. Mantener un proceso o usar un limitador común.
