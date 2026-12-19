# Muscle In Frames · prueba ES/EN privada · n8n 2.49.9

1. Descomprime y usa Import from File con MIF-11-privado.json. Incluye el vídeo español sin texto incrustado y los dos SRT. Trátalo como material privado. No requiere instalar 04–10, migrar la base ni montar directorios. Déjalo inactivo y ejecútalo manualmente.
2. En los 7 nodos HTTP selecciona la misma credencial YouTube OAuth2 API del canal. Si la de investigación es de solo lectura, usa otra con https://www.googleapis.com/auth/youtube.force-ssl y autorízala en Google. No pegues tokens. YouTube Data API v3 debe estar habilitada.
3. Ejecuta con subirPrivado=false. El nodo Simulación OK devuelve el nombre e ID del canal. Comprueba en Studio que es el tuyo. Si el título difiere, corrige canal en Prueba antes de continuar.
4. En Prueba pega canalId, activa subirPrivado y deja videoId vacío para una primera subida. Ejecuta una sola vez, sin ejecuciones paralelas. El vídeo se sube en privado, sin avisar a suscriptores. No hay publicación automática. Comprueba el resultado en Studio.
5. Guarda el id de Subir privado y ponlo en videoId para repetir la comprobación o recuperar subtítulos pendientes con subirPrivado=true. Si falla después del POST o no hay respuesta, busca primero el vídeo privado en Studio. El guardado de ejecuciones está desactivado. El filtro por título solo cubre las últimas 50 subidas. Nunca reintentes a ciegas.
6. verified=true requiere vídeo procesado y ambas pistas de subtítulos en estado serving. Si sigue procesando, espera y repite con videoId. Si una pista ya existe pero ha fallado, revísala en Studio. El flujo no sobrescribe ni elimina pistas.
7. En YouTube Studio de escritorio, Idiomas > vídeo > Inglés > Audio, añade MIF-3x.en.m4a si tu canal dispone de la función. Comprueba en el reproductor privado el audio y los subtítulos por separado. verified no comprueba el doblaje. Si ya hay doblaje automático, revísalo antes de cualquier sustitución.
8. Escucha ambas voces, revisa técnica, derechos de uso y audiencia antes de decidir sobre publicación. El piloto no cambia la configuración de audiencia del canal.

Alcance: este paquete prueba el transporte de una pieza preparada. No genera nuevos ejercicios, traducciones ni voces en GEEKOM. La mezcla inglesa se preparó con Tori (HeyGen) y la española con Montserrat. La plantilla pública requiere empaquetado local. El JSON privado del ZIP ya está listo.

## Reconstrucción local del piloto

Desde la raíz, ejecuta `python3 infra/n8n/pack_short.py /ruta/MIF-3x-ES.mp4 /ruta/MIF-11-privado.json` con el máster exacto del paquete privado y una salida nueva fuera del repositorio. La plantilla sin medios queda fuera del instalador 04–09. No versionar el JSON empaquetado. Pruebas con `node --test tests/test_youtube_private.js`.
