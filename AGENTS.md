# Normas de trabajo

- Priorizar piezas originales publicables, no paneles ni infraestructura innecesaria.
- Leer BACKLOG.md, skills/README.md, skill sprint-coordination y PRs abiertas antes de tocar código; ramas pequeñas. Toni autoriza a ChatGPT a fusionar PRs listas únicamente en este repositorio tras revisar diff, dependencias, conflictos, pruebas pertinentes y checks obligatorios; usar SHA esperado, nunca forzar ni omitir checks. No fusionar borradores con bloqueos materiales o pruebas críticas pendientes.
- Cargar las demás skills por necesidad y registrar su aplicación en la PR.
- No publicar sin aprobación humana. No comprar ni acceder a credenciales.
- Validar técnica de ejercicio, licencias y originalidad antes de aprobar un video.
- Registrar pruebas reales, distinguir ejecución local, CI y GEEKOM. No inventar resultados.
- No versionar videos pesados, credenciales ni música sin permiso.

- Generación desde Estudio web y n8n mediante API/cola común. Externalizar prompts, guiones, perfiles, recetas, catálogos y parámetros a TXT/MD/JSON/CSV/YAML siempre que sea práctico; Python conserva lógica reutilizable y validaciones de seguridad. No hardcodear contenido editorial ni duplicar servicios. Ver docs/MIF_CONFIG_DRIVEN_PRODUCTION.md.

- Continuidad obligatoria: al iniciar leer docs/CURRENT_STATE.md y PRs vigentes; al terminar cada bloque material y antes de agotar contexto, guardar cambios verificables en rama/PR y actualizar checkpoint o handoff con estado, pruebas reales, bloqueos y próxima acción. No depender del chat; no hacer commits de latido ni guardar secretos. Reconciliar trabajo concurrente.
