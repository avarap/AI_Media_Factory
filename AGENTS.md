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


## Prioridad vigente — Muscle In Frames (18/12/2026)

- P0: español primero, inicio activo antes de 10 s en largos, respuesta visual antes de 5 s en Shorts error/correcto, título en español y miniatura de beneficio breve verificable; cuerpo completo sin material como primer formato. Preservar recetas publicadas; nuevos IDs para variantes y encargos Hermes tras cambios de prompt/skill.
- P1: medir resultados comparables por vídeo, ventana, muestra y fuente de tráfico; usar datos aportados, no inventar resultados. P2: doblaje inglés y otros nichos aplazados, salvo correcciones críticas o dependencias.
- Usar `python -m factory.editorial <brief.json>` para prevalidar los nuevos briefs; no equivale a aprobación de render, técnica, idioma real, licencias o publicación. Ver docs/MIF_GROWTH_SPRINT.md.

- Prioridad operativa: Estudio para tópicos, rutinas y selección HUD; n8n y API/cola común para producción automatizada DRAFT de largos/Shorts. No crear un workflow ni exigir Docker manual por vídeo. Ver docs/MIF_AUTOMATED_PRODUCTION.md. Mantener publicación humana y no confundir hipótesis de viralidad con garantía.
