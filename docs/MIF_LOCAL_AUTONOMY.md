# Muscle In Frames — operación local (Hermes, ComfyUI, VoiceStudio)

Objetivo: que Hermes opere producción cotidiana en GEEKOM sin depender de sesiones ChatGPT; las IA externas mejoran código y revisan excepciones. No instalar servicios duplicados ni inventar endpoints. Este es contrato de integración pendiente de comprobar en hosts, no despliegue.

## Inventario y descubrimiento (Hermes)
Leer AGENTS.md, BACKLOG.md, skills/shorts-virality/SKILL.md y dirección visual. Confirmar servicios existentes con docker ps --format '{{.Names}} {{.Image}} {{.Ports}}', free -h, df -h. Identificar ubicación y documentación de Hermes, ComfyUI y VoiceStudio mediante config autorizada sin volcar variables de entorno ni tokens. Probar solo URLs LAN explícitamente configuradas; no escanear red, no abrir puertos, no acceder a credenciales. Registrar versiones, endpoints no sensibles, capacidades y licencias. No asumir que VoiceStudio tiene API pública ni que ComfyUI corre en GEEKOM. Atlantis GPU opcional.

## Contrato de etapas
| Etapa | Responsable | Entrada | Salida |
|---|---|---|---|
| PLAN | Hermes + Ollama | métricas, catálogo, skills | brief JSON validado |
| VISUAL | Blender / ComfyUI opcional | brief, workflow aprobado | placas/recursos con hash y licencia |
| VOICE | VoiceStudio | locución ES segmentada, perfil de voz validado | WAV por frase, duración, modelo y licencia |
| ASSEMBLE | worker Python/FFmpeg | placas, audio, timeline | MP4 + SRT + thumbnail + manifest |
| QA | worker + Toni/profesional | artefactos y hash final | DRAFT, bloqueos explícitos; READY solo aprobación válida |
| FEEDBACK | Hermes | métricas Studio autorizadas/importadas | hipótesis siguiente lote |

n8n coordina, PostgreSQL guarda estados y métricas en esquema existente ai_media_factory. No crear otro scheduler sin comprobar el actual. Workers deterministas, Hermes decide únicamente sobre briefs y tareas permitidas; no comandos arbitrarios procedentes de JSON. No publicar ni programar subida. No acceder a producción DB sin autorización; pruebas en DB desechable.

## Adaptadores: requisitos antes de escribir cliente
VoiceStudio: obtener contrato real (ruta, método, formato, límites, voz ES, error, licencia), sintetizar frase de prueba autorizada, medir duración con ffprobe, validar WAV no vacío, cache por texto+modelo+voz+parámetros+versión. Si no hay API, acordar exportación manual/CLI soportada; no suponer /tts.
ComfyUI: comprobar workflow API exportado y nodos instalados; validar modelo/licencia, ejecución de prueba de imagen privada, job id/estado/timeout, output en directorio aislado, seed y hash. No asumir endpoints hasta confirmar versión. No bajar modelos ni gastar sin autorización.
Hermes: trabajar desde checkout limpio, solo tareas acotadas, leer manifest y checklist. Si servicio falla, registrar BLOCKED, máximo dos reintentos para error transitorio, no crear vídeos sin audio o assets correctos. No promover artefactos a READY. Mantener logs sin secretos.

## Handoff para Hermes (copiar a sesión local)
Actúa como operador local de Muscle In Frames. Lee reglas y skills versionadas. Empieza por inventario de solo lectura y contratos reales de VoiceStudio/ComfyUI; no despliegues ni modifiques producción. Comprueba recursos de GEEKOM y Atlantis si autorizado. Genera brief original candidato de 25 s a partir del catálogo aprobado y dirección visual. Tras autorización de prueba, genera muestra privada de voz y referencia visual; registra tiempo, versión, licencia y hash. Si no hay acceso o contrato, devuelve bloqueo concreto. No publiques, no compres, no leas credenciales. Trabaja en rama exclusiva según AGENTS y entrega evidencia sanitizada.

## Criterios de autonomía
A1: contratos reales y muestras locales de voz/imagen con procedencia. A2: un Short privado reproducible con manifiesto, subtítulos y validación técnica. A3: tres ejecuciones consecutivas sin intervención externa salvo aprobación humana, sin duplicados y con errores recuperables. A4: métricas importadas y siguiente brief basado en datos. No declarar autonomía antes de demostrar A1–A4.

Estado 17/12/2026: propuesta versionada; no acceso a LAN, no contacto efectivo con Hermes, no pruebas de servicios ni activación de automatización. Dependencia: revisión PR #15 y aprobación QA. Próxima acción: inventario local y prueba aislada de contratos, en paralelo con selección de Shorts.

## Operador de borradores · 17/12/2026

[Auditoría y selección de modelo](benchmarks/hermes-bootstrap.md). Prueba sin servicios nuevos, en checkout revisado y temporal dentro del contenedor Hermes. Usar su intérprete Linux desde la raíz del repo. El directorio de estado debe ser privado, local y exclusivo del operador.

```sh
PY=/opt/hermes/.venv/bin/python
STATE=$(mktemp -d)
"$PY" -m unittest discover -s tests -p test_hermes_draft.py
"$PY" -m factory.hermes_draft config/hermes/short.json --state "$STATE"
"$PY" -m factory.hermes_draft config/hermes/routine.json --state "$STATE"
```

Asignación manual por ID. Conservar STATE para reanudar. Para uso permanente se necesita un directorio autorizado en volumen persistente. El operador lee la skill desde el checkout y verifica que ID y nombre coincidan con el catálogo vivo. Solo acepta los cuatro campos de los ejemplos. Perfil y prompt en config/hermes deben proceder de una revisión de confianza. El proceso de inferencia recibe un HOME temporal, sin credenciales heredadas, y aborta si Hermes habilita herramientas. Solo se admite texto editorial, nunca órdenes.

- Short devuelve brief. La ruta custom actual compila rutinas largas y no sirve para Shorts.
- Routine genera además timeline de imagen y voz con el compilador del Estudio y request para el worker. El gancho queda como propuesta separada. Tras autorización en pruebas, adaptar el patrón de infra/workflows/n8n/01_enqueue_demo.json para enviar solo request a POST /v1/jobs/custom. Conservar la clave al reintentar, consultar GET /v1/jobs/{job_id} como en 02_job_status.json. Detener ante 409. No importar ni activar automáticamente.
- Estado por ID en JSON con reemplazo atómico y bloqueo local. RUNNING interrumpido consume intento. Repetir el mismo comando recupera DRAFT o agota dos intentos en total. Ante FAILED revisar reason, resolver la causa y asignar ID nuevo tras comprobar duplicados. Si cambia la entrada se exige otro ID. Este bloqueo no sustituye al claim distribuido H06.
- Antes de activar en producción, obtener autorización, respaldar configuración y estado afectados en almacenamiento privado, verificar restauración y fijar SHA revisado. Probar primero H09 en entorno aislado. Revertir desactivando el disparador autorizado y restaurando versión y configuración anteriores. Conservar los estados para reconciliar trabajos en curso. Sin escritura directa en PostgreSQL.

Evidencia GEEKOM, base 3826c38 más cambios de esta rama en clon temporal. Seis pruebas Linux correctas de validación, catálogo, exclusión, recuperación, límites y rutina. Ejecución real de generate con cada JSON y segunda lectura idéntica en el mismo directorio. Ambos DRAFT al primer intento, rutina de 440 s. No se verificó reinicio de contenedor ni persistencia en volumen. Windows ejecutó una prueba y omitió cinco específicas de Linux. Sin CI observada, envío, render, QA de medios ni publicación. A1–A4 pendientes.
