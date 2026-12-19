---
name: audience-analytics
description: Medir rendimiento y priorizar experimentos sin inventar métricas.
---
# Audience analytics

- Recoger datos de YouTube Studio autorizados por video y fecha: impresiones, CTR, duración media, retención, visualizaciones, suscriptores y horas válidas para YPP. Shorts: distinguir vistas y vistas válidas/engaged según definición vigente.
- Comparar piezas con edad y formato equivalentes; separar Shorts de largos. Registrar tamaño de muestra y procedencia.
- Elegir una hipótesis y una variable principal por experimento (gancho, miniatura, ritmo o duración); evitar atribuir causalidad a cambios simultáneos.
- Priorizar retención y suscriptores cualificados, y horas válidas para largos. No comprar tráfico ni usar engagement artificial.
- Registrar costes por pieza, horas humanas y tiempo de render. Escalar solo formatos con señales reproducibles; retirar formatos sin valor.
- Sin datos reales, definir experimento y no inventar resultados.

Entregable: tabla de métricas, hallazgo con limitaciones, decisión y próximo test.

## Tráfico pagado y YPP
- Mantener métricas generales, campaña pagada y elegibilidad YPP como fuentes distintas, con fecha de corte y ventana. No restar vistas o suscripciones de campaña a totales con ventanas distintas. Registrar desconocido como null; cero histórico no equivale a cero actual.
- Promociones no computan para umbrales YPP. Usar Ingresos como referencia; revalidar política oficial https://support.google.com/youtube/answer/16869935 y https://support.google.com/youtube/answer/12843009 cuando corresponda.
- Recoger peticiones de rutinas sin nombres de espectadores; agrupar tópicos y convertir la demanda en brief con catálogo revisado. Escalar por retención, horas válidas y usuarios recurrentes, no solo adquisición pagada. No subir capturas privadas ni datos financieros a repo público.


- Para MIF, registrar CTR, retención a 9 y 63 s en largos y punto de caída/retención a 5 s en Shorts; ventanas 24/72/168 h, denominador y fuente cuando se conozcan. Base aportada 18/12 en channels/MuscleInFrames/analytics/2026-12-18-retention-feedback.json. No extrapolar causalidad ni confundir retención >100% con porcentaje de personas.
