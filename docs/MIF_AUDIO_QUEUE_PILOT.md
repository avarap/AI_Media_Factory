# Localización de audio — piloto de cola AMF (18/12/2026)

Toni probó n8n 2.49.9 (cuatro workflows importados y movidos), qwen3.5:9b en 12 lotes seriales para Desde cero / Full Body, 117 cues, Kokoro af_heart real a 24 kHz mono y 901 segundos. 35 frases superaban el final SRT pero cabían antes de la siguiente. La pista inglesa se subió en Studio y figura Procesando; subtítulos y título/descripción figuran publicados. No equivale a aprobación de calidad o confirmación de publicación del audio.

## Nuevo bloque DRAFT
- `08_localize_audio.json`: workflow manual inactivo; confirmar, asignar ID idempotente nuevo, fuente y voz, pegar el JSON original de guion de voz del WF 05; configurar credencial Header Auth de AMF ya existente. No reutilizar el JSON fit: el worker coteja tiempos originales. El WF 07 consulta el UUID. No añadir al instalador inicial de cuatro flujos ni reimportar antiguos.
- Operación nueva `POST /v1/jobs/localize-audio` en la misma cola, no un endpoint disponible en la imagen actual. Catálogo inicial de una fuente y dos voces inglesas; sin rutas arbitrarias del workflow. Valida tiempos del SRT español, amplía ventanas hasta 1.2 s sin desplazar inicios ni invadir la siguiente frase; rechaza exceso residual. Mezcla voz, música y señales separadas, mide LUFS y pico real, conserva hashes. La música original ya tiene ducking español; revisar manualmente el resultado inglés y la alineación.
- El worker solo lee los originales mediante dos mounts read-only acotados del compose y guarda en el directorio por UUID/lease en production/exports. No escribe sobre el MP4, no publica. Estado DRAFT y bloqueos de revisión.
- No se ha conectado este WF al 05 ni añadido nuevos idiomas; primero validar operación real, luego enlazar salida del 05 sin copiar JSON y extender catálogo/idiomas. Traducción de metadata actualmente en el WF 04. Textos incrustados requieren render, no audio.

## Despliegue pendiente (no ejecutar sin revisión)
1. Revisar diferencia de rama, montar las dos fuentes y confirmar que son los stems exactos del render. Las rutas se basan en el inventario de Toni; el worker valida duración, no identidad semántica. Comprobar derechos y disponibilidad de voces.
2. En base aislada amf_test con migraciones 001–003, aplicar 004 dentro de transacción; probar enqueue duplicado/conflictivo, claim y resultado con API y worker reales. Revisar compatibilidad de imagen/lease y rollback antes de tocar projects.
3. Tras autorización y backup, actualizar imagen y compose y aplicar migración 004 en projects; importar únicamente 08 en carpeta nueva, sin activación. Para rollback: drenar trabajos nuevos antes de volver a binario anterior y conservar filas/artefactos; no eliminar constraint/filas a ciegas.
4. Ejecutar piloto desde WF, comprobar audio, escuchar y revisar manualmente. Exportar M4A por ruta resultante, conservar manifiesto. No publicar desde n8n.

Pruebas de esta rama: Python con TTS simulado y FFmpeg real sobre pistas sintéticas (no Kokoro real), validación del contrato Pydantic y Node para grafo/confirmación. Sin conexión real a DB, n8n ni GEEKOM, sin migración aplicada. Mantener PR DRAFT.

## Corrección de señales (18/12/2026)
El inventario real reveló dos stems distintos (`timer.wav` y `chimes.wav`). Los mezcladores de Desde cero y Enero usan `timer.wav` como pista de efectos final. El registro del piloto apunta ahora a `timer.wav` (la clave interna `chimes` se conserva por compatibilidad). La mezcla inglesa manual anterior usó `chimes.wav`; regenerar desde la misma voz con `timer.wav` y revisar sincronía antes de sustituir en Studio. No se ha comprobado el montaje de las ediciones Reto-21 ni se ha desplegado esta corrección.
