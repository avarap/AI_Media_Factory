# AI Media Factory — microtareas pendientes

Fecha de corte: 17/12/2026. Fuente: CURRENT_STATE, BACKLOG, PR #15/#16, MIF_LOCAL_AUTONOMY, MIF_CONFIG_DRIVEN_PRODUCTION y AGENT_ASSIGNMENTS. Alcance: primera fábrica autónoma de Muscle In Frames y ciclo de crecimiento; no incluye expansión a otros nichos. Todas son propuestas pendientes de verificar/reconciliar antes de ejecutar; no duplicar trabajo ya terminado. Total: **93 tareas**; P=42, E=38, H=13. P0=79, P1=14.

## Cómo utilizar
P = sí, delegable mediante prompt a agente con acceso al repo y herramientas; no significa que responder con texto baste. E = prompt puede asistir, pero requiere ejecución real, entorno, acceso o comprobación externa; se indica acción. H = decisión, revisión o permiso humano; ningún prompt sustituye esa acción. Responsables son candidatos, no asignaciones comunicadas. Respetar scopes de AGENT_ASSIGNMENTS; Codex/ChatGPT coordinar cambios de integración, Claude/Antigravity visual, Gemini contenido, Hermes ejecución local; Toni permisos y publicación. No comprar ni publicar automáticamente. No leer secretos. No saltar checks. No hardcodear contenido/config en Python.

Prompt común para P y E asistida (añadir la instrucción de la fila). Plantilla reutilizable: [MICROTASK_TEMPLATE.md](prompts/MICROTASK_TEMPLATE.md), sustituir {{TASK_ID}}:

> Ejecuta exclusivamente microtarea [ID] de docs/MICROTASKS.md. Lee AGENTS.md, CURRENT_STATE, BACKLOG, skills pertinentes y PRs abiertas. Verifica dependencias con evidencia; si falta alguna, marca BLOCKED y no improvises. Trabaja en rama exclusiva respetando scopes. Ejecuta las acciones permitidas y entrega el criterio de aceptación con evidencia real. Externaliza configuración y prompts. No despliegues, publiques, compres ni accedas a credenciales sin permiso. Guarda cambios, tests, bloqueo, siguiente acción y checkpoint antes de finalizar. No declares éxito sin prueba.

Estados: TODO, DOING, BLOCKED, DONE, NA (justificar con evidencia). Una dependencia está satisfecha solo con DONE o NA justificado; dependencias de aprobación humana no se omiten. Las tareas E/H no se completan mediante un prompt escrito. Las tareas repetibles (revisión por pieza, métricas) deben repetirse por artefacto cuando corresponda, sin inflar el conteo del plan inicial.

## A. Coordinación y QA (10)

| ID | Prioridad | Prompt | Quién podría hacerlo | Depende de | Instrucción / acción necesaria | Criterio de aceptación |
|---|---|---|---|---|---|---|
| A01 | P0 | P | ChatGPT / Codex | — | Revisar diff y HEAD de PR #15; localizar dependencias y tests. | Informe de archivos y comando de prueba. |
| A02 | P0 | E | Hermes / Codex local | A01 | Recuperar checkout exacto #15; preparar entorno aislado con dependencias reales. | SHA y entorno registrados. |
| A03 | P0 | E | Hermes / Codex local | A02 | Ejecutar test_qa.py y test_worker_qa.py; conservar salida y código de retorno. | Tests reales, sin mocks de aprobación externa. |
| A04 | P0 | P | ChatGPT / Codex | A03 | Corregir únicamente fallos reproducidos; añadir regresiones. | Commit y pruebas nuevas; si no falla, marcar no aplicable. |
| A05 | P0 | E | Hermes / Codex local | A03,A04 | Ejecutar suite de integración con Compose y BD desechable. | Resultados y recursos medidos. |
| A06 | P0 | E | ChatGPT | A05 | Revisar checks obligatorios, dependencias, diff y SHA; retirar draft y fusionar #15 solo si listo. | Merge verificado o bloqueo concreto. |
| A07 | P0 | E | ChatGPT | — | Revisar #16 y checks; reconciliar cambios concurrentes y fusionar si lista. | Merge verificado o bloqueo concreto. |
| A08 | P0 | P | ChatGPT / Codex | A06 | Diseñar registro confiable de aprobaciones humanas vinculado a hash final y rol. | Contrato que no confía en flags del renderer. |
| A09 | P0 | P | ChatGPT / Codex | A08 | Implementar transición REVIEW→READY con autorización y licencias verificadas; no publicar. | Tests de rechazo de hash obsoleto y aprobación falsa. |
| A10 | P0 | E | Hermes / Codex local | A09 | Probar transición con datos desechables, regeneración y revocación. | Evidencia de que cambios invalidan aprobación. |

## B. Inventario y servicios locales (12)

| ID | Prioridad | Prompt | Quién podría hacerlo | Depende de | Instrucción / acción necesaria | Criterio de aceptación |
|---|---|---|---|---|---|---|
| B01 | P0 | E | Hermes / Codex local | — | Inventariar GEEKOM: servicios, red Docker, CPU/RAM/disco y versiones sin secretos. | Inventario sanitizado y ubicación real de servicios. |
| B02 | P0 | E | Hermes / Codex local | B01 | Identificar contrato y documentación de VoiceStudio; comprobar si admite API/CLI. | Ruta y método confirmados o limitación real. |
| B03 | P0 | E | Hermes / Codex local | B01 | Identificar host ComfyUI, versión, nodos y workflows existentes. | Inventario real sin descargar modelos. |
| B04 | P0 | E | Hermes / Codex local | B01 | Verificar versión, modelo y herramientas de Hermes/Ollama; prueba de brief JSON. | Salida válida o fallo reproducible. |
| B05 | P0 | E | Hermes / Toni | B02 | Comprobar licencia comercial de voz/modelo VoiceStudio con fuentes y versión. | Referencia verificable o estado bloqueado. |
| B06 | P0 | E | Hermes / Toni | B03 | Comprobar licencias de modelos y nodos ComfyUI. | Registro de recursos autorizados. |
| B07 | P0 | E | Hermes / Codex local | B02,B05 | Sintetizar frase ES privada tras permiso de prueba; medir WAV y latencia. | Audio no vacío, duración, hash y licencia. |
| B08 | P0 | E | Hermes / Codex local | B03,B06 | Ejecutar workflow de imagen privado con recursos existentes. | Imagen, seed, hash, versión y tiempo. |
| B09 | P1 | E | Hermes / Codex local | B01 | Comprobar recursos de Atlantis RTX y accesibilidad autorizada. | Comparación CPU/GPU; sin exponer puertos. |
| B10 | P0 | P | ChatGPT / Codex | B02,B07 | Implementar adaptador VoiceStudio a partir del contrato real; timeout y caché por parámetros. | Tests con fixture de contrato, sin endpoints inventados. |
| B11 | P0 | P | ChatGPT / Codex | B03,B08 | Implementar adaptador ComfyUI opcional con estado, timeout y outputs aislados. | Tests de error y ruta segura. |
| B12 | P0 | P | ChatGPT / Hermes | B04 | Preparar instrucciones operativas Hermes, límites de herramientas y reintentos. | Brief estructurado y bloqueo explícito; no shell arbitrario. |

## C. Configuración, API y cola (10)

| ID | Prioridad | Prompt | Quién podría hacerlo | Depende de | Instrucción / acción necesaria | Criterio de aceptación |
|---|---|---|---|---|---|---|
| C01 | P0 | P | ChatGPT / Codex | A07 | Inventariar API, schemas, configuración, web y workflows existentes antes de crear componentes. | Mapa de reutilización y rutas reales. |
| C02 | P0 | P | ChatGPT / Codex | C01 | Extraer perfiles CORE/ANATOMY/HOOK a JSON/YAML y prompts TXT/MD. | Config versionada, sin texto editorial en Python. |
| C03 | P0 | P | ChatGPT / Codex | C01 | Definir schema JSON para brief, timeline, voz, catálogo y manifiesto. | Ejemplos válidos y negativos. |
| C04 | P0 | P | ChatGPT / Codex | C02,C03 | Implementar carga y validación de configuración; comprobar IDs y paths. | Rechazo de entradas inválidas y traversal. |
| C05 | P0 | P | ChatGPT / Codex | C01,C03 | Diseñar clave idempotente y snapshot de configuración efectiva. | Contrato reproducible; sin duplicados. |
| C06 | P0 | P | ChatGPT / Codex | C04,C05 | Adaptar endpoint y cola existentes para trabajos Shorts/longs. | Tests API y persistencia sin comandos arbitrarios. |
| C07 | P0 | P | ChatGPT / Codex | C06,B10,B11 | Conectar worker a adaptadores configurables y estados de bloqueo. | DRAFT con manifest; fallo cerrado, sin publicar. |
| C08 | P0 | E | Hermes / Codex local | C06,C07 | Probar cola, reintento, lease y duplicado con BD desechable. | Una ejecución por clave; logs sanitizados. |
| C09 | P1 | P | ChatGPT / Codex | C04 | Identificar y extraer hardcodes editoriales restantes de los scripts existentes, por módulo. | Diff pequeño, regresiones y compatibilidad. |
| C10 | P0 | E | Hermes / Toni | B01 | Comprobar esquema ai_media_factory, permisos y backup sin cambios. | Evidencia de restauración o bloqueo; no tocar otros esquemas. |

## D. Diseño editorial y visual (14)

| ID | Prioridad | Prompt | Quién podría hacerlo | Depende de | Instrucción / acción necesaria | Criterio de aceptación |
|---|---|---|---|---|---|---|
| D01 | P0 | P | Gemini / ChatGPT / Hermes | A07 | Proponer 10 conceptos originales de Shorts según métricas; puntuar y elegir hasta 3. | Briefs con hipótesis, formato y veto seguridad. |
| D02 | P0 | P | Gemini / ChatGPT / Hermes | D01,C03 | Escribir guiones y timelines de tres candidatos de 20–30 s. | JSON, gancho 0–2 s, payoff y cues; sin promesas. |
| D03 | P0 | E | Toni / Hermes / Claude | B01 | Revisar inventario y fichas de 61–70; registrar estado real de cada clip. | Lista aprobada visualmente y correcciones; sin aprobación profesional implícita. |
| D04 | P0 | P | Claude / Antigravity / Codex | D03 | Corregir clips seleccionados y parejas de tomas por lado si procede. | Placas propias, contactos y tiempos correctos; no duplicar cambios Codex. |
| D05 | P0 | H | Profesional cualificado / Toni coordina | D02,D03,D04 | Revisar técnica, apoyos y alternativas de ejercicios seleccionados. | Registro humano de revisión y versión; IA no sustituye al profesional. |
| D06 | P0 | P | Claude / Antigravity / Codex | C02,D03 | Configurar CORE con rig existente y encuadre vertical; no migrar catálogo. | Preset y muestra privada. |
| D07 | P0 | P | Claude / Antigravity / Codex | C02,D03 | Configurar ANATOMY con resaltado ilustrativo y planos técnicos. | Preset y muestra privada. |
| D08 | P0 | P | Claude / Antigravity / Codex | C02,D03 | Configurar HOOK con iluminación y cortes sin alterar técnica. | Preset y muestra privada. |
| D09 | P0 | E | Hermes / Claude / Codex local | D06,D07,D08,B08 | Renderizar tres prototipos privados comparables del mismo movimiento. | MP4, tiempo, RAM y hashes; no subir duplicados. |
| D10 | P0 | H | Toni / profesional | D09 | Comparar estilos en móvil y revisar claridad, identidad y técnica. | Selección documentada y observaciones; no inferir viralidad. |
| D11 | P0 | P | Gemini / Claude / ChatGPT | D02,D10 | Crear briefs de miniaturas y overlays legibles para candidatos. | Prompts externos y zona segura; no copiar terceros. |
| D12 | P1 | P | Gemini / ChatGPT | D03 | Preparar rutina diferenciada con banco/mancuernas solo con ejercicios disponibles. | Receta 15 min y alternativas; marcar movimientos ausentes. |
| D13 | P1 | P | Claude / Antigravity | D12 | Modelar banco y animaciones faltantes únicamente si catálogo no las tiene. | Assets originales y pruebas privadas; si no faltan, no aplicable. |
| D14 | P1 | H | Profesional cualificado / Toni coordina | D12,D13 | Revisar técnica y seguridad de rutina con banco. | Aprobación de movimientos/versiones o correcciones. |

## E. Producción audiovisual (12)

| ID | Prioridad | Prompt | Quién podría hacerlo | Depende de | Instrucción / acción necesaria | Criterio de aceptación |
|---|---|---|---|---|---|---|
| E01 | P0 | P | ChatGPT / Codex | C07,D02 | Adaptar montaje vertical existente para personaje grande, hook y subtítulos seguros. | Fixture 9:16 y tiempos externos; no simple recorte. |
| E02 | P0 | P | ChatGPT / Codex | B10,D02 | Generar voz segmentada, sincronizar con audio real y SRT/ASS. | No recortes; regeneración por frase y caché. |
| E03 | P0 | P | ChatGPT / Hermes / Codex | C07,B05 | Preparar registro de licencias de música/SFX, generar SFX propios si procede. | Manifiesto y créditos; sin compra ni audio dudoso. |
| E04 | P0 | P | ChatGPT / Codex | E02,E03 | Mezclar voz/SFX/música con ducking y normalización de mezcla final. | Prueba de audio y configuración externa. |
| E05 | P0 | P | ChatGPT / Codex | D11,C02 | Generar miniaturas y overlays desde plantilla externa. | Legibilidad móvil/TV, sin texto engañoso. |
| E06 | P0 | E | Hermes / Codex local | C08,D05,D10,E01,E04,E05 | Renderizar primer Short privado extremo a extremo. | MP4 20–60 s, SRT, miniatura y manifest DRAFT. |
| E07 | P0 | E | Hermes / Codex local | E06,A10 | Ejecutar ffprobe, decodificación completa, hashes y QA del paquete. | Informe técnico y bloqueos; no autoaprobar. |
| E08 | P0 | H | Toni / profesional | E07 | Revisar vídeo completo, derechos, voz y técnica; aprobar hash o pedir cambios. | Aprobación humana registrada o rechazo. |
| E09 | P0 | E | Hermes / Codex local | E08 | Producir dos Shorts originales adicionales con hipótesis distintas. | Dos paquetes DRAFT; cada uno pasa E07/E08 antes de publicar. |
| E10 | P1 | P | ChatGPT / Codex | C07,D10 | Auditar HUD, cronómetro, preview y legibilidad TV del generador largo; corregir gaps. | Reutilizar implementación y probar timeline. |
| E11 | P1 | E | Hermes / Codex local | E10,D14,E04 | Renderizar largo diferenciado de 10–25 min con receta disponible y revisión. | MP4, voz, SRT, miniatura, manifest y medidas. |
| E12 | P1 | H | Toni / profesional | E11 | Revisar largo completo, transiciones y licencias; aprobar hash o pedir cambios. | Aprobación registrada o bloqueo. |

## F. Web, n8n y autonomía (11)

| ID | Prioridad | Prompt | Quién podría hacerlo | Depende de | Instrucción / acción necesaria | Criterio de aceptación |
|---|---|---|---|---|---|---|
| F01 | P0 | P | ChatGPT / Codex | C06 | Añadir o adaptar formulario Estudio: tema, formato, estilo, voz y duración. | Previsualización de brief editable, sin hardcodes. |
| F02 | P0 | P | ChatGPT / Codex | F01,C07 | Mostrar cola, progreso, artefactos, bloqueos y revisión en web. | Sin endpoints duplicados ni exposición de archivos. |
| F03 | P0 | P | ChatGPT / Codex | C06,B12 | Preparar workflow n8n exportable: brief→validación→API→estado→notificación. | JSON sin credenciales; trigger manual por defecto. |
| F04 | P0 | E | Hermes / Toni | F03,C10 | Importar workflow en entorno de prueba autorizado y conectar credenciales localmente por Toni. | Prueba manual; no activar calendario aún. |
| F05 | P0 | E | Hermes / Codex local | F02,F04,E06 | Enviar brief idéntico desde web y n8n; comprobar deduplicación. | Un trabajo, mismo snapshot y output verificable. |
| F06 | P0 | E | Hermes / Codex local | F05 | Simular caída de voz/imagen y reinicio; comprobar timeout y recuperación. | Estado BLOCKED y recuperación sin duplicados. |
| F07 | P0 | H | Toni | F06,A10 | Autorizar despliegue y ventana de prueba tras revisar evidencia. | Autorización explícita o pendiente. |
| F08 | P0 | E | Hermes / Codex local | F07,C10 | Desplegar versión revisada con backup y rollback probado. | Healthcheck y reversión documentados. |
| F09 | P0 | E | Hermes / Toni | F08 | Activar workflow local de generación DRAFT en horario autorizado; sin auto-publicación. | Calendario único, límites y logs. |
| F10 | P0 | E | Hermes / Codex local | F09 | Ejecutar tres ciclos consecutivos sin ChatGPT, salvo revisión humana. | Tres paquetes reproducibles y evidencias; no duplicados. |
| F11 | P1 | P | ChatGPT / Codex | F08 | Preparar actualización de main revisado y rollback con Komodo o systemd existente. | Un solo mecanismo; no activar sin permiso. |

## G. Métricas, aprendizaje y publicación (12)

| ID | Prioridad | Prompt | Quién podría hacerlo | Depende de | Instrucción / acción necesaria | Criterio de aceptación |
|---|---|---|---|---|---|---|
| G01 | P0 | P | ChatGPT / Codex | C10 | Mapear snapshot JSON a esquema real sin mezclar ventanas; implementar import idempotente. | Tests de nulos, duplicados y ventanas. |
| G02 | P0 | E | Hermes / Toni | G01 | Importar snapshot primero en BD desechable; producción solo autorizada. | Conteo, comparación y rollback; no inventar IDs. |
| G03 | P0 | H | Toni | — | Exportar impresiones, curva retención, vistas interesadas y horas YPP desde Studio. | CSV/capturas con fechas y denominadores, sin publicar datos privados. |
| G04 | P1 | P | ChatGPT / Codex | G01,G03 | Crear reporte por edad 24h/72h/7d y formato. | No mezclar vistas con interesadas; nulos explícitos. |
| G05 | P0 | P | Hermes / Gemini / ChatGPT | G02,G04 | Generar siguiente brief basado en métricas y guardar hipótesis. | Decisión trazable, sin afirmar causalidad con muestra pequeña. |
| G06 | P0 | H | Toni | E08 | Autorizar y publicar manualmente Short revisado; repetir por pieza. | ID y fecha pública registrados; sin compra de tráfico. |
| G07 | P1 | H | Toni | E12 | Autorizar y publicar largo revisado; comprobar playlist y descripción. | ID y fecha; sin cambios a vídeos existentes no autorizados. |
| G08 | P1 | H | Toni | G06,G07 | Vincular vídeo relacionado si funciones avanzadas están disponibles; decidir verificación. | Sin eludir verificación; si no disponible, bloqueo. |
| G09 | P0 | P | Gemini / ChatGPT | — | Verificar YPP vigente y cualquier cambio futuro en fuentes oficiales y Studio. | Fecha, país, umbrales y aplicabilidad; no garantía. |
| G10 | P0 | E | Hermes / ChatGPT / Toni | G06,G04 | Recoger métricas del Short a edades comparables y registrar resultado. | Snapshot por pieza, sin imputar ausentes. |
| G11 | P0 | P | Hermes / Gemini / ChatGPT | G10,G05 | Elegir siguiente experimento de gancho/estilo; cambiar una variable dominante. | Nuevo brief original; objetivo 100k aspiracional. |
| G12 | P1 | E | Hermes / Toni | F10,G11 | Demostrar feedback→brief→render local repetible y documentar excepciones. | Evidencia A1–A4 de autonomía; checkpoint final. |


## H. Configuración y coordinación multiagente (12)

| ID | Prioridad | Prompt | Quién podría hacerlo | Depende de | Instrucción / acción necesaria | Criterio de aceptación |
|---|---|---|---|---|---|---|
| H01 | P0 | H | Toni | — | Confirmar qué máquina y sesión autorizada usarán Codex y Hermes; habilitar acceso GitHub por mecanismos oficiales, sin compartir credenciales. | Acceso autorizado y alcance confirmado, sin secretos en Git. |
| H02 | P0 | E | Toni / Codex | H01 | Abrir checkout del repo en Codex; git status, git rev-parse HEAD y lectura de AGENTS.md; si no existe, clonar en carpeta propia sin tocar checkout activo. | SHA, ruta y lectura confirmados. |
| H03 | P0 | E | Toni / Hermes | H01 | Abrir Hermes existente en GEEKOM; comprobar versión y modelo Ollama, herramientas y acceso autorizado al repo; no reinstalar. | Inventario sanitizado y lectura real. |
| H04 | P0 | P | ChatGPT / Codex | H02 | Preparar primer handoff Codex: A01, revisión de QA sin modificar código; registrar SHA, rutas y pruebas propuestas. | Informe en rama propia. |
| H05 | P0 | E | Hermes | H03 | Ejecutar B01 y prueba de salida estructurada desde catálogo/skills, sin cambios de servicios. | Informe real de inventario y JSON válido. |
| H06 | P0 | P | ChatGPT / Codex | H02,H03 | Definir contrato de registro de tarea/claim, lease y handoff; reutilizar API/cola si encaja, no duplicar infraestructura. | Contrato JSON y reglas de exclusión. |
| H07 | P0 | E | Codex / Hermes | H04,H05,H06 | Demostrar dos tareas distintas en paralelo con ramas exclusivas, evidencias y sin pisar archivos. | Dos handoffs verificables; no se exige merge de pruebas. |
| H08 | P0 | P | ChatGPT / Codex | H06,H07 | Auditar API/cola y n8n existente; preparar flujo de asignación manual y registro de estados, sin envío automático a apps sin API. | Workflow JSON sin credenciales y contrato probado con fixtures. |
| H09 | P0 | E | Hermes / Toni | H08 | Importar flujo en entorno de prueba autorizado; comprobar claim exclusivo, expiración y reintento sin doble ejecución. | Prueba real de coordinación; ningún calendario activo. |
| H10 | P0 | H | Toni | H09 | Aprobar alcance de ejecución autónoma local, horarios y permisos mínimos; mantener publicación y despliegue bajo autorización. | Permisos explícitos y límites documentados. |
| H11 | P0 | E | Hermes / Codex | H10 | Ejecutar un ciclo de coordinación con tarea real asignada a Hermes y handoff Codex manual. | Evidencia de recepción, ejecución, checkpoint y revisión. |
| H12 | P1 | H | Toni | H11 | Decidir incorporar Claude/Gemini/Antigravity según cuellos de botella y accesos reales; no asumir API incluida en suscripciones. | Decisión y responsables, sin contratar servicios. |

## Inicio paralelo recomendado
- Antes de delegar a Codex/Hermes, completar H01–H05 según acceso. ChatGPT puede seguir trabajando por GitHub; Claude y Gemini quedan en segunda fase. No declarar agentes activos hasta H07.
- ChatGPT/Codex: A01, A07; no editar #15 en paralelo sin coordinación.
- Hermes: B01 y, con acceso/permiso, A02; avanzar B02–B09 por contratos reales.
- Gemini: G09 y D01 cuando A07 esté listo; revisar investigación sin copiar.
- Toni: G03; coordinar disponibilidad de profesional y permisos. No enviar credenciales a agentes.
- Claude/Antigravity: esperar D03/C02 para presets, revisar código existente mientras tanto.

## Hitos
1. QA confiable (A10) y servicios reales (B07/B08).
2. Primer Short privado técnicamente validado (E07), aprobación humana (E08).
3. Web y n8n equivalentes (F05), tres ciclos locales (F10).
4. Feedback reproducible y autonomía demostrada (G12). Los 100.000 views son aspiración, no condición técnica ni promesa.

Validación del inventario: IDs únicos, referencias existentes y grafo acíclico comprobados al generarlo. No se ejecutaron tareas técnicas, renders o despliegues en esta intervención. Actualizar estados con evidencia y revisar dependencias después de merges concurrentes.

### Evidencia 17/12 · issue #5

H01 DONE para SSH y pruebas aisladas, H02/H03/H05/B01/B04 DONE en ese alcance. [Inventario y brief](benchmarks/hermes-bootstrap.md). B02 DOING (formulario confirmado en fuente, respuesta sin probar), B03 BLOCKED (servicio detenido). H07–H11 siguen sin ejecución. Sin permiso de despliegue.
H05 ampliada con dos entradas JSON y seis pruebas Linux. H06/H09 pendientes, el bloqueo local por ID no cubre varios agentes. Ver [operador](MIF_LOCAL_AUTONOMY.md).

### Actualización de operación 17/12 · #5

B02 contrato confirmado por OpenAPI autenticado, pendiente validar límites y salida real. B03 Atlantis inventariado, GEEKOM bajo demanda. H03 checkout persistente. H05 DRAFT persistente por cron y entrada de tabla n8n. [Evidencia](MIF_LOCAL_AUTONOMY.md). No cerrar H06–H11 con esta prueba de consumidor único. No existe claim distribuido para desarrollo. Las tareas de medios y sus permisos siguen independientes.
17/12 #5. [Piloto de pared](benchmarks/hermes-wall.md). B07 prueba interna ES completada, sin licencia comercial acreditada para OmniVoice. B05 comercial bloqueada para esos pesos. Variante privada con Kokoro y revisión humana pendiente. No cerrar A1–A4.
