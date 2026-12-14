# Sprint inicial — 2026-12-14

- [x] Implementar renderer CPU original, demo vertical y validación técnica.
- [x] Prototipo lateral de curl con trayectoria visible y revisión de tres poses en Atlantis.
- [ ] P0 Validar agarre en vista 3/4 y técnica con un profesional. No publicar la demo.
- [ ] P0 Probar build y render en GEEKOM; medir tiempo, CPU y RAM.
- [ ] P0 Añadir rutina configurable de 10–20 min, descansos, salida horizontal y Shorts complementarios.
- [ ] P0 Añadir narración española, subtítulos, música licenciada y manifiesto de procedencia.
- [ ] P0 Revisar requisitos oficiales de monetización y contenido original; no asumir una fecha de cambio sin fuente oficial.
- [ ] P1 Miniaturas, metadatos, revisión humana y métricas de audiencia.
- [ ] P2 Otros nichos y panel.

Decisión: Python/Pillow/FFmpeg CPU para una primera prueba sin costes adicionales; RTX opcional después. No se han importado datasets o videos de terceros. La prueba funcional no equivale a aprobación editorial o biomecánica.

## Orquestación (PR dependiente)

Diagnóstico del 14/12/2026 en GEEKOM: existe `projects`, falta `proyectos` y no se encontró el esquema `ai_media_factory` en `projects`. Confirmar destino antes de aprovisionar.

- [x] Implementar base de cola, API, web, Compose, workflows n8n y reparto de agentes.
- [ ] P0 Revisar permisos reales y copia de seguridad antes de crear projects.ai_media_factory.
- [x] Probar API, cola y render CPU con amf_runtime en amf_test temporal.
- [x] Preparar cronómetro de siete días en channels/MuscleInFrames/routines/.
- [ ] P0 Revisar ejercicios y transiciones del piloto de hombros, completar tomas y montar 15 min en 16:9.
- [ ] P0 Instalar servicios en GEEKOM con autorización y ejecutar smoke test desde n8n y web.
- [ ] P1 Activar actualizaciones de main revisado tras prueba de rollback (Komodo o systemd, no ambos).
- [ ] P0 Ampliar timeline, QA y licencias antes de marcar READY.
- [x] Comparar curl 3D V1/V2 en Atlantis con detalle de agarre y resaltado ilustrativo del bíceps.
- [x] Probar Blender Docker en Atlantis con Cycles CUDA y comparar V3 con V2.
- [x] Comparar V3 y V4 con base MPFB CC0 en Atlantis y registrar procedencia.
- [x] Prototipos V3 de ritmo y control en ES/EN con voces locales, subtítulos, música CC BY y manifiesto. Pendiente aprobación.

## Producción modular local
- [x] Fase 4. Skills, cuerpo y detalle RGBA, fondos, interfaz, maestro mudo y audio independiente.
- [x] Fase 5. V3 con 21 huesos por personaje. Intercambio de acciones probado en ambos sentidos.
- [ ] Revisar el agarre y la técnica con un profesional antes de publicar. Para otro movimiento,
  validar articulaciones, apoyos y encuadre. La pose de movilidad es una prueba técnica.

## Fase 6 · Revisión local
- [x] Seis animaciones de revisión V3 en Atlantis. Sentadilla sin peso, elevaciones laterales y press de hombros con dos mancuernas en ambos personajes.
- [ ] Esperar la revisión de estas tres acciones antes de ampliar la biblioteca. Revisión profesional de técnica pendiente.
- [x] Movimiento de las tres pruebas aceptado visualmente por el usuario. Añadido marcado muscular ilustrativo en ambos personajes. Revisión técnica pendiente.
