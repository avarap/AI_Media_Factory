# Muscle In Frames — localización de YouTube (18/12/2026)

## Objetivo y alcance
Un único vídeo y canal, con pistas de audio, títulos, descripciones y subtítulos localizados. No duplicar el render ni los workflows por día o idioma. Piloto inglés en un largo ya existente, después valorar otros idiomas. Los textos incrustados en las imágenes continúan en español; en futuros renders usar HUD neutral/bilingüe o una composición localizada cuando aporte valor.

Los dos workflows son manuales y se importan inactivos. Usan Ollama local GEEKOM, modelo gemma4:12b según perfil actual de Hermes (no requieren tokens de Codex ni Claude). La dirección interna http://geekom-ollama:11434 debe resolverse desde el contenedor n8n; comprobar en la red Docker antes de ejecutar. Si no resuelve, configurar el endpoint interno de confianza correspondiente, nunca exponer Ollama públicamente. No se escriben DB, credenciales, cola ni YouTube. No activar cron.

## Paso a paso — n8n
1. Descarga los JSON de [04_translate_metadata](../infra/workflows/n8n/04_translate_metadata.json) y [05_translate_subtitles](../infra/workflows/n8n/05_translate_subtitles.json).
2. n8n > carpeta MuscleinFrames > Create workflow > menú del editor > Import from File. Importa uno por uno y guárdalos sin publicar/activar.
3. En **Datos del vídeo** de Metadata, pon un ID de trabajo único, locale `en`, título y descripción originales en español y, si procede, atribuciones musicales en `credits` (sin duplicarlas en description). Ejecuta manualmente. El nodo final entrega en Binary el JSON de título y descripción; descargar y revisar antes de usar.
4. En **Datos del vídeo** de SRT y guion de voz, pon el mismo ID e idioma, duración real del vídeo en segundos, y pega el contenido del SRT original. No usar la duración aproximada: para 15:01 usar la duración real verificada. Ejecuta manualmente y descarga los dos resultados de **Descargar archivos** (uno por item en Binary): `ID.en.srt` y `ID.voice.en.json`.
5. Revisar IDs, timestamps, pronunciación y significado de cada indicación de ejercicio; el modelo no demuestra corrección semántica. Límite 180 cues sin solapamiento, 500 caracteres por cue de origen. Si supera el límite, separar por bloques conservando tiempos absolutos y revisar la posterior unión antes de subir. Si bloquea por formato/ID/URL, corregir la entrada o la traducción, no saltar validaciones.
6. Idiomas adicionales habilitados para texto: `fr`, `de`, `pt`, `it`. Solo inglés en el piloto de audio.

## Voz inglesa offline (paso manual, sin render)
El JSON de voz es un contrato de cues, NO un audio. El CLI de abajo reutiliza el cargador Kokoro del largo. Ejecutarlo en el entorno Python existente de producción con numpy, onnxruntime, kokoro-onnx y biblioteca local autorizada. Elegir voz inglesa instalada y verificar licencia de voz/modelo. `af_heart` es un ejemplo, no una confirmación de disponibilidad. Ruta de biblioteca y plan: sustituir por las rutas reales.

```bash
python -m channels.MuscleInFrames.longform.localize_voice \
  --plan /ruta/ID.voice.en.json \
  --library /ruta/biblioteca-kokoro \
  --voice af_heart \
  --out /ruta/ID.voice.en.wav
```

El CLI conserva el reloj, produce WAV mono PCM 24 kHz de duración completa y rechaza cues que no caben; abre el destino sin sobrescribir. Si falla por duración, acortar la frase sin alterar el significado ni los tiempos, revisar el SRT correspondiente y repetir. No acelerar a ciegas ni recortar palabras. Esta salida contiene SOLO narración. Mezclar con las pistas originales separadas y autorizadas de música y chimes, usando el compositor/FFmpeg y niveles del original (no usar el audio español completo como fondo: duplicaría la voz). Verificar con ffprobe duración/sincronía, escucha completa y ausencia de voz española, clipping o pérdida de avisos. Exportar una pista final de audio compatible con Studio. Si no hay stems disponibles, recuperar el proyecto fuente; no mezclar con la voz española.

## YouTube Studio — manual
Abrir el vídeo original > Idiomas > Añadir idioma > Inglés. Introducir título y descripción revisados, subir SRT manual y la pista final de audio inglesa aprobada. Previsualizar con inglés seleccionado y comprobar toda la rutina. Mantener el español como idioma original. La traducción no modifica los rótulos incrustados. No subir vídeo duplicado ni publicar nuevos medios desde n8n. Miniatura localizada opcional si la función está disponible.

## Prueba de aceptación / siguiente integración
- [x] Cuatro pruebas Node con respuestas Ollama simuladas; grafos manuales/inactivos, límites, URLs, créditos, SRT inmutable, lotes y rechazo de IDs duplicados.
- [x] Dos pruebas Python con TTS simulado: posición, duración, no sobrescritura, rechazo de cue demasiado largo.
- [ ] Importación real en la versión n8n instalada, prueba de ambos ejemplos y descarga de tres archivos.
- [ ] Inferencia local real y revisión bilingüe de un largo, validar la conectividad y modelo de GEEKOM.
- [ ] Kokoro real con voz inglesa autorizada, mezcla de stems, escucha y control de duración. Aprobar manualmente.
- [ ] Registrar piloto; integrar traducción y audio como operación parametrizada del worker existente (V03/H06/H09), después automatizar la generación de DRAFT, no un workflow por vídeo ni idioma. No inventar endpoint de ejecución: validar contrato del worker antes de conectarlo.

Pruebas reproducibles desde la raíz:
```bash
node --test tests/test_n8n_translation.js
python -m unittest discover -s tests -p test_localize_voice.py -v
```

Referencias técnicas: [Ollama generate](https://docs.ollama.com/api/generate), [n8n Convert to File](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.converttofile/), [YouTube audio multilingüe](https://support.google.com/youtube/answer/13338784).

## Incidente GEEKOM 18/12/2026 — lotes secuenciales
El piloto `desde-cero-full` (901 s, 117 cues, 12 lotes) alcanzó Ollama, pero varias peticiones terminaron en HTTP 500 tras exactamente 180 s y se cancelaron; `/api/tags` devolvió 200 después. La ejecución mostraba HTTP batching=1, intervalo=1000 ms, no una espera garantizada de la respuesta anterior. Causa probable: peticiones solapadas en un servidor con un slot; no se ha probado aún si un lote aislado también es lento. Los datos no prueban OOM.

Cambio: Loop Over Items (batch size 1, sin reset), salida loop → Ollama local → retorno al Loop; salida done → Validar y reconstruir SRT → Descargar archivos. Timeout de 600000 ms por petición, sin batching HTTP. Mismo modelo y validaciones. No publicar ni activar.

Para el workflow existente, editar conexiones en n8n sin reinstalar ni tocar Datos del vídeo: eliminar conexión Preparar lotes → Ollama local y Ollama local → Validar; insertar Loop Over Items y conectar como arriba, borrar el placeholder Replace Me y ajustar Options de Ollama local. Ejecutar el flujo completo. Revisar 12 respuestas y 117 cues, ambos archivos; si falla un lote aislado, medir inferencia y revisar logs antes de cambiar modelo. No asumir que el aumento de timeout resuelve una inferencia bloqueada. Pendiente prueba GEEKOM; las pruebas Node verifican la estructura, no ejecutan n8n.

## Configuración editable (PR #34, 18/12/2026)
Evidencia real suministrada por Toni: Qwen3 4B Instruct produjo 11/12 lotes estructuralmente válidos (107/117 cues, 176 s de duración acumulada de las peticiones; lote 2 truncado). Qwen3.5 9B, con Loop Over Items tamaño 1 y timeout 1800000 ms, completó la cadena: 12 lotes, 2 archivos DRAFT. Se cotejaron los 117 IDs y timestamps del SRT original con el inglés, y los 117 textos y tiempos del plan de voz con el SRT traducido: coincidencia exacta. No es aprobación lingüística/fitness ni evidencia de audio sintetizado. No se versiona el export ni el contenido privado.

La versión de esta PR cambia el modelo por defecto a `qwen3.5:9b` y añade el nodo Edit Fields `Configuración` antes de `Datos del vídeo`. Los valores operativos se leen y validan en Preparar lotes; no editar JavaScript para modificarlos. El timeout por solicitud se toma de cada lote; la secuencialidad se mantiene fija a 1. El timeout inicial de 600000 ms es una propuesta no probada en GEEKOM: para reproducir el piloto, poner 1800000. El idioma único y SRT siguen en Datos del vídeo.

| Campo | Tipo | Por defecto | Límite |
|---|---|---|---|
| model | String | qwen3.5:9b | allowlist de los modelos locales instalados observados |
| batch_size | Number | 10 | 1–10 |
| temperature | Number | 0 | 0–1 |
| num_ctx | Number | 4096 | 2048–16384 |
| num_predict | Number | 1800 | 128–4096, inferior a num_ctx |
| timeout_ms | Number | 600000 | 10000–1800000 |

Migración segura: descargar los dos archivos generados desde el nodo Descargar archivos antes de editar. Guardar export privado del workflow. Para probar la versión nueva, importar el JSON de esta PR en un workflow aparte inactivo con nombre distinto (no usar instalador para sobrescribir); introducir el SRT del original y job_id/duración/idioma. Alternativamente, sobre una copia del workflow existente: insertar Configuración entre Inicio manual y Datos del vídeo con los campos de la tabla, copiar los códigos de Preparar lotes y Validar y reconstruir SRT del JSON de repo, quitar batching HTTP y fijar Timeout en modo expresión `={{ $json.timeout_ms }}`. Mantener Loop Over Items con batch size 1. No publicar. El mensaje de error identifica lote, IDs y motivo de fin para el diagnóstico.

Pruebas locales: 7/7 Node (incluye configuración inválida, propagación y diagnóstico) y 3/3 Python installer. Pendiente repetir la prueba real con el nuevo nodo. El workflow sigue siendo monolingüe por ejecución; fallback automático, reintentos selectivos, resultados persistentes, pt-BR y selección múltiple son siguientes incrementos, no campos ficticios. Extender patrón de configuración a metadata, largos y Shorts en sus PRs, no duplicar flujos ni introducir parámetros sin uso.
