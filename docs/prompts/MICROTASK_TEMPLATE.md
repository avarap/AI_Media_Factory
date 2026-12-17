# Prompt universal — ejecución de microtareas

Sustituye {{TASK_ID}} por un identificador de docs/MICROTASKS.md (ejemplo: B01). Utilizable en ChatGPT, Codex, Claude/Antigravity, Gemini y Hermes. Requiere acceso a las herramientas y al repositorio correspondientes.

## Prompt

Ejecuta exclusivamente la microtarea {{TASK_ID}} de docs/MICROTASKS.md del repositorio avarap/AI_Media_Factory.

1. Lee AGENTS.md, docs/CURRENT_STATE.md, BACKLOG.md, docs/AGENT_ASSIGNMENTS.md y las skills pertinentes.
2. Comprueba las dependencias, el estado real de la tarea, los commits recientes y las PRs abiertas. No dupliques trabajo ni edites rutas asignadas a otro agente sin coordinación.
3. Ejecuta las acciones necesarias para completar la tarea en una rama exclusiva. Si la tarea es tipo E, obtén evidencia de ejecución real; si es tipo H, solicita la acción humana necesaria y no la simules.
4. Externaliza configuraciones, prompts y contenido editorial a JSON, YAML, CSV, TXT o MD; evita hardcodearlos en Python. Reutiliza la API, web, cola y n8n existentes.
5. Realiza las pruebas pertinentes y registra comandos, entorno, resultados reales y limitaciones. No declares DONE sin cumplir el criterio de aceptación.
6. Guarda los cambios, commits, PR, estado, bloqueos y siguiente acción antes de terminar o agotar el contexto. Actualiza el checkpoint o handoff y el estado de la microtarea; preserva trabajo concurrente.
7. No publiques, despliegues, compres ni accedas a credenciales sin autorización. No omitas QA, revisiones humanas ni checks obligatorios.
8. Si falta una dependencia, acceso, permiso o evidencia, registra BLOCKED y la acción exacta que lo resolvería. No inventes resultados.

## Formato de entrega

- Microtarea: {{TASK_ID}}
- Estado: TODO / DOING / BLOCKED / DONE / NA (NA requiere justificación).
- Dependencias verificadas:
- Agente / entorno:
- Rama, base SHA y commit final:
- Archivos y PR:
- Pruebas ejecutadas, resultados y pendientes:
- Criterio de aceptación y evidencia:
- Bloqueos y acción necesaria:
- Siguiente microtarea:
- Checkpoint guardado:

No rellenes campos con datos supuestos. Este prompt no otorga acceso ni autorización adicional.
