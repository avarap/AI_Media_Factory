# Skills de AI Media Factory

Lee AGENTS.md y BACKLOG.md primero. Carga únicamente las skills relevantes para la tarea, en este orden si corresponde:

| Skill | Cuándo usarla |
|---|---|
| sprint-coordination | Inicio de cada ejecución, cambios y PRs |
| fitness-content | Diseño de rutinas y guiones |
| modular-video-production | Reutilizar animaciones, separar imagen y sonido y reconstruir solo las capas afectadas |
| visual-production | Personajes, animaciones, render y QA técnico |
| audio-licensing | Voz, música, Suno y subtítulos |
| publishing-qa | Revisión previa a publicación y monetización |
| motion-catalog-review | Pre-validación de lotes V3, revisión humana y promoción al estudio |
| audience-analytics | Experimentos y decisiones según resultados |

Estas skills son instrucciones versionadas para agentes que tengan acceso al repo; no se instalan automáticamente en ChatGPT, Claude o Hermes. No requieren credenciales. Mantenerlas cortas, actualizar únicamente cuando exista un fallo o mejora demostrable.

## Integración y despliegue

- `n8n-orchestration`: workflows internos.
- `database-management`: esquema exclusivo y cola.
- `production-monitoring`: trabajos, errores y artefactos.
- `deployment`: Docker, actualizaciones y rollback.

- `shorts-virality`: selección de ideas, ganchos, tres estilos y métricas de Shorts; leer antes de generar lotes.
- Para producción local y configuración externa: docs/MIF_LOCAL_AUTONOMY.md y docs/MIF_CONFIG_DRIVEN_PRODUCTION.md.
