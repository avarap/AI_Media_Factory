---
name: visual-production
description: Crear y validar animaciones originales y renders reproducibles en Linux CPU o GPU opcional.
---
# Visual production

- Empezar por Python/Pillow/FFmpeg; Blender/Godot solo si una prueba demuestra mejora suficiente. GPU RTX opcional. No asumir acceso al GEEKOM.
- Mantener personaje, paleta, tipografía, cámara y proporciones consistentes. Usar assets propios o con licencia documentada.
- Para ejercicios, comprobar poses inicial/intermedia/final, estabilidad, trayectoria, oclusiones, agarre y sincronización; vista lateral o tres cuartos cuando ayude.
- Exportar MP4 H.264 y yuv420p; Shorts 9:16 y largos 16:9. Mantener texto dentro de zonas seguras y legible en móvil.
- Probar resolución, duración, frames, codecs, sincronía, ausencia de cuadros corruptos y congelaciones no intencionadas; inspección visual real antes de aprobación.
- Medir tiempo de render, RAM/CPU y errores en el equipo donde se ejecute. No confundir pruebas de CI con pruebas del GEEKOM.

Entregable: comando reproducible, preview, ffprobe y revisión visual. Marcar prototipos como no publicables.
