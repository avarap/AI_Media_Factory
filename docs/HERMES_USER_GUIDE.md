# Hermes — guía operativa diaria para Toni

Actualizada 18/12/2026. **No reinstales Hermes ni crees un segundo scheduler.** Según la evidencia del 17/12, GEEKOM ya tiene un consumidor de borradores cada 5 minutos, n8n y estado persistente. El piloto de pared se renderizó y subió en privado mediante una prueba manual. Esta guía no verifica el estado actual del servidor, no activa nada nuevo y no habilita publicación.

## 1. Comprobar el sistema (una vez y tras reinicios)

Desde Atlantis, en PowerShell o terminal:

```sh
ssh geekom
docker ps --format '{{.Names}} {{.Image}} {{.Status}}'
free -h
df -h /
curl -fsS http://127.0.0.1:8091/ready
```

Localiza el nombre real del contenedor Hermes en la salida. En la misma sesión Linux, sustituye NOMBRE_REAL (no es el nombre confirmado de un contenedor):

```sh
HERMES_CONTAINER=NOMBRE_REAL
docker exec "$HERMES_CONTAINER" hermes cron --help
docker exec "$HERMES_CONTAINER" hermes cron list
docker exec "$HERMES_CONTAINER" hermes cron status
```

Busca un único trabajo **MIF-DRAFT**. Si no está activo, no crees otro ni reinicies servicios por tu cuenta: revisa [el procedimiento existente](MIF_LOCAL_AUTONOMY.md#operación-continua--17122026). Para consultar historial usa `hermes cron runs --help` dentro del contenedor y después la sintaxis de esa versión con el ID local. Comprueba el checkout fijado y el estado (solo lectura):

```sh
docker exec "$HERMES_CONTAINER" git -C /opt/data/amf/repo rev-parse HEAD
docker exec "$HERMES_CONTAINER" ls -ld /opt/data/amf/state
```

No ejecutar git pull en el checkout fijado, ni mostrar env, tokens o configuración interpolada. Los comandos se basan en el despliegue documentado, no en una conexión nueva. Documentación CLI: https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/cron.md.

## 2. Usar n8n: método recomendado, sin escribir código

1. Abre tu n8n habitual en GEEKOM. Carpeta **MuscleinFrames**.
2. Abre el workflow **Muscle In Frames · Operador de borradores** y la tabla **MIF_Hermes_Drafts**. No clones el workflow. Confirma conexión y cron existentes.
3. En el Estudio de AMF consulta ejercicios disponibles y revisados. Usa el ID exacto del catálogo, no el nombre traducido; no supongas que un movimiento nuevo está aprobado.
4. Añade una fila nueva con los cinco campos. Ejemplo de prueba editorial (solo si no existe el ID y el ejercicio sigue disponible):

| task | format | style | exercise | enabled |
|---|---|---|---|---|
| MIF-20261218-wall-core-01 | Short | CORE | wall | true |

Ejemplo alternativo: nuevo ID, Routine, CORE, wall, true. No reutilices IDs con entradas distintas. Short acepta CORE, ANATOMY o HOOK; Routine genera una propuesta usando la configuración actual de UN movimiento, no garantiza 15 minutos ni una rutina completa de varios ejercicios. Para el contenido de oficina usa un brief más amplio en el Estudio o revisión editorial; no fuerces múltiples IDs en el campo exercise.

5. Espera al próximo ciclo (5 min nominales más tiempo de inferencia). El cron sin agente ejecuta el script existente, que invoca Hermes de forma acotada; el modelo no recibe shell/herramientas.
6. Comprueba el historial del cron y el JSON privado (sustituye ID por tu fila):

```sh
docker exec "$HERMES_CONTAINER" cat /opt/data/amf/state/MIF-20261218-wall-core-01.json
```

El JSON es la fuente de resultado; la tabla es intención, no hay sincronización inversa. No lo compartas completo si contiene información privada. Si el archivo no existe espera un ciclo y revisa el workflow/cron.
7. Si sale DRAFT, revisa gancho, hipótesis, técnica y coherencia. Desactiva la fila procesada (enabled=false) para archivarla; conserva el JSON. No se genera vídeo ni se publica desde este cron.

| Estado | Qué haces |
|---|---|
| RUNNING | Esperar; no tocar lock ni repetir en paralelo |
| DRAFT | Revisar, archivar fila; pasar a Estudio o cola autorizada |
| FAILED | Desactivar fila, investigar reason; máximo dos intentos por ID; nuevo ID solo tras corregir y descartar duplicados |
| Sin archivo / 403 | Verificar tabla activa, red y webhook restringido; no quitar protección ni recrear el flujo |

## 3. De borrador a vídeo

- **Rutinas largas**: abre el Estudio desde Homepage o por el túnel descrito en [DEPLOY_FACTORY.md](DEPLOY_FACTORY.md); selecciona plantilla o ejercicios revisados, ajusta tiempos y genera un borrador mediante la API/cola existente. Un operador autorizado puede enviar la request validada de Routine a /v1/jobs/custom según ese contrato; conserva idempotency_key al reintentar. No es el camino de Shorts.
- **Shorts**: reutilizar el piloto privado [hermes-wall.md](benchmarks/hermes-wall.md). El renderer existente cubre específicamente wall y placas V3 femeninas; no generalizar a otros ejercicios sin implementar y validar adaptador. La PR #30 está en borrador, sin pruebas críticas; no usar su modo nuevo hasta integrar. El arranque del worker de Shorts por la cola común está pendiente.
- **Atlantis**: usar RTX 4080 para nuevas animaciones/rig V5 o recursos ComfyUI cuando esté disponible y autorizado; no hace falta mantenerlo encendido para la cola editorial. GEEKOM monta con placas existentes cuando el renderer lo admite. Evitar descargar modelos automáticamente.
- **Voz**: Kokoro local usado en salida final del piloto con revisión de licencia; VoiceStudio/OmniVoice fue diagnóstico no comercial excluido. No asumir licencia comercial de otras voces, Meshy o música. Registrar procedencia y licencia por asset.
- **QA**: revisar MP4 completo, técnica con profesional, encuadre, texto, audio, SRT, manifest, licencia y SHA-256 final. DRAFT hasta que aprobaciones humanas válidas permitan READY. No programar ni publicar ni cambiar visibilidad de YouTube desde Hermes.

## 4. Prompts de uso interactivo (opcionales)

Úsalos en tu sesión de Hermes existente, como consulta editorial; no sustituyen n8n ni conceden permisos. No enviar credenciales. Si Hermes no tiene acceso al repo, facilítale los documentos necesarios o pide que declare bloqueo.

> Lee AGENTS.md, BACKLOG.md, docs/CURRENT_STATE.md y las skills fitness-content, audience-analytics y shorts-virality del repo revisado. Actúa como editor de Muscle In Frames. Propón un breve original en español para una rutina después de oficina de 10–15 minutos, sin saltos. Usa únicamente movimientos del catálogo revisado; si falta evidencia marca BLOCKED. Devuelve objetivo, lista de movimientos, tiempos, títulos, gancho, alternativa, dos Shorts útiles y revisión requerida. No ejecutes herramientas de escritura, compras, publicaciones ni despliegues. No afirmes que has renderizado. 

> Analiza esta tabla de métricas de Studio: [pegar cifras sanitizadas con fechas/ventanas y origen]. Separa tráfico pagado, orgánico y métrica YPP. Da una hipótesis, una variable a probar, dos próximos briefs y qué métrica recoger en 24/72 h. No sumes ventanas incompatibles ni inventes datos.

> Revisa los estados DRAFT/FAILED que te proporciono; devuelve por ID un bloqueo, evidencia y siguiente paso. No borres locks, no cambies el cron, no ejecutes comandos ni promociones automáticamente.

Estos prompts generan propuestas, no filas del feed por sí solos. El consumidor actual usa su prompt/perfil fijo y únicamente cuatro campos editoriales; no carga automáticamente todas las skills ni admite un prompt libre por encargo.

## 5. Rutina de operador (10–15 min/día)

- 5 min: recoger Studio (24 h, 72 h, 7 d por pieza), pestaña Ingresos con fecha de corte y métricas de campaña por separado. Sin datos válidos actuales usar desconocido, no cero. No aumentar presupuesto.
- 3 min: elegir una pieza privada existente o un único brief nuevo, revisar catálogo y añadir una fila. Prioridad: oficina, movilidad, espalda; conservar reto 21 días.
- 5 min: revisar el DRAFT y seleccionar producción, anotar la decisión y el bloqueo, dar feedback al responsable. No publicar sin revisión.
- Semanal: Toni decide hasta 3 largos y 5–7 Shorts si pasan QA. ChatGPT/Codex mantienen cola y pipeline; Claude mejora los 3D; Gemini ayuda a investigación y guiones. Hermes opera/editorializa, no desarrolla servicios autónomamente. Las IA externas se coordinan por PR y handoff manual mientras no haya contrato autorizado.

## 6. Siguiente hito técnico

Revisar PR #30 y comprobar render offline aprobado; integrar el arranque de Shorts en la cola ya existente con claim, timeout y deduplicación. Después demostrar tres ciclos privados consecutivos con trazabilidad, QA, persistencia y feedback de métricas. No instalar otro scheduler, no habilitar nuevas herramientas del modelo y no inferir autonomía A1–A4 a partir de un piloto.

Referencias: [estado](CURRENT_STATE.md), [plan de crecimiento](MIF_GROWTH_SPRINT.md), [reparto](AGENT_ASSIGNMENTS.md), [autonomía local](MIF_LOCAL_AUTONOMY.md), [microtareas](MICROTASKS.md).
