# Plan operativo — AI Media Factory

Fecha base: 2026-12-14. Canal inicial: fitness en español, principiantes, entrenamiento en casa. Es una hipótesis editorial, no una decisión irreversible. Prioridad: publicación original y segura cuanto antes; sin compras automáticas. Dedicación humana conocida: 5–8 h/semana. Los objetivos de alcance no son previsiones.

## 1. Objetivo comercial

Intentar acceder al YPP con publicidad antes del 1 de febrero de 2027. Verificado el 14/12/2026 en:
- https://support.google.com/youtube/answer/72851 : elegibilidad y revisión (habitualmente alrededor de un mes).
- https://support.google.com/youtube/answer/12843009 : a partir del 01/02/2027 los nuevos solicitantes deben alcanzar 1.000 suscriptores y 8.000 horas cualificadas/365 días o 20 millones de vistas cualificadas de Shorts/90 días; antes, 1.000 y 4.000 horas o 10 millones de Shorts. Desde febrero, el reparto del fondo de Shorts requiere mantener 10 millones de vistas cualificadas/90 días; la monetización de largos no depende de ese umbral.
- https://support.google.com/youtube/answer/13429240 : acceso ampliado (500 suscriptores, 3 publicaciones públicas en 90 días, 3.000 horas o 3 millones de Shorts, donde esté disponible).
- https://support.google.com/youtube/answer/1311392 : políticas de monetización y contenido original.
No hay garantía de que una solicitud pendiente quede protegida por requisitos anteriores. Solicitar en cuanto Studio lo permita. No comprar vistas, suscriptores ni publicidad para alcanzar requisitos. Las horas del feed de Shorts no cuentan para las 4.000 horas. A 5 minutos de duración media, 4.000 horas requieren 48.000 visualizaciones de largos. Priorizar largos útiles y Shorts relacionados.

## 2. Arquitectura mínima

Idea → guion y ficha de ejercicio → timeline JSON → animación original → render → mezcla audio/subtítulos → QA → paquete DRAFT → aprobación humana → publicación manual → métricas → siguiente guion.

GEEKOM: scheduler/cola, render CPU, Ollama/Hermes para asistencia, archivos de trabajo. RTX 4080: Blender/Godot u otros renders solo cuando una prueba comparativa justifique complejidad. HP: copia de seguridad de assets y renders seleccionados. GitHub: código, documentación, manifiestos sin secretos. n8n/PostgreSQL: introducir solo al necesitar cola o seguimiento; para MVP basta JSON y carpetas. Nunca suponer conectividad SSH desde el agente.

Estructura objetivo (crear según necesidad, no carpetas vacías):
- render.py (actual); amf/timeline.py, exercises/, renderer/, audio/, qa/ (separar cuando crezca)
- content/fitness/episodes/<id>/ (guion, timeline, metadatos, manifiesto)
- assets/ (solo recursos redistribuibles; música y otros privados en almacenamiento local)
- out/<episode_id>/ (MP4, miniatura, SRT, manifest.json, QA report)
- tests/, skills/, docs/

## 3. Backlog de ejecución y criterios

| ID | Prioridad | Trabajo | Aceptación | Dependencia |
|---|---|---|---|---|
| F01 | P0 | Renderer 30 s vertical CPU | MP4 H264 720x1280, 720 frames, 3 tests, ffprobe; prototipo no publicable | ninguna |
| F02 | P0 | Ejecutar en GEEKOM, medir tiempo/RAM/CPU | Docker build y render real, registro y revisión visual | F01 |
| F03 | P0 | Diseñar personaje mejorado y cámara 3/4 o lateral | poses legibles, movimiento consistente, revisión de agarre y trayectoria; comparar 2D frente a Blender con tiempos | F01 |
| F04 | P0 | Biblioteca de ejercicios propios | 6 movimientos iniciales: sentadilla a silla, marcha, curl, remo con apoyo, elevación de talones, flexión de pared; fichas y poses, aprobación de entrenador antes de uso | F03 |
| F05 | P0 | Timeline configurable | JSON validado, preparación/ejercicio/descanso/transición, duración exacta, tests de límites | F01 |
| F06 | P0 | Render horizontal largo | 10–15 min 1920x1080 o 1280x720 inicial, exportación 9:16, sin discontinuidades accidentales | F04/F05 |
| F07 | P0 | Audio y subtítulos | voz ES revisada, SRT sincronizado, música con permiso comercial, sin clipping | F05 |
| F08 | P0 | Registro de licencias | hash, origen, permiso, plan/fecha Suno si aplica, revisión y evidencia local; bloquear faltantes | F07 |
| F09 | P0 | Empaquetar primera pieza | MP4, miniatura, título, descripción, SRT, manifiesto, revisión técnica y editorial aprobada | F03–F08 |
| F10 | P0 | Publicación manual autorizada | canal configurado, 2FA, primera pieza y Short relacionado publicados por Toni o con permiso explícito | F09 |
| F11 | P1 | Medir y experimentar | CSV semanal de Studio con métricas por formato y edad de pieza; 1 hipótesis por experimento | F10 |
| F12 | P1 | Cola de producción | reintentos limitados, idempotencia por ID/hash, estados DRAFT/REVIEW/READY/PUBLISHED; logs, no publicación automática | F09 |
| F13 | P1 | Escalar catálogo | 2–3 largos y 5–7 Shorts/semana si QA y recursos lo permiten; ampliar solo con datos | F10/F11 |
| F14 | P2 | Otros nichos y panel | piloto solo tras estabilidad del primero | F13 |

F01 implementado y probado localmente; F02–F14 pendientes. No afirmar que los ejercicios están biomecánicamente validados. Revisar cualquier ejercicio con profesional antes de producir contenido instructivo. Evitar duplicados de clips y variaciones meramente cosméticas.

## 4. Calendario de entregas

- 14–16 dic: F01/F02, revisión visual, seleccionar personaje, identidad provisional y modelo de timeline.
- 17–20 dic: F03–F09, primer largo y 2–3 Shorts aprobados; configurar canal y publicar manualmente cuando sea seguro.
- 21–27 dic: 2–3 largos y 5–7 Shorts adicionales si pasan QA; instrumentar registro y revisar métricas.
- 28 dic–3 ene: especial inicio de año, probar rutinas con/sin mancuernas. Revisar primeros resultados a 24 h y 7 días.
- 4–10 ene: repetir formatos de mejor retención con contenido realmente nuevo; corregir embudos desde Shorts a largos.
- 11–17 ene: optimizar títulos/miniaturas, añadir series con dificultad progresiva y alternativas; verificar elegibilidad Studio.
- 18–24 ene: solicitar YPP si se cumplen requisitos, consolidar catálogo y licencias.
- 25–31 ene: revisar situación de solicitud, requisitos y plan de febrero. Continuar aunque no se alcance la meta.
Meta operativa acumulada de referencia: 15–21 largos y 35–49 Shorts hasta fin de enero, solo si calidad y capacidad lo permiten. No generar relleno para alcanzar cantidades. A 5 min de visualización media y 20 largos, hacen falta unas 2.400 vistas medias por largo para 4.000 horas. No es pronóstico. Meta aspiracional de 1.000 suscriptores y 4.000 horas, medir desde cero.

## 5. Primer catálogo propuesto

Largos: rutina suave sin material 10 min; fuerza principiante con mancuernas 12 min; movilidad y calentamiento 10 min; cuerpo completo sin saltos 15 min; fuerza de tren superior 12 min; piernas en casa 15 min. Cada largo requiere diseño completo, calentamiento/descanso, instrucciones y revisión profesional.
Shorts: técnica de curl, sentadilla a silla, marcha, remo con apoyo, flexión de pared, elevación de talones; cada Short debe explicar una habilidad o un error concreto. Añadir video relacionado cuando esté habilitado. Evitar promesas de adelgazar, curar dolor o conseguir resultados en X días.

## 6. Roles y coordinación

- ChatGPT: orquestación, sprint, guiones, código, QA y PRs mediante conectores.
- Claude/Antigravity: implementación de componentes asignados desde backlog, pruebas y revisión de PRs.
- Gemini: contraste de fuentes, editorial y evaluación de miniaturas/guiones.
- Hermes/GEEKOM: ejecución local autorizada, render, logs y pruebas. Si no está conectado, preparar comandos reproducibles.
- Toni: aprobación final, cuenta YouTube, licencias y compras, decisiones de canal; entrenador cualificado: revisión técnica del movimiento.
No se presupone que los agentes externos estén conectados o ejecutándose. Cada agente lee AGENTS.md y skills/README.md. Antes de empezar revisa PRs, asignación e ID del backlog. Rama exclusiva, no merge automático ni publicación. Cada sprint debe dejar PR verificable, evidencia, siguiente paso; resolver primero fallos/PRs bloqueantes. No abrir PRs duplicadas.

## 7. Control de calidad y costes

Estados: DRAFT → REVIEW (todos los artefactos) → READY (aprobación humana, técnica y licencias) → PUBLISHED (confirmación externa). Cualquier cambio de hash invalida la aprobación. Sin licencia o revisión no se publica. Probar ffprobe, decodificación completa, texto seguro móvil, audio/sync, ausencia de errores y técnica. Verificar los términos de Suno aplicables cuando se genere; no convertir canciones gratuitas en comerciales por suposición. Registrar prompt, ID, fecha, plan, hash y comprobante local. Usar biblioteca de YouTube si no existe permiso.
No comprar hardware. Costes iniciales 0 adicionales hasta detectar bloqueo; Suno de pago es decisión del usuario, no acción del agente. Registrar tiempo humano y coste por video, medir antes de escalar.

## 8. Indicadores semanales y reglas de decisión

Por video y edad: impresiones, CTR, duración media, retención, vistas, suscriptores; horas y vistas cualificadas desde pestaña Ingresos. Separar formatos, evitar causalidad con poca muestra. Medir publicaciones aprobadas, tiempo por render y por pieza, fallos y coste. Si una pieza supera resultados del canal con evidencia suficiente, probar otra pieza original del mismo tema; si retención baja, revisar gancho/claridad; si CTR bajo con suficientes impresiones, probar miniatura/título. Sin datos no inventar.
Cada semana revisar cumplimiento de calendario, calidad, horas, subs y coste. Si no se alcanza YPP antes de febrero, reajustar a 8.000 h y continuar validando negocio; no abandonar empleo por una meta de elegibilidad sin ingresos sostenidos.

## Decisión actualizada de infraestructura

Se utiliza la base PostgreSQL existente `proyectos` y el esquema dedicado `ai_media_factory`, no otra base de producción. Las guías vigentes son `docs/DEPLOY_FACTORY.md`, `docs/ORCHESTRATION_STATUS.md` y `docs/AGENT_ASSIGNMENTS.md`. La infraestructura se desarrolla en paralelo con contenido y renderer; no bloquea la prueba inicial CPU.
