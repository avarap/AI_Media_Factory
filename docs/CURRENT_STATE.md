# AI Media Factory — punto de reanudación

Actualizado: 2026-12-17, después de las capturas de las 05:49 Europe/Madrid. Fuente de verdad: GitHub. Leer AGENTS.md, BACKLOG.md, este archivo y PRs abiertas al iniciar cada sesión. Este checkpoint describe evidencia observada, no promete ejecución futura.

## Estado guardado
- PR #15: borrador de integración QA worker; pruebas críticas todavía no ejecutadas según PR. No fusionar hasta evidencia y checks.
- PR #16: rama chatgpt/shorts-visual-local-20261217; estrategia, skills, prompts, configuración externa, autonomía local y este checkpoint. Pendiente revisión final/fusión.
- main: base observada de PR #16 c7991baef19237c6f2450167cec618b63aab5dcb; revalidar HEAD al retomar.
- Catálogo: 60 movimientos en Estudio según backlog; 61–70 renderizados en GEEKOM, revisión pendiente. No equiparar revisión visual a aprobación profesional.
- Studio: 5 largos y 11 Shorts públicos; 4 largos y 4 Shorts privados. No publicar ni cambiar visibilidad sin autorización.
- No hay acceso directo a LAN ni prueba reciente de Hermes/ComfyUI/VoiceStudio. No inventar endpoints. No se ha actualizado PostgreSQL con esta captura.

## Métricas
Snapshot estructurado: [2026-12-17 05:49](../channels/MuscleInFrames/analytics/2026-12-17T0549+0100.json), commit 1494fccfa01d1b37c694db298c67fd3c91cf17fc. Fuente: capturas de Toni, no API. Frente al 16/12 11:30: 142→186 vistas 48 h (+31,0%), 9→11 suscriptores (+22,2%), 38→75 audiencia mensual (+97,4%). Ventanas móviles y paneles con retraso; no son incrementos acumulados independientes. Datos históricos hasta 15/12: 138 vistas, 3,6 horas totales, 9 suscriptores netos. Horas válidas YPP desconocidas.

Shorts: 41 vistas, 17 interesadas, 0 likes y 0 suscriptores netos; 68% se quedaron viendo, 32% deslizaron; búsqueda 80,5%, feed 12,2%, páginas de canal 7,3%. Muestra pequeña; distribución escasa, no atribuir causalidad a estilo. Último largo: 33 vistas en 17h31m, CTR 2%, media 142 s sobre 901 s (15,8%). Dispositivos por tiempo de visualización agregado: TV 47,3%, móvil 40,2%; diseñar largos legibles en TV y Shorts con personaje grande y encuadre móvil. Promociones pausadas por verificación; no intentar eludirla ni pagar.

## Decisiones vigentes
- Prioridad: un Short de 100.000 vistas orgánicas como objetivo aspiracional; calidad y aprendizaje antes que volumen. Mantener largos.
- CORE/ANATOMY/HOOK: ensayar tres prototipos privados, no publicar duplicados. Explorar fuerza y movilidad +40/+50 como hipótesis basada en Investigación Studio, no demografía confirmada. Primeros briefs: silla/control de bajada, anatomía sentadilla, progresión flexiones en pared.
- Generación desde Estudio y n8n por la misma API/cola; Hermes+Ollama planifica, Blender controla movimiento, ComfyUI recursos visuales y VoiceStudio locución tras validar contratos reales. Prompts/config/recetas fuera de Python. Mantener QA y aprobación humana.
- No gastar, no desplegar ni publicar sin autorización, no leer credenciales. No afirmar monetización garantizada.

## Próxima acción concreta
1. Resolver PR #15: recuperar archivos exactos por conector si clone falla; ejecutar tests de QA/worker en entorno aislado, registrar comando/salida/dependencias; revisar checks y fusionar únicamente si lista.
2. Revisar PR #16 y este checkpoint; confirmar checks obligatorios antes de merge.
3. En GEEKOM, Hermes inventaría contratos y versiones de VoiceStudio/ComfyUI de solo lectura y entrega evidencia sanitizada (docs/MIF_LOCAL_AUTONOMY.md). En paralelo, preparar perfiles JSON/YAML y brief validable para un Short privado.
4. Integrar entrada Estudio/n8n idempotente sobre API existente; producir piloto privado con subtítulos y manifiesto, validar técnica y licencias.
5. Importar snapshot a PostgreSQL solo tras comprobar esquema y permiso, con deduplicación y sin inventar IDs. Recoger impresiones, curva retención, vistas interesadas y horas YPP en siguiente observación.

## Regla de checkpoint
Guardar al terminar cada bloque material y antes de agotar contexto: rama/PR, archivos, evidencia de pruebas reales, pendientes, decisiones, próxima acción y dependencias. Commit pequeño, push y enlace verificable; si falla escritura, guardar parche o artefacto disponible y declarar bloqueo. No hacer commits de mero latido cuando nada cambió. No incluir secretos, capturas privadas ni binarios pesados en repo público. No sobrescribir trabajo ajeno; si cambió HEAD, reconciliar. Cada agente actualiza su PR/registro; quien consolide actualiza este checkpoint sin borrar otros avances.

## Descomposición operativa
81 microtareas identificadas en [MICROTASKS.md](MICROTASKS.md), commit 2cf76d3a48cfcb1c5763ea985c85de56d7d146e7. 39 delegables por prompt con herramientas, 32 requieren ejecución/acceso y 10 intervención humana. Grafo de dependencias validado. Siguiente: A01/A07, B01 y G03/G09 en paralelo según permisos. No se han ejecutado estas tareas en esta intervención.

## Reconciliación de ramas — 17/12/2026
PR #15 ya fusionada en main, commit 685a59e593388dab7971a27ddc1c162c7be24153. Su backlog aún registra pruebas de servicio pendientes: no inferir que pasaron por el merge. Conservar worker y test de main y ambas ampliaciones del backlog. Revalidar A01–A06 contra evidencia actual; A07 sigue pendiente de checks/fusión #16. No ejecutar de nuevo una fusión ya realizada. Plantilla de microtareas: docs/prompts/MICROTASK_TEMPLATE.md.

## Arranque multiagente — 17/12/2026
PR #16 fusionada en main, commit 1718021b8aabcccf7d70fdfa325e00c8f4b7812c (A07 completada en lo relativo a fusión; no implica pruebas de servicios). Toni confirma que aún no tiene agentes coordinados. Bloque H añade 12 tareas: total 93, 42 P, 38 E, 13 H. Ver docs/AGENT_BOOTSTRAP.md y prompts CODEX_BOOTSTRAP/HERMES_BOOTSTRAP. Próximo H01 por Toni, luego H02/H03 en paralelo. ChatGPT puede continuar tareas independientes. No se ha conectado a LAN, activado n8n ni verificado ejecución de otros agentes.

## GEEKOM · 17/12/2026 · codex/hermes-draft

Base 3826c38, #5. [Resultados H03/H05](benchmarks/hermes-bootstrap.md). Clon anónimo temporal, Hermes Python + Gemma generaron JSON DRAFT. CLI aislada bloqueada por profile_mismatch. API accesible desde Hermes/n8n. VoiceStudio exige autenticación y ComfyUI está detenido. Siguiente paso: validar reanudación del operador aislado. Sin activación 24/7.
Seguimiento #5. factory/hermes_draft.py, factory/hermes_infer.py y config/hermes probados en clon temporal. Seis pruebas Linux correctas, una en Windows y cinco omitidas allí. Short y Routine en DRAFT al primer intento, relectura idéntica, timeline de 440 s. [Procedimiento](MIF_LOCAL_AUTONOMY.md). Siguiente acción H06, revisar claim y expiración existentes antes de H09. Requiere autorización para persistencia, programación y prueba de render. Sin cambios en producción.

## Actualización 17/12/2026 · codex/hermes-n8n · #5

PR #18 fusionada en 5590579. Backup previo en volumen privado. Checkout de ejecución fijado en 22469dc, script local sin acceso de herramientas del modelo y datos persistentes. Flujo único en MuscleinFrames, tabla MIF_Hermes_Drafts. Cron de Hermes cada cinco minutos. Ocho pruebas Linux correctas y piloto de 440 s DRAFT al primer intento, sin render ni publicación. [Procedimiento, contratos y reversión](MIF_LOCAL_AUTONOMY.md). VoiceStudio autenticado, ComfyUI de Atlantis disponible durante la prueba y GEEKOM bajo demanda. Siguiente paso B05/B06, revisión de derechos y prueba privada de medios. No se ha demostrado A1–A4 ni reinicio del host.
17/12 · codex/mif-wall-pilot desde 98a50ea. [Piloto privado](benchmarks/hermes-wall.md) MIF-pilot-001. Render de 20 s y QA n8n 208, subida privada única 213 y verificación 214. SHA en informe. Sin publicación pública. Rama manual en borrador, nodo YouTube deshabilitado y desconectado del disparador. Sigue pendiente sustituir el arranque manual del worker por la cola de AMF y revisar técnica y derechos antes de difusión.

## Actualización 17/12/2026 · feat/v5-male-short-curl
Base `f032c49`. Pipeline reproducible para personaje masculino V5 de 54 huesos (`channels/MuscleInFrames/blender/v5/build_meshy_rig.py`: soldado de costuras UV, 4 cadenas individuales de dedos por mano + `ForeArmTwist`, `Preserve Volume` + `CorrectiveSmooth`, máscara anatómica centrada `Biceps.R/L` con fibras `FlexUV` y agarre circular en «O» verificado) y Short coreografiado de 20 s dirigido por receta externa (`channels/MuscleInFrames/shorts/recipes/curl_v5_control.json`, `render_short_curl_20s.py`, `compose_short.py`).
Evidencia local (Windows + Docker `amf-blender:4.5.6` RTX 4080 CUDA y `amf-longform:v1` `--network none`): `Male-V5-Curl-Short20s.mp4` (`1080×1920`, `24 fps`, `480` frames, `20.0 s`, 27m28s) y Short `mif-short-curl-v5-001` en estado `DRAFT` (`publishable: false`, `4.64 MB`, SHA-256 `f5dc34b4b01ea807fc15c40dba3e7e3b04cb1fae937b057efb9d59860809876a`, voz Kokoro `em_alex` + música `Cipher.mp3` CC BY 4.0, decodificado `ffmpeg -xerror` y `ffprobe` verificados, sin solapamiento de textos y con corrección en vivo de codo pegado a costillas + supinación de muñeca).
Pendientes antes de `READY`/publicación: revisión técnica y aprobación humana del SHA-256 final y confirmación de licencia comercial Meshy para la malla base. Próxima acción: modelo femenino V5 reutilizando `build_meshy_rig.py` y el compositor `compose_short.py`.

## Consolidación en `main` y limpieza de ramas — 17/12/2026
Consolidados en `main` los 3 bloques V5 que quedaron en ramas secundarias tras PRs #22/#24/#27/#28: `channels/MuscleInFrames/blender/v5/male02/` (`3cf6ae6`, PR #24), `channels/MuscleInFrames/blender/experiments/curl_meshy03/` (`287c916`, PR #28) y `channels/MuscleInFrames/blender/experiments/male_hybrid01/` (`a57c05b`), además de PR #26 (`75016e2`) y PR #27 (`3cdd3d4`) ya fusionadas. Todas las ramas obsoletas locales y remotas limpiadas dejando únicamente `main`. Próxima acción: modelo femenino V5 y revisión técnica/licencia Meshy del Short `DRAFT` `mif-short-curl-v5-001`.

## 18/12 — recalibración editorial y guía Hermes
Base observada 2c8a910de6977125ed9f076cc6a7281f3e54bda5. PR #30 abierta DRAFT, pruebas críticas pendientes, no fusionar. Capturas 07:18–07:26: [snapshot](../channels/MuscleInFrames/analytics/2026-12-18T0726+0100.json); campaña activa, no atribuir todo a orgánico; panel YPP con corte 12/12, elegibilidad actual desconocida. [Plan actualizado](MIF_GROWTH_SPRINT.md#revisión-operativa--18122026-prevalece-sobre-calendario-anterior) prioriza inventario privado, oficina y largos legibles en TV, Shorts autónomos. [Guía Hermes](HERMES_USER_GUIDE.md) utiliza cron y n8n previamente demostrados, sin nueva instalación. Skills audience-analytics y production-monitoring extendidas. Pruebas de esta intervención: cotejo de rutas, JSON y documentación en main; no acceso LAN, CI de servicios, despliegue, escritura DB, envío de encargos o publicación. Próximo Toni: verificar MIF-DRAFT y colocar un encargo Short con ID nuevo; Codex: #30, pruebas offline y cola común; ChatGPT: revisar evidencia y métricas 24/72 h. No sobrescribir avances concurrentes.

## 18/12 — PR #30: conflict reconciliation and regression test
Merged main cd43d8c35482f4ea7dc2e1f6e98150ab2409f757 into PR #30 branch (not into main), preserving #31 and original renderer/test changes. Exact branch source and test copied to isolated Python 3.12.16 scratch; `python -m unittest discover -s tests -p test_wall_final_only.py -v` passed 1/1; `python -m py_compile factory/wall_short.py tests/test_wall_final_only.py` succeeded. Mocked orchestration only: no FFmpeg/plates/Kokoro validation or GEEKOM access. Keep PR DRAFT until real offline render with authorized assets, full decode and SHA verification. Next: run final-only in isolated work directory following docs/benchmarks/hermes-wall.md, without WAIT_FOR_N8N=1; do not activate upload. Then integrate queue adapter. No publication or deployment.

## 18/12 — auditoría n8n y reto 21
Export privado analizado estáticamente: 45 workflows (39 MIF; 1 activo), 19 subidas del mismo grafo. [Plan de consolidación y contrato](MIF_N8N_CONSOLIDATION.md), reutiliza V03/H06/H09. PR #30 ya figura fusionada en c77c530124996335bbf9152db42fd40c57a6366f; no inferir render real del merge. Sin conexión a n8n ni cambios de ejecución/creds/visibilidad. Próximo: inventario de piezas/recetas y un dispatcher privado genérico con dry-run. No versionar export ni archivar flujos antes de piloto.

## 18/12 — piloto de localización MIF
Dos WFs parametrizados de traducción de metadata y SRT/guion en Ollama local, y CLI de narración inglesa Kokoro. 4/4 pruebas Node con respuestas simuladas y 2/2 Python con TTS simulado pasaron en scratch. No se probó importación, Ollama/Kokoro reales, mezcla, n8n en LAN ni YouTube. [Guía y aceptación](MIF_TRANSLATIONS.md). Mantener DRAFT; siguiente: probar importación y un largo con stems autorizados, luego conectar al worker existente.

## 18/12 — lote n8n inicial en PR #33
Toni confirmó CLI 2.49.9 (sin --folderId), export de 45 flujos, contenedores n8n/AMF/Ollama y modelo gemma4:12b instalado. API y Routine comprobadas en dd9657270f32. [Instalador](../infra/n8n/README.md) incluye 4 flujos manuales inactivos (metadata, SRT, largo, consulta estado). Preflight de colisiones, backup local, comprobación posterior; destino de carpeta manual. 3/3 tests Python de manifiesto/colisiones/verificación, 2/2 Node de contrato y bash -n pasaron en scratch. No ejecución de CLI real, endpoints o importación; no cambios en servidor ni publicación. Siguiente Toni: ejecutar dry-run en copia de PR, después importación explícita y validar conectividad. Mantener PR DRAFT, completar Shorts/QA/audio/subida e inventario antes de retirar antiguos.

## 18/12 — WF 05 batch integrity (#6)
Base d8d2752f2f41e815bc8abe28c03ed583a114ae76. Branch chatgpt/mif-srt-batch-integrity-20261218. Reject responses containing cue IDs from another batch even when global IDs match. Direct isolated JavaScript execution: valid two-batch response accepted, swapped IDs rejected (2 checks). Node regression suite and actual n8n/Ollama not run. Next: run `node --test tests/test_n8n_translation.js`, validate real workflow, then design reviewed handoff to WF 08. No deployment/publication.

## 18/12 — QA del audio inglés manual (#6)
Base observada `1ac0884a4f1a10742ce179dbbf872ce9523759e3`; rama `chatgpt/mif-localized-audio-qa-20261218`. Toni ejecutó mezcla de voz + música 0.36 + timer.wav en GEEKOM, generó v2 AAC estéreo 48 kHz, 901 s, stems 900 s, 16.79 s; sin escuchar ni cotejar MP4. Añadido CLI de QA de solo lectura y comprobación estricta del stream de vídeo en el paquete. 8/8 Python con FFmpeg real y TTS simulado; 9/9 Node WF 04/05/08, incluyendo regresión de lotes de #37. Pruebas en scratch, no LAN, no n8n/Kokoro real ni despliegue/Studio. Próximo Toni: ejecutar QA v2 contra MP4 exacto siguiendo docs/MIF_AUDIO_QUEUE_PILOT.md y escuchar; después piloto de cola en DB aislada, antes de conectar WF 05 → 08. Mantener DRAFT y no publicar.

## 18/12 — audio inglés v3, QA real y canonicalización (#6)
Base `4d533ac02d96b732f168002043b0ffdf8824618b`, rama `chatgpt/mif-canonical-video-duration-20261218`. GEEKOM v3: video `full.mp4` 900.000 s, AAC 900.000 s, delta 0.000 s, starts 0, AAC 48 kHz stereo, -15.9 LUFS, -3.7 dBTP, technical_pass true, sin fallos técnicos. SHA-256 audio `187410c1d729f8d8562be358f926664dd38328b5aca791089fec3560ea8ceb80`; vídeo `39806eb29d37e3645207e1c58b91884baaddf301f9c747a5ec41cd898a480f78`. El último segundo de voz anterior midió -91 dB (volumedetect); v3 remezclada desde WAV originales +6.8 dB, limitador, 900 s, 19.07 s. Revisión humana, derechos y sincronía de stems pendientes. Paquete usa duración real previa a TTS, tolerancia acotada para plan, valida cues y comparte QA final, conserva manifiesto. 8/8 Python en scratch con FFmpeg 7.1.6, TTS simulado; no se ha probado cola/worker real. Próximo Toni: escuchar v3 con MP4 real, validar derechos. Próximo integración: piloto amf_test con API/worker antes de WF 05→08; sin despliegue o publicación.


## 18/12 — recalibración MIF por feedback de retención (G01/G05/G08, #6)
Base e763af4e47138bb19271b7a88e320d82a251d720; rama chatgpt/mif-retention-first-20261218. Snapshot sanitizado y política editorial, dos briefs DRAFT y CLI de prevalidación; generador Estudio arranca con marcha activa sin alterar duración. Pruebas aisladas Python 3.12.16/Pydantic 2.13.4: 4/4 test_editorial_growth.py y 6/6 test_hermes_draft.py; ambos briefs CLI aceptados únicamente como DRAFT. No se ha renderizado vídeo, verificado catálogo local, voz, QA visual ni ejecutado suite completa/CI. Requiere validar títulos/miniatura de verdad y poses con material propio. Próximo: piloto de largo y Short con placas aprobadas, revisión de imagen/voz y medición comparativa. Mantener publicación y despliegue desactivados.

## 18/12 — lote n8n revisado (V03/H06/H09, #6)
Base e763af4; rama chatgpt/mif-n8n-batch-research-20261218. Manifiesto 04–09 incluye WF 08 de audio y WF 09 de búsqueda YouTube OAuth GET, sin referencias locales de credencial. --revision permite lote paralelo, IDs deterministas y preflight sin sobrescribir. 4/4 Python de instalador, 11/11 Node de traducción/investigación simulados y bash -n en scratch; no importación real ni llamada YouTube. Próximo Toni: preflight e importación explícita de revisión nueva (infra/n8n/README.md), seleccionar credenciales localmente, probar WF 09 y traducción, mantener WF 08 sin encolar hasta API/worker compatibles; no activar ni archivar los anteriores hasta validar.

Registro consolidado de decisiones aprobadas y puertas pendientes: [DECISIONS.md](DECISIONS.md). PR #43, en borrador hasta prueba de importación real; no activar ni publicar.

## 18/12 — importación real n8n en GEEKOM (PR #43)
Toni ejecutó preflight y --apply de revisión 20261218-r2 desde worktree e93ecac, CLI 2.49.9. Salida comunicada: 49 workflows anteriores; backup privado creado; Successfully imported 6 workflows; Verified: 6 new inactive workflows; all previous graphs unchanged. Importación validada, sin publicar ni activar. No registrar ID de proyecto ni rutas privadas. Pendiente mover a carpeta, vincular credenciales locales y ejecutar WF 09 (OAuth GET), validar WF 05 y compatibilidad de API/worker antes de encolar WF 08; no archivar anteriores hasta validar. Evidencia: terminal aportado por Toni, sin acceso directo a GEEKOM.

## 18/12 — dirección editorial adicional
Toni quiere público de todas las edades; no sobreinterpretar primeros días ni franjas demográficas omitidas. Hipótesis editorial: línea de microrretos CTA (dos sentadillas, botella, etc.) con HUD moderno mínimo, movimiento inmediato y alternativas accesibles, 10–20 s como propuesta inicial. No renderizado ni publicado; ver registro de decisiones.

## 18/12 — WF 09 OAuth validado (PR #43)
Toni aportó salida JSON de ejecución 22:02:57 UTC, 30 filas, 30 IDs únicos, campos esperados de vídeo/canal/duración y estadísticas originales. Validación de estructura en scratch, sin llamada directa a Google ni acceso a credenciales. Consulta real funcional; precisión editorial mejorable (resultado ajeno al fitness y otros idiomas); no almacenar payload, títulos ni estadísticas de terceros en Git. No demuestra QA de otros WFs. Mantener ejecución manual, sin ranking derivado ni automatizar cadencia/persistencia. Reconciliación de main aa5e0f0 (PR #41): conservar sus reglas y evidencias editoriales; no modificar los seis workflows ya importados. Próximo: validar WF 05, carpeta y credenciales AMF; preparar prototipo microrreto en español y explorar ajustes de búsqueda sin despliegue.


## 18/12 — automatización Estudio/n8n y microrreto (#6/G05/V03)
Base f032f50. Toni prioriza automatización, biblioteca de tópicos/rutinas editables, duplicables, archivado, selector HUD y preview desde la web existente. Primer bloque: wall-cta-v1 (12 s, HUD mínimo vertical), nuevo contrato short_template compartido por Estudio y WF 10, worker reutiliza wall_short final-only, migración 005 y verificación de QA/hashes. Pruebas en scratch: 3/3 worker/contrato simulado, 5/5 TestClient con DB mock y stub psycopg (no DB real), 1/1 n8n JS, 1/1 final-only y sintaxis JS/Python. No desplegado, sin render real ni visual/voz, sin publicación. Próximo validar DB/test worker y primer DRAFT; CRUD/selector independiente pendientes. PR #42 no se toca; intento real falló por fuente DejaVu ausente en amf-longform:v1; priorizar Shorts sobre render largo manual. [Plan](MIF_AUTOMATED_PRODUCTION.md).

## 19/12 — primer microrreto real (PR #44)
Toni ejecutó aislado wall-cta-v1 desde 205f0bb en GEEKOM, amf-longform:v1, --final-only, biblioteca propia y voz ef_dora, sin red ni DB. Terminal aportado confirma QA DRAFT: 288 cuadros, 12 s, SHA-256 a3dd710aeb9f764364b6219597d1b52b0c0ee70bf4977928c9264a6af1c09488, captions a7884318738aff798a5a1ec87693edc0430667df60a260873cf706fb78a3f55c; receta adc71af47b120a42d36dfb14d0c71817af7751182c1af44828e8d3c24ce01815. El compositor realizó FFmpeg decode/ffprobe antes de emitir informe; copia a Filebrowser sin error reportado. No acceso directo ni revisión visual/sonora del resultado, no publicación. Próximo Toni: revisar preview; próximo integración: migration 005 en DB aislada y end-to-end Estudio/n8n; no volver a producir el mismo Short para probar la cola sin necesidad editorial. No repetir comandos por pieza; PR #44 sigue draft por validación de cola pendiente.


## PR #44 · 19/12/2026 · wall-checks-v2

En chatgpt/mif-short-queue-studio-20261218 se conserva v1 y se añade la opción universal al listado dinámico de Estudio y a la validación del WF10 inactivo (template_id wall-checks-v2, clave nueva). Un máster para un canal, 3×, checks al regresar en 3,5/7/10,5 s, ritmo generado y sin voz. «Sin excusas» en título ES y traducción EN en receta. SRT español separado de efectos. Sin subida ni sincronización de metadata con YouTube.

Prueba local de sprint-coordination: 6 tests Python y 1 Node correctos. Preview derivada del MP4 del usuario. Render adicional con 37 placas reconstruidas del MP4, completando índices ausentes con el anterior, y módulo de voz simulado. FFmpeg real 1080×1920, 288 frames, 12 s, −18,2 LUFS, −4,5 dBTP tras limitar picos. Pendiente integración PostgreSQL, worker con originales en GEEKOM, revisión humana y derechos. Sin despliegue. Mantener DRAFT.
## 18/12 — HUD mínimo multilingüe (#6/G03)
Base e763af4e47138bb19271b7a88e320d82a251d720; rama chatgpt/mif-minimal-hud-20261218. Toni solicita reducir textos. Compositor exacto desde_cero/film.py identificado en 5a83c8e. Modo opt-in solo largo: temporizadores, progreso, ronda/ejercicio y pictogramas, personajes centrados y ampliados, SRT externo; conserva timeline, Shorts/legacy y originales. 4/4 tests Python, montaje real FFmpeg 7.1.6 de 16 s con clips sintéticos, decode/384 frames, no render real de GEEKOM. [Procedimiento](MIF_MINIMAL_HUD.md). Próximo: validar con placas y voz reales en carpeta fresca, revisar legibilidad y significado iconos; PR DRAFT. PR #41 concurrente de retención no modificada; reconciliar docs al fusionar. No publicar.

## 18/12 — reconciliación PR #42
Main f032f50 incorpora #41 y #43; preservar ambos cambios y el registro DECISIONS.md. Se han reconciliado únicamente BACKLOG y CURRENT_STATE; compositor y tests originales sin cambios. Reejecutado `python -m unittest discover -s tests -p 'test_desde_cero*.py' -v` en scratch: 4/4, FFmpeg real sobre placas sintéticas simuladas. Pendiente prueba GEEKOM con placas reales y legibilidad; no sustituir maestros ni activar publicación. No confundir este HUD de largo con el nuevo HUD de microrretos, que sigue pendiente de implementación.

## 19/12 — PR #45 · chatgpt/mif-private-youtube-pilot-20261219

Plantilla WF11 bd932c1, empaquetador y pruebas para el piloto privado. JSON privado importado en n8n 2.49.9 local. Simulación, envío y recuperación de una pista probados contra HTTP local sin OAuth. Dos pruebas Node correctas. Sin subida real, despliegue ni publicación. Toni debe vincular OAuth del canal en GEEKOM y comprobar el vídeo privado y el audio EN en Studio. [Guía](MIF_YOUTUBE_PRIVATE.md).

## 19/12 · Estudio y retos · chatgpt/mif-studio-challenges desde 503ad75

Rutinas y temas locales, preview de secuencia autenticada, HUD de largos y reto configurable en API, render y WF06/10. Ver MIF_AUTOMATED_PRODUCTION.md. Pruebas locales con AMF_TEST_SERVICE=1 (81 correctas, 5 omitidas por PostgreSQL), Node (18), Chromium con API local y envío interceptado, FFmpeg real sin voz con placas de pared reconstruidas (240 y 432 fotogramas). Corregido test antiguo de compilación que desempaquetaba un diccionario como tupla. Pendiente validación integral con activos originales, voz y cola real del GEEKOM. Sin despliegue.

## 19/12 · Auditoría en vivo de servidores y snapshot Studio

- **Servidores (en vivo, solo lectura 09:17 CET):** GEEKOM (`x`) arriba 4d 22h, load `0,31/0,34/0,36`, 5,5/26 GiB RAM (21 GiB libres, swap 3,9/8 GiB), disco `/` 9%. AMF API/worker aún en `amf-workouts:dd9657270f32` (sin cambios #44/#46 ni migración `005`); PostgreSQL 17, n8n, Ollama `0.34.0`, VoiceStudio, Shorts Assembler y Filebrowser sanos; Hermes gateway activo con 1 cron; ComfyUI sigue `Exited (137)`. HP (`hp-node`) arriba 4d 22h con `hp-uptime-kuma` y `hp-komodo-periphery` sanos. Atlantis con Docker Desktop detenido.
- **Métricas Studio (09:22 CET):** snapshot [2026-12-19T0922+0100.json](../channels/MuscleInFrames/analytics/2026-12-19T0922+0100.json) (sin datos financieros de campaña). 48 h: 1.010 vistas; 69 suscriptores totales (62 atribuidos a promoción activa desde 16/12, solo 3 visualizaciones sucesivas). 28 d (corte 17/12): 587 vistas (377 largos / 210 Shorts), 13,3 h, 258 audiencia mensual, TV 39,2% / móvil 55,7%.
- **Catálogo Studio real (19/12):** **9 largos públicos** (incluidos Días 4–7 publicados el 18/12) y **18 Shorts (17 públicos, 1 privado)**; playlist `21 días para empezar en casa | Semana 1` sigue privada con 3 vídeos.
- **Señal orgánica y alerta:** Short `¿Haces bien el curl de bíceps?` (`L88fjJ-SXh0`) alcanza **448 vistas en API** (459 en lista Studio, 466 en 48 h), muy por encima del resto (0–21), pero su **descripción pública contiene texto DRAFT en Markdown**. Toni confirma el 19/12 permiso de uso comercial de **Meshy** (registrado en `DECISIONS.md` como `D09`).
- **WF 12 validado en vivo (ambas ramas, 19/12):** `9kugOgm4aLcSkFqq` importado inactivo en `geekom-n8n` (v2.49.9, `56 → 57` workflows).
  - Rama **Data API v3** (`08:36:20Z`): 27 ítems reales (26 públicos + 1 privado), canal `69` subs / `924` vistas; auditoría automática marcó **solo** `L88fjJ-SXh0` (`needs_review: true`, 5 alertas) y los otros 26 limpios.
  - Rama **YouTube Analytics API v2** (`08:44:30Z`): 27 días (`2026-11-20`→`2026-12-16`); `14/12`: 71 vistas / 129 min / +8 subs / 16 shares; `15/12`: 67 / 87 min / +1 sub; `16/12`: 113 / 161 min / +2 subs (total consolidado 14–16/12 = **251 vistas, 377 min [6,28 h], +11 subs, 17 shares**, coincide exactamente con Studio 18/12).
  - Próximo: limpiar descripción pública de `L88fjJ-SXh0` en Studio, ordenar playlist `21 días`, y decidir si añadir persistencia diaria de WF 12 a PostgreSQL (`video_metrics`).

## 19/12 · fix/mif-workouts-context desde 491c290

GEEKOM confirmó copia restaurada en amf_test y migraciones 004/005 en producción. La compilación falló antes de reiniciar. dd9657270f32 sigue como última versión activa conocida. No repetir DDL. Ajustado .dockerignore para incluir solo los archivos de ejecución necesarios. Prueba local con @balena/dockerignore sobre git ls-files y Dockerfile.workouts, 5 orígenes vacíos antes y 0 después. No hay Docker local. Siguiente paso: recompilar en GEEKOM, verificar imagen antes de cambiar servicios.

## 19/12 · feat/mif-filebrowser desde ea2cdea
Toni confirmó despliegue ea2cdea y primer borrador de tres flexiones desde Estudio. Nuevo índice de Filebrowser sin DDL. Pruebas locales 84 Python, cinco omitidas de base de datos, 21 Node. Chromium con API local, MP4 real y trabajos simulados. Verificada descarga, detección de copias y actualización. Script de actualización probado con Docker y curl simulados, incluida recuperación. Pendiente desplegar y verificar lectura real del montaje en GEEKOM. Ver MIF_AUTOMATED_PRODUCTION.md.

## 19/12 · Coach ES desde 4d0701f
Estudio y n8n usan wall-coach-es-v1 con WAV verificado. Perfil limitado a tres flexiones de pared. Sin WAV conserva Dora. Subir coach-wall-3-es.wav a la raíz MuscleInFrames de Filebrowser y, con cola vacía, ejecutar bash infra/scripts/install-coach.sh && bash infra/scripts/upgrade-workouts.sh. Esperar Coach · Español y 12 s. No publicar. Revisar derechos y técnica.
Local 85 Python correctas, 5 omitidas PostgreSQL, 21 Node. Instalador idempotente. Mezcla y subtítulos probados con vídeo universal existente, 288 fotogramas, AAC y mov_text. Pendiente render desde placas y despliegue GEEKOM.

## 19/12 · Producciones desde 8d4b729
Historial unificado, paginación local, filtros y pistas externas. Sin DDL. Pruebas locales 86 Python correctas, 5 omitidas PostgreSQL, 21 Node. Chromium con 55 producciones simuladas y ancho de 375 px. Pendiente validar consulta real y despliegue GEEKOM. Convención de carpetas en MIF_AUTOMATED_PRODUCTION.md.

## 19/12 · VoxCPM2 desde 47a705e
GEEKOM confirmó versión 47a705e activa y Coach instalado. VoxCPM2 en entorno CPU independiente, muestra española 8,91 s en 45,9 s. Adaptador basado en código VoiceStudio v0.5.7. Ver MIF_AUTOMATED_PRODUCTION.md. Pruebas locales 90 Python correctas, 5 omitidas PostgreSQL, 22 Node y Chromium con API simulada. FFmpeg validado con vídeo universal y muestra real española dividida en cuatro, reutilizada para verificar el etiquetado EN. Pendiente instalar en GEEKOM, comprobar conectividad y perfil, sintetizar y escuchar ES/EN. Sin publicación.

## 19/12 · fix/mif-vox-duration-13s (prueba real ES/EN en GEEKOM)
- `python3 -m factory.vox` en `ai-media-factory-amf-worker-1` (`amf-workouts:23627b9a7961`) → `VoiceStudio OK MIF-Coach-ES-01`.
- Primera prueba real (`12 s`) falló en P4 en **ambos idiomas** (`VoiceStudio phrase 4 exceeds slot`: hueco `1,73 s` frente a `2,06 s` ES y `2,24 s` EN).
- Fix mínimo en `config/shorts/wall-vox-v1.json`: `duration: 12 → 13` (mantiene checks en `3,5 / 7,0 / 10,5 s` y da `2,73 s` a P4).
- **Renders reales completos (1m27s total, `312` frames, `13 s`, `DRAFT`, placas reales + VoxCPM2):**
  - **ES:** `MIF-3x-Vox-ES-13s.mp4` (`2,7 MB`, SHA-256 `5c87a12cbd708dbcd8df2a7e48fa8756f270b8bc7a0f0c78b945f732614081da`, SRT `04e6718384b4b567fb6b7845154f66e836670fb7ce4ca4e72be9b32ff724c39a`).
  - **EN:** `MIF-3x-Vox-EN-13s.mp4` (`2,7 MB`, SHA-256 `137037d3150a948fb3834c88d7c2ccc316e8a6a8e5734e6aff23b58a0ee7508c`, SRT `8dafde75eece43d6455e81a563349733ac8fc5333ee755535b1b97be742ae6b7`).
- Copiados a Filebrowser (`/srv/projects/ai-media-factory/filebrowser/MuscleInFrames/vox-pilot-20261219-13s/`), más pista de audio inglesa `MIF-3x-Vox-EN-13s.m4a` (`308 KB`, AAC 48 kHz estéreo, `13,000 s`).
- **ES v2 (normalización RMS por frase, 49 s):** `MIF-3x-Vox-ES-13s-v2.mp4` (`2,7 MB`, SHA-256 `4eee7a2b44fbbd775cec995359e730d2c37d4ab879546fc66e4e4ea2e23f84b7`). Revisada por Toni (19/12): *«es mejorable pero bien»*.
- **VoiceStudio web (`Guardar como…`):** parche JS local reversible montado `:ro` en `/srv/stacks/voicestudio/compose.yml` (`patches/save-audio-button-v2bhPvs5.js`, respaldo `.orig` y `compose.yml.bak-20261219`).
- **Piloto privado YouTube completado (WF 11, 19/12):** workflow `Oq9mWUS1A7u14fz8` (`MIF · 11 · YouTube privado ES EN · Vox 13s v2`) ejecutado en vivo en `geekom-n8n`:
  - Vídeo ID: `121uJJCJ-mw` · `status: processed` · `privacy: private` · `verified: true`
  - Subtítulos: `es` → `serving`, `en` → `serving`
  - Studio: `https://studio.youtube.com/video/121uJJCJ-mw/edit`
  - Pendiente humano: añadir manualmente `MIF-3x-Vox-EN-13s.m4a` (`308 KB`, `13,000 s` en Filebrowser) en Studio → *Idiomas → Inglés → Audio*, revisar ambos idiomas y decidir si publicar.
- Pendiente técnico: fusionar **PR #53** (ya marcada *ready*) y reconstruir AMF en GEEKOM para aplicar `duration: 13` + normalización RMS en producción.
