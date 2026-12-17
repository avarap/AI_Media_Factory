# Hermes · auditoría del 17/12/2026

Codex por SSH autorizado. Base 3826c381797eaa380b0fa9a8595fcc21bb87cf65, rama codex/hermes-draft. Sin PR abiertas al inicio, issue #5. Checkout Windows limpio antes de cambiar de rama. En el contenedor Hermes, git ls-remote y clone --depth=1 anónimo en temporal devolvieron el mismo SHA. Leídos skills/shorts-virality/SKILL.md y approved_moves()["squat"] (Sentadilla). No hay checkout AMF persistente verificado.

## Interfaces observadas

- nproc, free -h, df -h /: 24 CPU lógicas, 26 GiB RAM (21 disponibles), 213 GiB libres en raíz. docker ps -a e inspect selectivo: Hermes Docker 0.23.0, Python 3.14.9, Git, curl, volumen persistente de datos, unless-stopped. Usuario del contenedor root. No montar socket Docker ni dar shell al modelo.
- Red compartida interna. Desde Hermes, GET de Ollama 0.34.0 /api/version, n8n 2.49.9 /healthz y AMF /health, /ready y /catalog dieron 200. Desde n8n, fetch de /ready dio 200. AMF /openapi.json dio 404. Código desplegado confirma POST /v1/jobs/custom y GET /v1/jobs/{job_id}. PostgreSQL 17.11 acepta conexiones (pg_isready local y TCP). Sin consultas ni escrituras SQL. Mantener API → cola → worker, sin acceso SQL desde el modelo.
- VoiceStudio 0.5.7 según pyproject. GET /openapi.json y /generate dieron 401. backend/api/routers/generation.py:1825 define POST /generate con formulario text obligatorio, language, instruct, speed y ref_audio opcionales. backend/main.py registra routers. No probado POST, formato de retorno, voces, límites ni licencias. B05 antes de B07.
- ComfyUI ROCm detenido (137 hace cinco semanas, causa desconocida). Puerto declarado 8188, sin contrato vivo confirmado. B03 bloqueada en versión, nodos y workflows. No reiniciar automáticamente.
- Blender solo comprobado como imagen CPU 4.5.6 con entrada en modo background, sin render ni verificación del ejecutable. FFmpeg 8.0.1 en host, ausente del PATH de Hermes. No instalar allí.

## Selección provisional

Una petición por modelo desde el contenedor a Ollama /api/generate, sin modelos residentes al inicio. JSON, think false, temperatura 0, contexto 2048, máximo 160 tokens. Mismo pedido de Short CORE sobre tempo de sentadilla. Tiempos total_duration y eval_count/eval_duration, no latencia garantizada.

| Modelo | s | tokens/s | Resultado |
|---|---:|---:|---|
| qwen3:4b-instruct | 5,90 | 24,65 | JSON válido, confundió retención con mantenimiento del movimiento |
| gemma4:12b | 11,06 | 17,36 | JSON válido, hipótesis sobre audiencia |

Conservar Gemma, ya predeterminado. Sin fallback automático. Repetir con más briefs antes de extrapolar. Prueba directa de Ollama, separada de la ejecución Hermes.

## H05 · ejecución independiente del modelo

La CLI chat con HOME y HERMES_HOME temporales falló por profile_mismatch. No se alteró el gateway. En el mismo checkout temporal, Python del contenedor con run_agent.AIAgent, proveedor custom local, un turno, sin memoria ni herramientas (len(agent.tools) = 0), devolvió:

```json
{"id":"H05","exercise":"squat","format":"Short","style":"CORE","status":"DRAFT","hook":"¿Vas muy rápido en sentadillas?","hypothesis":"La corrección del tempo de ejecución mejora la retención al resolver un error técnico común de forma inmediata."}
```

Hipótesis editorial sin validar. Ningún render ni publicación. La ejecución fue iniciada por Codex, sin sesión autónoma permanente ni prueba de coordinación H07.
