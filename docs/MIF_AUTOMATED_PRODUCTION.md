# Producción casi autónoma desde Estudio y n8n

Decisión Toni 18/12: uno o dos orquestadores según convenga, nunca uno por vídeo. Estudio es la entrada editorial; n8n orquesta y la API/cola PostgreSQL existente es la única entrada de ejecución. No ejecutar Docker por pieza ni montar el socket Docker en n8n. Automatizar hasta borrador revisable; difusión pública requiere aprobación humana separada.

## Primer entregable P0
- Plantilla wall-cta-v1: «Haz tres flexiones de pared», 12 s, español, HUD mínimo vertical, placas propias de pared y Kokoro. Es una hipótesis de retención, no garantía viral.
- Estudio: Generar un Short → seleccionar plantilla → encolar → Producciones → Ver/Descargar. n8n WF 10 llama al mismo POST /v1/jobs/short; WF 07 consulta estado. Un único worker renderiza mediante factory.wall_short --final-only, sin diagnóstico ni n8n esperando un WAV. Snapshot de plantilla e idempotencia, carpeta exclusiva por lease, QA/hash, DRAFT no publicable.
- No se ha desplegado. Render real aislado de wall-cta-v1 confirmado por Toni el 19/12 (12 s, 288 cuadros, DRAFT, voz ef_dora; hash en CURRENT_STATE). La revisión visual/sonora, licencias y el recorrido API/cola aún no se han validado. Requiere migración 005 después de 004, backup y validación amf_test, build de imagen existente, prueba de worker con biblioteca/voz reales y comprobación del HUD/sincronía. Solo después importar WF 10 como inactivo, seleccionar credencial AMF local y validar entrada desde ambos canales. No importar de nuevo 04–09. No habilitar cron, publicar o archivar antiguos todavía. No tocar el vídeo largo PR #42.
- Pruebas: 3/3 contrato/worker simulado, 5/5 TestClient con DB mock y módulo psycopg stub (sin PostgreSQL), 1/1 n8n JS, 1/1 wall final-only simulado, sintaxis JS/Python. No CI ni despliegue. Render, voz y licencias reales pendientes.

## Próximos incrementos (en este orden)
1. Revisar la primera preview real en Filebrowser; validar luego el recorrido privado completo desde Estudio; revisar gancho en segundo 0, HUD, movimiento, voz y CTA. Repetir con n8n y mismo identificador idempotente para comprobar deduplicación; no duplicar render. Medir duración y revisar errores. Después variaciones originales (sentadilla, botella, talones) priorizando placas técnicas aprobadas.
2. Biblioteca editorial persistente en PostgreSQL: tópicos editables (crear, editar, archivar); borradores de rutinas/Shorts versionados (crear, editar, duplicar, archivar). Archivar en vez de eliminar trabajos, hashes o vídeos existentes; solo borrar borradores sin referencias con confirmación. Web selecciona nivel, ejercicios, duración, idioma, voz, HUD y música permitida. Vista previa de ficha y timeline sin encolar; render provisional al solicitar preview, ver/descargar en Producciones. No almacenar tokens ni vídeos en DB. El piloto actual selecciona exactamente una plantilla allowlisted; no implementa aún CRUD, edición HUD independiente ni preview de rutina sin render.
3. Perfiles de HUD y guiones externos, seleccionables por formato y previsualizables; nuevas versiones no cambian trabajos existentes. Reutilizar biblioteca de movimientos y módulos de composición. Integrar reedición de largos/HUD tras prueba real; no repetir montajes manuales.
4. Hermés/n8n selecciona tópicos aprobados y propone briefs, validate editorial/QA, encola bajo calendario y cupo autorizados. PostgreSQL conserva estado, reintentos y artefactos; el Estudio es revisión y aprobación. Automatización de subida privada y publicación separadas sujetas a autorización.

## Límites
No garantía viral; comparar métricas orgánicas de piezas distintas cuando exista muestra suficiente. No segmentar por edad. Flujo de largos existente 06 y de Shorts 10 comparten API, cola y estado. Una sola actualización coordinada de API/worker tras pruebas; no pedir al operador comandos por cada vídeo.

## Estudio · rutinas y retos configurables

En Mi rutina, guardar conserva la selección en el almacenamiento local de ese navegador. Mis rutinas permite crear, abrir, duplicar o borrar y gestionar temas. Los cambios se guardan en la copia abierta al pulsar Guardar. Al borrar un tema se conservan las rutinas. No hay sincronización entre equipos ni aislamiento entre personas que compartan el navegador. Vista previa consulta POST /v1/jobs/custom/preview con sesión y devuelve el plan sin encolar. Muestra tiempos y miniaturas animadas. El vídeo final se revisa en Producciones.

WF06 acepta la clave opcional hud (classic o minimal). Minimal reduce los rótulos, conserva temporizadores, subtítulos y créditos. La opción afecta a rutinas personalizadas. Los originales conservan su diseño.

WF10 conserva las plantillas fijas. Para el reto editable seleccionar challenge-v3, exercise wall o squat, reps de 2 a 4, hud checks o counter, narration true para Kokoro ef_dora o false para ritmo solo. Un ciclo dura cuatro segundos y el cierre dos. Las señales se sincronizan al terminar cada repetición. El SRT se genera por separado. Cada combinación nueva requiere una clave de idempotencia nueva. Los dos workflows siguen inactivos y sin credenciales. Actualizar API y worker juntos antes de importar 06 y 10. Se usa la migración 005 existente. No hay subida ni publicación.

## Producciones y Filebrowser

Al abrir Producciones o pulsar Actualizar, la API indexa los MP4 en filebrowser/MuscleInFrames, incluidas subcarpetas. Solo lectura para usuarios autenticados del Estudio. Todos ellos podrán ver y descargar esos vídeos. Excluye ocultos, enlaces y archivos vacíos. Se agrupan copias por SHA-256 y se priorizan los trabajos completados que aparecen en la pantalla (historial completo). La primera lectura puede tardar. Los hashes se cachean en memoria hasta que cambien los archivos o reinicie la API. Una eliminación en disco desaparece al refrescar. No se crean trabajos, copias, aprobaciones ni filas en PostgreSQL. El reproductor descarga el archivo completo.

En la instalación GEEKOM actual, con la cola vacía y sin lanzar nuevos trabajos durante la actualización, ejecutar bash infra/scripts/upgrade-workouts.sh desde la raíz tras actualizar main. El script usa git archive del commit, verifica versión previa, construye la imagen, actualiza API y worker, comprueba el montaje y registra la versión. Ante fallo de las comprobaciones intenta restaurar ambos servicios. No aplica migraciones.

### Organización por idioma
Una carpeta por pieza y versión, por ejemplo Shorts/flexiones-pared-3/v1/. Usar reto.mp4, reto.es.srt, reto.en.srt y reto.en.m4a en la misma carpeta. El índice reconoce sufijos de idioma en SRT, VTT, M4A, WAV y MP3 por nombre. No inspecciona el idioma real ni pistas internas. No crea traducciones, carpetas ni copias. Mantener el WAV de instalación de Coach en la raíz hasta instalarlo.

Producciones mezcla ambos orígenes por fecha y pagina los metadatos en el navegador (10, 25 o 50). El resumen autenticado incluye todos los trabajos, sin modificar el límite de /v1/jobs para n8n. La primera lectura de Filebrowser sigue recorriendo el directorio completo.

### VoxCPM2 en GEEKOM, piloto de pared
Con VoiceStudio 0.5.7 y VoxCPM2 instalado, guarda un único perfil de diseño MIF-Coach-ES-01. En la LAN privada, ambos servicios deben verse por geekom-services-shared. Solo el worker recibe la clave mediante un montaje de solo lectura. El transporte HTTP interno requiere una red de confianza.

Con la cola vacía, ejecuta `bash infra/scripts/connect-vox.sh` como UID 1000. Introduce la clave API de VoiceStudio sin el prefijo Bearer en el prompt oculto local. Se guarda como voicestudio-client/token con permisos 0600 fuera de Git y Filebrowser. Usa --rotate para sustituirla. El script despliega y comprueba GET /profiles. Un error de perfil o de red tras la actualización no revierte la aplicación. La comprobación no sintetiza ni valida el timbre.

Estudio → Generar un Short → Flexión de pared → 3 → VoxCPM2 Español o English. Cada idioma crea un borrador de 12 segundos. Se conservan las opciones anteriores. El worker llama cuatro veces a POST /generate con el perfil y motor explícitos. Un WAV incompleto, silencioso o demasiado largo detiene el trabajo. Comprueba pronunciación, palabras omitidas, coherencia entre tomas y técnica antes de aprobar. El perfil de diseño puede sonar distinto de la primera muestra.

Para n8n usa `bash infra/n8n/install.sh --shorts-only --project-id PROYECTO --revision vox-v1 --apply`. Vincula la credencial Header Auth de AMF en Encolar DRAFT. En Parámetros indica confirm_enqueue=true, idempotency_key nueva por idioma, template_id=challenge-v3, exercise=wall, reps=3, narration=true, hud=checks y vox=es o en. El campo vox vacío conserva el funcionamiento anterior. El flujo manual devuelve el ID. Revisa el resultado en Producciones. No sube a YouTube.
