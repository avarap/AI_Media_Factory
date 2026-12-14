# Sprint inicial — 2026-12-14

- [x] Implementar renderer CPU original, demo vertical y validación técnica.
- [ ] P0 Revisar visualmente el curl (plano sagital/3/4, agarre, trayectoria, técnica) con profesional; mejorar diseño del personaje y animación. No publicar la demo.
- [ ] P0 Probar build y render en GEEKOM; medir tiempo, CPU y RAM.
- [ ] P0 Añadir rutina configurable de 10–20 min, descansos, salida horizontal y Shorts complementarios.
- [ ] P0 Añadir narración española, subtítulos, música licenciada y manifiesto de procedencia.
- [ ] P0 Revisar requisitos oficiales de monetización y contenido original; no asumir una fecha de cambio sin fuente oficial.
- [ ] P1 Miniaturas, metadatos, revisión humana y métricas de audiencia.
- [ ] P2 Otros nichos y panel.

Decisión: Python/Pillow/FFmpeg CPU para una primera prueba sin costes adicionales; RTX opcional después. No se han importado datasets o videos de terceros. La prueba funcional no equivale a aprobación editorial o biomecánica.

## Orquestación (PR dependiente)

- [x] Implementar base de cola, API, web, Compose, workflows n8n y reparto de agentes.
- [ ] P0 Validar integración PostgreSQL en amf_test y roles/esquema proyectos.ai_media_factory; revisar PR.
- [ ] P0 Instalar servicios en GEEKOM con autorización y ejecutar smoke test desde n8n y web.
- [ ] P1 Activar actualizaciones de main revisado tras prueba de rollback (Komodo o systemd, no ambos).
- [ ] P0 Ampliar timeline, QA y licencias antes de marcar READY.
