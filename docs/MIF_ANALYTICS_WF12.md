# WF 12 — Analítica y auditoría YouTube (solo lectura)

Plantilla: [`infra/workflows/n8n/12_youtube_analytics_readonly.json`](../infra/workflows/n8n/12_youtube_analytics_readonly.json).

## Objetivo
Automatizar en n8n la lectura diaria/manual del canal propio **sin modificar vídeos ni almacenar credenciales en Git**, separando claramente lo que exponen las APIs oficiales de lo que sigue requiriendo revisión en YouTube Studio.

## Qué automatiza
1. **Rama Data API v3 (`channels` → `playlistItems` → `videos`):**
   - Inventario real de hasta 50 vídeos recientes (visibilidad, duración ISO-8601, `views`, `likes`, `comments`).
   - **Auditoría de descripciones públicas:** marca `needs_review: true` con códigos (`DRAFT_STATUS`, `DO_NOT_PUBLISH_NOTE`, `SUGGESTED_DESCRIPTION_HEADER`, `LICENSE_PENDING_NOTE`, `MARKDOWN_HEADING`) cuando un vídeo `public` conserva texto interno de borrador.
2. **Rama YouTube Analytics API v2 (`reports`):**
   - Serie diaria de los últimos 28 días consolidados (con corte `hoy - 2 días` por el retraso habitual de YouTube Analytics): `views`, `estimatedMinutesWatched`, `averageViewDuration`, `averageViewPercentage`, `subscribersGained`, `subscribersLost`, `likes`, `shares`.

## Qué NO automatiza (revisar manualmente en Studio)
- **Impresiones de miniatura y CTR en directo:** requieren informes bulk de **YouTube Reporting API** (`channel_reach_basic_a1`), no disponibles en la REST de Analytics v2.
- **Coste, impresiones, suscriptores y vistas sucesivas de Promociones:** exclusivos de Studio → Promociones (o Google Ads API).
- **Contadores exactos de elegibilidad YPP:** exclusivos de Studio → Ingresos.
- **Tiempo real 48 h exacto y cortes de audiencia mensual:** exclusivos de Studio.

## Despliegue seguro en GEEKOM
1. Importar el JSON en n8n **como inactivo** (carpeta `MuscleinFrames`).
2. Seleccionar la credencial local `youTubeOAuth2Api` en los 4 nodos HTTP (`Consultar canal propio`, `Listar vídeos del canal`, `Consultar detalle vídeos`, `YouTube Analytics 28d`).
3. Confirmar que el OAuth incluye:
   - `https://www.googleapis.com/auth/youtube.readonly`
   - `https://www.googleapis.com/auth/yt-analytics.readonly` (para la rama inferior)
4. Ejecutar manualmente y comprobar salidas antes de plantear programación diaria o persistencia en PostgreSQL.
