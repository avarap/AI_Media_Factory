# MV01 · estudio masculino desde tres vistas

17 diciembre 2026. Experimento aislado para la ficha hombre.png de PR #21. La entrada está fijada por SHA256. La geometría inicial usa secciones de silueta, estimaciones manuales de manos, calzado y oclusiones. Una red de coordenadas PyTorch aprende esa distancia aproximada en 1601 pasos. El campo final mezcla 65 % analítico y 35 % neuronal salvo en manos, con mayor peso analítico. El color procede de la ficha por proyección sobre vértices. La iluminación original queda incluida. Las caras ocultas son aproximaciones.

## Reproducción en Atlantis
Desde la raíz, con la imagen Docker local de ComfyUI que contiene torch, cv2, scipy, skimage y trimesh, y el entorno de bpy 4.5.3 para el render. Usar una salida nueva para no sustituir cambios manuales.

~~~powershell
$lab='channels/MuscleInFrames/blender/experiments/male_mv01'
$dest=New-Item -ItemType Directory out/male-mv01-new -ErrorAction Stop
$id=docker inspect atlantis-comfyui --format '{{.Image}}'
docker run --rm --network none --gpus all --cap-drop ALL --security-opt no-new-privileges --mount "type=bind,source=$PWD/$lab,target=/src,readonly" --mount "type=bind,source=$PWD/channels/MuscleInFrames/brand/v5/references,target=/ref,readonly" --mount "type=bind,source=$dest,target=/out" --entrypoint python3 $id -u /src/fit.py
python "$lab/render.py" $dest.FullName
~~~

## Handoff
Ejecutado localmente en RTX 4080 sin red ni modelos de pago. ComfyUI 0.44.2 consultado en lectura. Sin cola de producción, GEEKOM ni CI. Resultados locales en out/male-mv01. Reabierto MV01.blend e importado male.glb con color, 737092 triángulos y malla cerrada según trimesh. Comparar review.png y clay.png. SHA256 de ficha y tres prototipos V5 sin cambios. V3 intacta.

Solo referencia estática. Dedos estimados, bandas laterales y poco relieve facial. Sin esqueleto ni validación de movimiento. Próximo paso propuesto, transferir el aspecto a una copia con topología de animación y validar flexión y agarre.
