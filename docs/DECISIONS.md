# Registro de decisiones — AI Media Factory

Fecha de revisión: 2026-12-18 (Europe/Madrid). Complementa BACKLOG.md (tareas) y CURRENT_STATE.md (evidencia y handoff). Solo las decisiones aprobadas explícitamente se marcan DECIDIDA. Los pendientes son propuestas o puertas de validación, no autorizaciones de ejecución. Registrar fecha, responsable, alternativa, evidencia y consecuencia cuando cambien.

## Decididas
| ID | Decisión | Motivo / consecuencia |
|---|---|---|
| D01 | Muscle In Frames en español tiene prioridad editorial; no escalar doblaje inglés ni otros nichos mientras se valida retención. | Mejorar inicio, títulos, miniaturas y contenidos originales antes de aumentar volumen. |
| D02 | Reducir textos incrustados en vídeo; preparar un HUD mínimo como piloto opt-in. | Reutilizar imágenes para idiomas y ganar legibilidad; PR #42 pendiente de render real y revisión. |
| D03 | n8n orquesta mediante API/cola común; credenciales quedan en n8n; investigación YouTube mediante OAuth de solo lectura. | Evitar claves duplicadas y servicios innecesarios. No guardar tokens en repo. |
| D04 | Fusionar PRs de este repo solo tras pruebas pertinentes, revisión y checks obligatorios; despliegue y publicación requieren autorización separada. | Mantener main estable y aprobación humana. |
| D05 | QA técnica no equivale a aprobación editorial/derechos/técnica del ejercicio. | Mantener DRAFT hasta que se revisen los bloqueos. |

| D06 | Público de todas las edades, segmentación por nivel, no edad. | Captura demográfica inicial limitada; no cambiar estrategia por primeros días. |
| D07 | Incorporar una tirada de Shorts de microrretos y HUD moderno limpio. | Primer movimiento inmediato, una llamada a la acción, reutilizar animación propia. Duración 10–20 s y variantes Challenge/Timer/Follow Along son propuestas de piloto, no aprobación de publicación. |

| D08 | Automatizar al máximo la producción desde Estudio con n8n y cola existentes; uno/dos orquestadores según convenga. | Tópicos y rutinas editables, duplicables y archivables, perfiles HUD seleccionables y preview; no Docker manual por pieza. Priorizar microrreto en español; sin auto-publicar. |
| D09 | Toni confirma (19/12/2026) que dispone de permiso/licencia para usar los modelos base de Meshy (personaje V5 / Short curl). | Desbloquea la verificación comercial de Meshy para los assets V5; mantiene obligatoria la revisión técnica/editorial humana y la limpieza de la descripción pública del Short antes de nuevos lotes. |

## Pendientes de decisión o validación
| ID | Pendiente | Recomendación / criterio de cierre | Responsable |
|---|---|---|---|
| P01 | Consolidar workflows n8n (PR #43). | Importación 04–09 confirmada (18/12, 49 anteriores intactos, seis nuevos inactivos). WF 09 OAuth real confirmado; pendientes carpeta, traducción y API/worker; archivar solo versiones reemplazadas tras validación. | Toni / ChatGPT |
| P02 | HUD mínimo (PR #42). | Renderizar muestra real, comprobar lectura móvil y TV, temporizadores, descansos y SRT; decidir si sustituye la plantilla actual. | Toni |
| P03 | Destino de la versión inglesa. | No subir aún ni sustituir vídeos existentes; validar audio v3, derechos y sincronía; decidir canal EN separado frente a pista y metadatos localizados cuando se apruebe vídeo maestro neutral. | Toni |
| P04 | Inicio activo y plantillas de retención (PR #41). | Validar muestra y comparar métricas orgánicas de piezas nuevas; priorizar incremento CTR y retención frente a volumen. | Toni / ChatGPT |
| P05 | Fuente y uso de investigación. | OAuth manual probado con salida JSON válida. Decidir cadencia y almacenamiento solo tras revisar condiciones de API; no activar ranking derivado sin permiso aplicable. | Toni / ChatGPT |
| P06 | Automatización de audio/producción y retirada de antiguos flujos. | API/worker en aislamiento, idempotencia, QA y rollback; demostrar ciclos recuperables antes de automatizar. | ChatGPT / Hermes |
| P07 | Derechos y revisión de ejercicios, audio y modelos. | Confirmar licencia comercial y revisión profesional/humana antes de marcar READY y solicitar publicación. | Toni |
| P08 | Promoción y gasto. | No ampliar campañas ni contratar servicios sin decisión explícita y métricas orgánicas separadas. | Toni |

No se presupone que los PRs pendientes hayan sido fusionados ni que las pruebas reales hayan pasado. Revisar estado en GitHub y evidencias antes de cerrar decisiones.
