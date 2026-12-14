---
name: visual-production
description: Crear y validar animaciones originales y renders reproducibles en Linux CPU o GPU opcional.
---
# Visual production

- Para fitness, V3 es la referencia estética elegida. V2 y V4 son experimentos. Seguir [V3](../../channels/MuscleInFrames/blender/V3.md) en Atlantis con Blender Docker y Cycles CUDA. Verificar el dispositivo habilitado. No dar por disponible OptiX.
- Usar el mismo esqueleto y las mismas acciones para ambos personajes. Probar cambios primero en poses clave. Revisar articulaciones, agarre, alineación de las dos cámaras y transparencia. La prueba de movilidad no valida un ejercicio.
- Conservar las placas RGBA separadas del fondo, reloj y textos. Para cambios de montaje usar modular-video-production.
- Mantener personaje, paleta, tipografía, cámara y proporciones consistentes. Usar assets propios o con licencia documentada.
- Para ejercicios, comprobar poses inicial/intermedia/final, estabilidad, trayectoria, oclusiones, agarre y sincronización; vista lateral o tres cuartos cuando ayude.
- Exportar MP4 H.264 y yuv420p; Shorts 9:16 y largos 16:9. Mantener texto dentro de zonas seguras y legible en móvil.
- Probar resolución, duración, frames, codecs, sincronía, ausencia de cuadros corruptos y congelaciones no intencionadas; inspección visual real antes de aprobación.
- Medir tiempo de render, RAM/CPU y errores en el equipo donde se ejecute. No confundir pruebas de CI con pruebas del GEEKOM.

Entregable: comando reproducible, preview, ffprobe y revisión visual. Marcar prototipos como no publicables.

En los ejercicios V3 incluir el foco muscular ilustrativo y comprobar su visibilidad en ambos personajes durante el movimiento. Mantener la versión limpia para comparar. Etiquetar únicamente las zonas que se distinguen en cámara.
