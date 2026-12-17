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
