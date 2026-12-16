# Evidencia de ejecución — 2026-12-14

## Desde cero · 2026-12-16

- Windows, unittest discover en tests. Pasaron 19 pruebas y se omitieron 10. Las dos nuevas verifican tiempos, continuidad, anticipación de ejercicios y narración. Sin comprobación de CI.
- GEEKOM, edición desde_cero con las utilidades de enero en PYTHONPATH. Segunda cámara de Blender sobre las mismas escenas. Revisión visual por muestreo y ajuste del ángulo de silla en el segundo 135.
- Máster horizontal 1280×720 de 900 s, 117 intervenciones. Cuatro verticales 1080×1920 de 28 s, cinco intervenciones cada uno. Mezclas de −15,8 a −15,7 LUFS, pico máximo −1,9 dBTP. Copias de revisión y n8n verificadas por SHA-256.
- YouTube devolvió processed, private, HD y pista estándar es en servicio para full, bajada, apoyo y cruce. Miniatura personalizada confirmada en full. Pausa pendiente por uploadLimitExceeded. Seguimiento en production/cero01/retry-pausa.log de GEEKOM.
- Pendiente la revisión humana de técnica, escucha y derechos antes de publicar.

## Revisión privada de 60 movimientos · 2026-12-15

[Instrucciones del lote](../channels/MuscleInFrames/blender/CATALOG_REVIEW.md). GEEKOM generó 20 escenas del primer lote en 381,259 s y 88 adicionales en 538,178 s. Estos tiempos de Blender excluyen previsualizaciones, retoques, montaje y QA. Se reutilizaron los seis ejercicios disponibles. Para las 54 acciones nuevas se comprobaron las trayectorias de ambos personajes, el cierre y los materiales de resaltado. Se repitieron cinco tomas por personaje para mejorar encuadres, apoyos y visibilidad del color.

FFprobe decodificó 60 clips, diez grupos y el vídeo conjunto en H.264 yuv420p 1280×720 a 24 fps. El general contiene 6540 cuadros (272,5 s), SHA-256 `0f4615ac34f1ec117233f79f8c3aaf06709d183e1922a47aee4312063f3cf01c`. Se verificaron 73 archivos por SHA-256 tras la copia local. Sintaxis JS comprobada con node --check. Revisión visual por muestreo. Falta validar en navegador el índice y revisar profesionalmente la técnica. Sin publicación ni activación en la web.

## Piloto V3 en GEEKOM · 2026-12-15

[Comandos](../channels/MuscleInFrames/MOTION_LIBRARY.md). Blender 4.5.6 LTS con descarga verificada por SHA-256, Cycles CPU en Ryzen AI 9 HX 370, seis hilos y límite de 5 GiB. Las 18 poses tardaron 23,843 s. Los seis ciclos de tres ejercicios tardaron 207,262 s de render. Se conservaron seis escenas y 222 PNG con hashes verificados. Las cuatro secuencias comparables con v3-7ede7e48 dieron una diferencia media absoluta de alfa menor de 0,00005 sobre 255 por secuencia. Sin referencia para elevaciones y press femeninos con carga. Revisión visual de poses, sin validación profesional. MP4 de revisión H.264 yuv420p de 432 fotogramas, 18 s, SHA-256 c383596b5122a5e25f168912320dc1e491cb1fa81c02975bbcf163956d388715. Sin cambios en producción.

## Estudio aa9fa1e751df

GEEKOM completó Circuito inicial al primer intento en 55 s. La API devolvió HTTP 200 y 31 016 580 bytes en estado DRAFT. SHA-256 verificado también en Atlantis `b16a928dd2bbfb4647a3c7feeefba28230ab1200f81b1b270bd5baca7c2901dc`. FFmpeg identificó 12 minutos, H.264 1280×720 a 24 fps y AAC estéreo a 48 kHz. Se revisaron fotogramas de calentamiento, trabajo y cierre.

Homepage devolvió la tarjeta en Desarrollo e IA. En navegador se verificaron las seis fichas, la vista de remo y la solicitud de acceso al generar. La generación autenticada se probó por API.

Commit del renderer: e5fa8481c1fd7b927351ac46034a347dc016d044.

Prueba en entorno Linux de ChatGPT, no GEEKOM ni Docker. Se copiaron render.py y tests/test_render.py desde el contenido de la rama y se verificaron hashes Git de ambos archivos contra el árbol remoto:
- render.py: 1e6794544ef41a49097363f116e370d2cc0d4d37
- tests/test_render.py: 8a9794ddad650cd474601874ac9f35564c1bc393

Pillow 12.3.0, FFmpeg/ffprobe y fuente DejaVu Sans disponibles.

Comandos:
    python -m unittest discover -s tests -v
    /usr/bin/time -f 'elapsed=%e maxrss=%M KB' python render.py --output /mnt/data/fitness_curl_demo.mp4
    ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames:format=duration,size -of json /mnt/data/fitness_curl_demo.mp4

Resultados: 3 tests OK (0,053 s); render OK (10,41 s; RSS máximo 210968 KB según time); H264, 720x1280, 24 fps, 720 frames, 30,000 s, 430948 bytes. Sin audio. Estos tiempos no predicen el GEEKOM.
Pendiente: build Docker, prueba GEEKOM, inspección visual completa y revisión técnica/biomecánica. El MP4 es un prototipo NO PUBLICABLE.

## Curl de perfil en Atlantis, 2026-12-14

Base 48dd87f. Python 3.12, Pillow 12.3, Arial Bold local y FFmpeg 7.1 de imageio_ffmpeg.
Se enviaron 720 imágenes de frame(i/24, fonts) por stdin con los parámetros de render.py.
Render en 5,59 s. Decodificación completa con ffmpeg -v error -xerror -i curl-perfil.mp4 -progress pipe:1 -f null -
(720 cuadros, 30 s, H.264 yuv420p, 720x1280, 24 fps, sin audio).
SHA256 A1DF7E11515B56CF58795C26F1028BF4DDBDDE9F0A26FBFCBE8C68A0EA4AE10A.
Revisados cuadros 72, 96 y 120. El disco oculta el agarre. Pendientes revisión profesional, CLI con ffprobe, CPU/RAM, Docker y render GEEKOM.

## Prototipo 3D local en Atlantis

OpenGL confirmó NVIDIA GeForce RTX 4080/PCIe/SSE2. Python 3.12 con ModernGL 5.13,
glcontext 3.2, Pillow e imageio-ffmpeg. Ejecutar python curl3d.py DIRECTORIO
con curl-perfil.mp4 de la prueba anterior en ese directorio. --preview genera solo poses.
Geometría procedural en curl3d.frag, 49 poses únicas reutilizadas en seis ciclos,
composición Pillow y codificación CPU. Revisión visual de tres poses.
Decodificación completa FFmpeg 7.1, 720 cuadros por vídeo a 24 fps, H.264 yuv420p.
- curl-3d.mp4 720x1280 SHA256 1a6cbeeda598446a086508cff7db913117160ed1f1c5c167f0e8e62c197c7fba
- comparativa.mp4 1440x1280 SHA256 f22289251af920085f20c2a794b6d6e77978d8270b7cd97eef45f3ddea096425

El agarre queda parcialmente oculto. Pendiente revisión profesional y de licencias.
Sin medición de recursos, ffprobe, CI ni GEEKOM para esta variante.

## Curl 3D V2 en Atlantis
La versión actual de curl3d.py requiere curl-3d.mp4 (V1) en DIRECTORIO para comparar.
Ejecutado python curl3d.py DIRECTORIO con ModernGL en RTX 4080 y codificación CPU.
FFmpeg decodificó V1, V2 y comparativa completas (720 cuadros cada una, H.264 yuv420p,
30 s a 24 fps). V1 conservó su hash. Revisadas tres poses y cuadro 110 de la comparativa.
- curl-3d-v2.mp4 720x1280 SHA256 6521f691941cfce8e30c8443b450efe77e9058596482ec367962a08c2bf845ba
- comparativa-3d.mp4 1440x1280 SHA256 049d5bf35956c6e7d7a6c320c62c285f238a4064c7fccc19f0bab025d889156a

Cuatro pruebas de test_render.py superadas (2D y ritmo). El color sigue la pose.
Pendiente validación profesional de anatomía y agarre. Sin CI, ffprobe ni GEEKOM.

## V3 en Atlantis, Docker Desktop Linux
Comandos en blender/README.md. Blender 4.5.6 verificado por SHA256, imagen amf-blender:4.5.6.
Prueba de cubo con CUDA solo RTX 4080 correcta. OptiX no enumerado. 98 renders Cycles
(49 cuerpo, 49 detalle) sumaron 102,31 s según Blender. Muestra docker stats 1,556 GiB,
1924,73% CPU multinúcleo, memoria GPU global observada hasta 4631 MiB, sin aislamiento por proceso.
Decodificación completa y ffprobe en ambos resultados, H.264 yuv420p 24 fps, 720 cuadros, 30 s.
- curl-3d-v3.mp4 720x1280 SHA256 5e68ad8b79c3e7647c18b531dce05cab51a344e99a08f7cad05711d0c0fbfc10
- comparativa-v2-v3.mp4 1440x1280 SHA256 cb5cd23961d8254cb917da1254ffa81f2c32c234fbd96c07b4b2ce7c7e86d53c
Inspección de poses y comparación. Cuatro tests de test_render.py OK. Solo local.

## V4 en Atlantis
Blender 4.5.6 Docker, Cycles CUDA RTX 4080. Comandos y licencia CC0 en blender/README.md.
98 imágenes en 107,53 s acumulados según Blender. Muestra docker stats 861,5 MiB,
1657,89 % CPU multinúcleo. VRAM global observada 4569 MiB. No son máximos.
Ambos MP4 decodificados completos y validados por ffprobe, H.264 yuv420p 24 fps, 720 cuadros, 30 s.
- curl-3d-v4.mp4 720x1280 SHA256 7a23f2d945e2ee8ec6d39aa8f9f12314794fc188d078a7aed08461fc724ec3a1
- comparativa-v3-v4.mp4 1440x1280 SHA256 22e1cb7018155ec5407d341b2413c73c1d58e6f55a8c05ca60eea5f56aa3d275
Inspección de poses y comparación. Cuatro pruebas del renderer 2D OK. Pendiente validar
contacto de dedos, técnica y pieza final. Sin CI ni ejecución remota.

## Shorts V3 bilingües en Atlantis, 14/12/2026
Se reutilizaron los PNG de V3. CHARACTER=male en blender/curl.py generó 49 poses y 49 detalles
adicionales en Cycles CUDA. blender/short_voice.py con kokoro-onnx 0.6.1 y blender/short_edit.py
reciben el directorio short junto a v3. Créditos, SHA256, guiones y medidas en manifest.json del ZIP local.
FFprobe y decodificación FFmpeg completas, cuatro MP4 1080x1920, 24 fps, 720 cuadros, 30 s,
H264 yuv420p y AAC estéreo 48 kHz. LUFS / dBTP en el archivo codificado:
f-es -15.78 / -1.79, m-es -16.54 / -1.97, f-en -16.23 / -2.01, m-en -16.30 / -1.91.
Revisión de fragmentos de audio, rótulos, tiempos SRT y CRC del ZIP. Sin CI ni máquinas remotas.
Música Cipher ISRC USUAN1100844 https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1100844
CC BY 4.0, conservar créditos y cambios. Referencia técnica https://www.mayoclinic.org/healthy-lifestyle/fitness/multimedia/biceps-curl/vid-20084675
DRAFT. Pendientes entrenador, revisión integral de voces, tipografía, derechos, declaración de síntesis y aprobación humana.

## Fases 4 y 5 en Atlantis
Comandos en blender/V3.md. Blender 4.5.6, Cycles CUDA RTX 4080 y Docker sin red.
Se revisaron las posiciones del agarre en 49 poses por rig, ambas escenas reabiertas,
21 huesos por personaje y transferencia de V3 mobility check en ambos sentidos.
La primera composición reveló que la cámara de detalle apuntaba fuera del agarre.
Se corrigió, se regeneró hand y se verificó el centro opaco de los 98 detalles.
196 PNG transparentes verificados. Pruebas adicionales de las rutas heredada y modular
en poses 0, 24 y 48 tras reorganizar el código.

FFprobe y decodificación completa en dos maestros mudos y tres exportaciones, 30 s,
1080x1920, H.264, 720 cuadros. Las tres mezclas llevan AAC estéreo 48 kHz.
Femenina con música −15.78 LUFS / −1.79 dBTP y solo voz −15.61 / −1.99.
El mismo flujo H.264 de ambas y del maestro dio SHA256 d67911a3ac16c7b9419c0cf02cc79eb615cd78528e604a172ec3cb1dddfea23d.
Masculina con música −16.54 / −1.97. Flujo compartido con su maestro
1e99d5d8fc65518a7a1b00a3b1844967c49bb700004dd131b05da1bdb3c7d161.
Inspección de poses y fotogramas de ambas exportaciones. Siete pruebas locales y
validación estructural de cuatro skills. Sin CI, PR, publicación ni ejecución en GEEKOM.

## Fase 6 · 14/12/2026
Solo Atlantis, Blender 4.5.6 Cycles CUDA RTX 4080 y Docker sin red. Procedimiento en blender/V3.md.
Seis acciones con controles de apoyo de pies y simetría de manos en los 73 fotogramas de cada escena.
222 placas RGBA de 768 px. Inspección de poses, encuadre y variación de altura del apoyo hasta 1 px.
FFprobe y decodificación completa de diez MP4 H.264 yuv420p 24 fps. Seis individuales de 768x768
y tres parejas de 1536x1024 con 216 cuadros. Montaje de 648 cuadros, 27 s. En los seis individuales
la diferencia media de luminancia al enlazar ciclos quedó por debajo de la mediana entre cuadros.
Archivo ZIP local con CRC verificado y SHA-256 de los MP4 y escenas. Siete pruebas de regresión
existentes superadas. Sin validación biomecánica, CI, despliegue ni publicación.

Fase 6 con resaltado muscular. Atlantis, Cycles CUDA. Comparados los 222 canales alfa con los originales, cero píxeles distintos. Color visible en todas las poses. Revisadas muestras de los tres movimientos. Decodificación FFmpeg completa de 9 MP4 de 216 cuadros y uno de 648. ZIP verificado. El tríceps queda casi oculto en la vista frontal del press. Revisión profesional pendiente.

## 2026-12-14 · Montaje de 15 minutos en Atlantis

Ejecución con Docker Desktop Linux, imagen local amf-longform:v1, entorno descrito en [LONGFORM.md](LONGFORM.md). Dos trabajos concurrentes con tope individual de 6 CPU y 4 GiB. Las pruebas preliminares también compartieron recursos. Duraciones internas con verificación, sin construcción de imagen ni render 3D. Sin acceso a GEEKOM ni ejecución en CI.

| Receta | Tiempo | Frases | LUFS integrados | Pico real dBTP | SHA-256 del MP4 |
|---|---:|---:|---:|---:|---|
| hombros | 116,64 s | 50 | -22,1 | -2,4 | e6e7cb5f9d21a60386efef52ae608f064ed05da8abd3b740176b7005ac5ab580 |
| fullbody | 141,57 s | 62 | -20,9 | -2,5 | 55fcddf17008a76f3ba7d6b3d3ea40204fc9ba2791736fc5c00def0956a5ec7b |

Biblioteca 7ede7e483f8ef17a37f0c437e342bdcc9ef42c6dfaf2fea4ab8b57149231ffcc. Resultados locales en out/longform/runs/{hombros,fullbody}-v1/. Ambas sesiones tienen 900 segundos y 21 600 fotogramas H.264, 720p24, AAC estéreo. Decodificación completa y hash de vídeo idéntico al maestro de cada ejecución. Comparación de SRT normalizando saltos de línea frente a Windows, 112 de 112 entradas iguales incluyendo tiempos. Inspección de ocho fotogramas de cada vídeo y medición ebur128. No se verificó la locución completa de oído. Siguen en DRAFT.

Pruebas locales con unittest de longform (4), Blender V3 (3), Node del cronograma semanal y Ruff. Ocho pruebas de servicio y render en Compose temporal de Atlantis, incluida la integración con PostgreSQL 16. Se retiraron los contenedores de prueba.

## 2026-12-14 · Fases 6 y 7 en GEEKOM

Servicio 70bcdb0a1c18 sobre el generador 96a7cb5. La primera imagen no podía leer el código extraído con umask 077. Se corregió el propietario en Dockerfile.workouts. La imagen corregida arrancó con UID 1000. Se comprobó /ready, el HTTP 401 de la cola sin token y la presencia de ambos botones. La prueba de extremo a extremo usó la API, sin automatizar la interacción del navegador.

En Atlantis pasaron 10 pruebas con el Compose de pruebas y PostgreSQL 16 temporal. Se comprobó la copia privada del esquema en GEEKOM antes de la migración. El límite de tipos en projects admite los tres trabajos previstos. Se verificó el grupo sin login, la membresía única del usuario de servicio, la ausencia de permisos administrativos y el arranque en el puerto local 8091. No hubo cambios en n8n ni publicación.

### Comparación aislada

Una ejecución por equipo con las mismas nueve capas amd64, biblioteca, receta Full Body, 6 CPU, 4 GiB y sin GPU ni red. Se usó el comando de LONGFORM.md con un envoltorio de shell para leer cpu.stat al inicio y al final y memory.peak al final en /sys/fs/cgroup. El tiempo es el del manifiesto, con verificación y sin instalación o transferencia. CPU es la diferencia de usage_usec y el pico de memoria incluye caché del contenedor. No se midió consumo eléctrico.

| Equipo | Tiempo s | CPU s | Pico bytes | SHA-256 del MP4 |
|---|---:|---:|---:|---|
| Atlantis | 102,61 | 307,947 | 1075433472 | 55fcddf17008a76f3ba7d6b3d3ea40204fc9ba2791736fc5c00def0956a5ec7b |
| GEEKOM | 93,19 | 360,296 | 1115189248 | 4edb45f0bfeac2c25de94154016d342290915f80303280d3674ef4f4252612a8 |

Ambos pasaron decodificación completa y validación de 900 s, H.264 720p24 y AAC estéreo. FFmpeg ssim sobre los 21 600 fotogramas dio media 0,999965 y mínimo 0,998673. Coinciden los 62 subtítulos por hash. EBU R128 midió -20,9 LUFS en ambos, pico real -2,5 dBTP en Atlantis y -2,4 dBTP en GEEKOM. Las formas de onda y los archivos no son idénticos. Inspección de seis muestras visuales de GEEKOM. Sin revisión integral de oído ni aprobación de publicación.

### Producción a través de la cola

Dos POST de la misma clave devolvieron el mismo trabajo dface1f6-2b80-4dc5-8f71-8b592dc6239d. Un intento, 1,354 s hasta la recogida, montaje 93,04 s, tiempo total 94,98 s. Estado succeeded, DRAFT. GET de preview devolvió HTTP 200 video/mp4, 46 439 689 bytes, misma huella que la prueba aislada de GEEKOM. La copia de Atlantis en out/longform/geekom-96a7cb5/workout.mp4 coincide con esa huella.

## Sesiones 8633fe95d5c9

Atlantis pasó node --check factory/studio.js y 13 pruebas de compose.test.yml. En GEEKOM se validó por HTTP con cookie el inicio, dos recargas, historial y cierre seguido de 401. Sin cambios de red ni esquema. Versión anterior aa9fa1e751df.

## 2026-12-15 · Revisión, catálogo dinámico y QA (`3707d5a4594b`)

- **Local (Windows):** `python -m unittest discover -s tests -v` → **9 OK** (`test_catalog`, `test_qa`, `test_render`, `test_screening`), **10 skipped** (`test_factory_api` y `test_factory_db` requieren `httpx`/DB temporal `amf_test`). `node --check factory/studio.js` → **OK**.
- **GEEKOM (`amf-workouts:3707d5a4594b`):** Contenedores `amf-api` y `amf-worker` **healthy**; `/health`, `/ready`, `GET /catalog` (39 ejercicios en el momento del check; posteriormente 51 tras la segunda ronda de aprobaciones) y `GET /gallery/*` → **HTTP 200**; rutas `/v1/screening*` protegidas (**HTTP 401** sin sesión).
- **Blender V3 en GEEKOM (`amf-blender:4.5.6-cpu`):** Re-renderizado de los lotes de corrección (32 clips en ronda 1 y 21 clips en ronda 2 en 6m17s) con recomposición y decodificación completa `ffmpeg -v error -xerror` sin errores. Resultado de revisión humana: **51 aprobados** (en `final/` y `Estudio`), **9** marcados para corrección y **0 pendientes**.
- **Base de datos (`projects.ai_media_factory`):** Creado esquema (7 tablas) y registrada línea base de YouTube Studio (`muscle-in-frames`, 3 episodios, `2026-12-15`).

## 2026-12-15 · Comparador privado y nueve propuestas V3

- **Windows** — `python -m unittest discover -s tests` pasó 11 pruebas y omitió 10 de servicio o base temporal. `node --check` pasó para `factory/studio.js` y `factory/references.js`. Sin resultados nuevos de CI.
- **GEEKOM** — Se probó la API aislada y después la versión `40cb1ed04c58` en la LAN. La imagen conserva las dependencias de `3707d5a4594b`. Cola vacía antes de arrancar, copia `backups/review-before-40cb1ed04c58.tar` contrastada tras el arranque y manifiesto corregido. Sin cambios de red, roles ni esquema. API lista y worker en ejecución.
- **HTTP** — 401 sin sesión, 403 al omitir la cabecera del estudio con cookie, inicio y cierre de sesión, 60 fichas V3, 1.324 opciones, pasos ES/EN en las 37 sugerencias, 404 para ID inexistente. Hay 16 coincidencias de movimiento, 21 variantes y 23 sin equivalencia clara. Es una selección editorial para contraste manual, sin validación automática de la técnica.
- **Catálogo** — Los 60 originales de `motion/catalog/screening` se decodificaron y se verificaron contra el inventario de esta revisión en `motion/comparison/v1/clips.sha256`. Las 51 aprobaciones y las 9 correcciones siguen intactas. En Filebrowser 32 copias anteriores diferían de la revisión activa. Se conservaron.
- **Blender CPU 4.5.6 en GEEKOM** — 18 escenas reabiertas sin scripts. `check60.py` con `ONLY` para los nueve movimientos comprobó esqueletos, máscaras, agarres visibles, límites de desplazamiento y bucles. La plancha de rodillas es isométrica. La abducción de lado cambia de postura mediante corte y la marcha cambia la carga entre repeticiones sin animar un traspaso de mano.
- **Montaje privado** — `motion/comparison/v1/pass3/Comparativa-V3-09.mp4` en GEEKOM. H.264, 1280 × 1400, 24 fps, 864 fotogramas, 36 s. Decodificación completa con `ffmpeg -v error -xerror` y SHA-256 idéntico en GEEKOM, Filebrowser y copia local, `3b7edbea90763e732664bd4cbf4356d2581025a93f614e3e70f352d5c1edf981`. Pendiente de revisión humana. Ninguna propuesta sustituye un original.

### 15 de diciembre · Validación individual posterior a la comparativa

Tras el visto bueno a la comparativa, se prepararon los nueve MP4 individuales REV. 3 en GEEKOM (1280 × 720, H.264, 24 fps, 96 fotogramas por clip). Se comprobó la decodificación completa. La copia previa de archivos, placas y revisiones está en `backups/screening-before-v3-pass3`. El inventario `motion/comparison/v1/clips.sha256` corresponde al estado anterior. El inventario vigente es `motion/catalog/screening/SHA256SUMS`.

Los nueve clips servidos por HTTP con sesión y sus copias de Filebrowser coinciden con `motion/comparison/v1/pass3/screening/SHA256SUMS`. Se cotejaron las placas de ambos personajes, el manifiesto final, los 51 MP4 aprobados, las notas y las etiquetas. El estudio registraba 51 aprobados, 9 pendientes y 0 por corregir. Se actualizaron solo esos nueve individuales en Filebrowser. Los montajes por grupos conservan sus versiones previas.

### 15 de diciembre · GIF en Revisión y cinco correcciones REV. 4

- **Windows** — 11 pruebas correctas y 10 omitidas en `python -m unittest discover -s tests`. Sintaxis de JS correcta. Prueba simulada en Node de selección rápida, respuesta tardía, elección manual, fallo de imagen y cierre de sesión. Las 53 rutas distintas devolvieron una cabecera HTTP de tipo GIF. Sin comprobación visual en el navegador autenticado del usuario.
- **GEEKOM** — API probada en aislamiento y tras desplegar `7be8d21b6319` sobre `40cb1ed04c58`. Se verificaron la política de imágenes restringida a la ruta externa fijada, el control de acceso, las 60 fichas con pasos en español e inglés y las 1.324 opciones del selector. 16 coincidencias de movimiento, 21 variantes y 23 referencias parciales. La revisión de los medios de terceros corresponde al usuario.
- **Blender y vídeo** — Se reabrieron las diez escenas propias en CPU. Comprobados el bucle, los agarres, las máscaras y las posturas inmóviles a ambos lados de la plancha lateral. Verificados cinco MP4 de 96 fotogramas a 24 fps con FFprobe y decodificación completa, los SHA-256 de la API y de Filebrowser, y las placas utilizadas por el catálogo. Copia anterior en `backups/screening-before-v3-pass4`. Los 55 aprobados seguían en el manifiesto y en el catálogo, con cinco pendientes. Sin cambios en notas ni etiquetas.
- **Comprobación de movimiento** — Se decodificaron los 60 clips V3 y se midieron las diferencias de luminancia entre fotogramas por personaje. Los mayores saltos corresponden a los cambios de lado de 46 y 39. La menor variación se da en la plancha isométrica 45. Esta medición no valida la técnica ni compara poses con recursos externos.

### REV. 5 · 15 de diciembre · GEEKOM `83f2da798bea`

- **Windows** — 12 pruebas pasaron y 10 se omitieron con `python -m unittest discover -s tests`. JS validado con Node. Se simuló la selección de lado, la conservación de notas y velocidad, la aprobación conjunta y el avance por el filtro. Sin prueba de navegador con la sesión del usuario ni ejecución de CI.
- **GEEKOM** — Blender CPU reabrió 26 escenas, comprobó los ciclos y detectó una oscilación de brazos en la primera sentadilla isométrica. Se corrigió y se repitió el render. También se amplió el encuadre del curl tras detectar el borde superior sin margen. El lote final superó las comprobaciones de escenas, canal alfa, encuadre, formato y decodificación completa de 13 MP4 H.264 de 1280 × 720, 24 fps y 96 fotogramas.
- **Despliegue** — Copia preparada y probada sin red, cola vacía antes del cambio. Se verificaron las 13 huellas por HTTP con sesión, los archivos de Filebrowser y las placas desplegadas. Se contrastaron las notas, etiquetas y los 51 aprobados restantes con la versión anterior. Los nueve pendientes son 08, 17, 23, 33, 39, 46, 48, 49 y 53. Las tomas izquierdas adicionales no incrementan el recuento de ejercicios.
- **Recuperación** — Versión anterior `7be8d21b6319`. La carpeta `backups/rev5-83f2da798bea` contiene las rutas previas al intercambio y `backups/review-before-83f2da798bea.tar` conserva la copia independiente de revisiones. El lote verificado está en `motion/comparison/v1/rev5c`. Preservar las valoraciones posteriores antes de cualquier reversión.

### REV. 6 · 15 de diciembre · GEEKOM

- **Revisión** — Blender CPU verificó ocho escenas, dos personajes por toma. Se comprobaron los ciclos, el desplazamiento de las manos y la pausa del 23. Se revisaron fotogramas de los cuatro MP4, con control de alfa, encuadre y decodificación completa de 96 fotogramas a 24 fps por vídeo.
- **Activación privada** — Se verificaron por SHA-256 los cuatro vídeos en las rutas de la API y Filebrowser, y los 208 archivos de escenas y placas. Se conservaron las notas, etiquetas y 57 aprobaciones. El catálogo del servicio y la selección final coincidían. Quedaron pendientes 17, 23 y 39. Sin prueba de navegador con sesión del usuario.
- **Recuperación** — Originales en `backups/screening-before-v3-rev6` y nuevos archivos en `motion/comparison/v1/rev6`. Conservar valoraciones posteriores si se revierte. Los servicios siguen en `83f2da798bea`.
- **Montaje futuro** — Se probó la pausa del curl sin red en un contenedor aparte. El WebP duró 4000 ms y la escena de rutina se decodificó con 96 fotogramas en cuatro segundos. El ajuste de la galería y el montaje largo aún no está desplegado.
- **Windows** — 14 pruebas pasaron y 10 se omitieron con `python -m unittest discover -s tests`. Sin ejecución de CI. Se contrastaron las diez propuestas de ampliación con el índice privado de GEEKOM.

### REV. 7 · 15 de diciembre · GEEKOM

Solo el ejercicio 17. Blender CPU verificó la flexión de la rodilla inferior, la extensión de la superior y la estabilidad de pies y rodillas en ambos personajes. Revisión visual en cuatro instantes y decodificación completa del MP4 de 96 fotogramas. SHA-256 verificado para las 50 placas y las dos escenas, el vídeo de la ruta de la API y su copia en Filebrowser. Se conservaron las notas y el manifiesto de 59 aprobados. Copia anterior en `backups/screening-before-v3-rev7`. Sin cambio de servicios ni prueba en la sesión del usuario.

### Ampliación 61–70 · 15 de diciembre · GEEKOM dd9657270f32

- **Inicio** — 60 de 60 aprobados, 17 incluido. Los vídeos activos coincidían con los finales por SHA-256, incluidas las tomas de lado izquierdo.
- **Producción** — Blender CPU, dos personajes por movimiento. Se ajustaron la esterilla y los toques de talón en la prueba de poses. Se repitió el puente con marcha para bajar el apoyo del tronco. El lote definitivo de `motion/comparison/v1/batch70b` pasó la comprobación de diez parejas de escenas, 700 placas RGBA y la decodificación completa de diez MP4 H.264, 1280 × 720, 24 fps y cuatro segundos. Se inspeccionaron fotogramas de los diez MP4.
- **Pruebas** — Windows, 15 pruebas correctas y 10 omitidas. En la imagen aislada se omitieron las nueve pruebas de `test_factory*.py`. En esa imagen se comprobaron por separado la correspondencia de las 70 referencias y las diez vistas WebP. Sin CI ni prueba en la sesión de navegador del usuario.
- **Activación privada** — Cola libre, copia verificada y Compose sin cambios. API y worker activos. Se comprobó `/ready` por LAN, HTTP 401 en la ruta privada sin sesión, huellas de las diez rutas de vídeo y Filebrowser, y 720 archivos de placas y escenas. Los 60 aprobados permanecieron intactos y los diez pendientes estaban fuera de la galería. La vista del curl dura cuatro segundos y el worker reconoce el segundo lado del puente.
- **Recuperación** — Imagen anterior `83f2da798bea`. Copia de revisiones, catálogo y manifiestos en `backups/batch70-dd9657270f32`. Preservar cualquier valoración posterior y aislar los nuevos clips antes de volver al catálogo anterior. No hubo cambios de esquema, red o permisos de base de datos.

### Enero 2027 · comprobación del 16 de diciembre

- GEEKOM produjo dos sesiones de 900 s y cuatro verticales de 32 s. Se verificaron la decodificación completa, la huella del flujo de imagen y los 142 segmentos de locución. La correlación mínima por pieza entre voz limpia y MP4 fue de 0,72 a 0,75. La voz ocupó 243 s en piernas y 251 s en brazos. Este control detecta ausencias y desfases, sin certificar la inteligibilidad. Mezclas de −15,8 a −15,7 LUFS y picos entre −2,1 y −1,1 dBTP.
- YouTube confirmó privacidad al subir cada pieza. En la consulta posterior las seis figuraban públicas, en HD, con pista manual española disponible y ambas miniaturas largas instaladas. No se modificó la visibilidad durante la comprobación. El estado editorial interno sigue en borrador hasta revisar técnica, derechos y aprobación por huella.
- La propuesta G01 de la PR 13 coincide con dos Full Body existentes. La receta local dura 900 s e incluye sentadilla, remo, flexión de pared, press y puente. Están aprobados. Silla, gemelos y flexión en pared ya tienen Shorts. Para evitar repetirlos se propone una sesión de pie con silla, sin esterilla, y guiones nuevos antes de otra subida.
- Windows, 17 pruebas correctas y 10 omitidas. Sin CI para este lote.
