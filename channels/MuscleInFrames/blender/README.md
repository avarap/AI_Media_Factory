# Blender en Atlantis

Directorio de trabajo para todos los comandos desde el repositorio: cd channels/MuscleInFrames.

Usar [V3 por capas](V3.md) para producción. Los comandos siguientes reproducen los experimentos previos.

## Curl V3 original

Blender 4.5.6 y FFmpeg dentro de Docker Desktop Linux. El render usa Cycles CUDA.
La composición local en Windows usa Python, Pillow, Arial Bold e imageio-ffmpeg.
Ejecutar en PowerShell desde la carpeta del canal. Usar un directorio dedicado con la referencia
`curl-3d-v2.mp4` de 720 × 1280, 24 fps y 30 s. La V3 reutiliza su cabecera y pie.
Los archivos de salida de V3 se sobrescriben.

```powershell
$root = (Resolve-Path ..\..\out).Path
New-Item -ItemType Directory -Force "$root\v3" | Out-Null
docker --context desktop-linux build -t amf-blender:4.5.6 ./blender
$argsGPU = @('--rm','--network','none','--gpus','all','--mount',"type=bind,source=$PWD/blender,target=/src,readonly")
docker --context desktop-linux run @argsGPU amf-blender:4.5.6 -P /src/cycles_config.py
docker --context desktop-linux run @argsGPU --mount "type=bind,source=$root/v3,target=/out" amf-blender:4.5.6 -P /src/curl.py
python blender/compose.py $root
```

Para inspeccionar tres poses, insertar `-e PREVIEW=1` antes del nombre de imagen en el render.
Completar después el render de 49 poses antes de componer. La escena editable contiene
una subida (fotogramas 0–48) y dos cámaras. La composición invierte las poses al bajar
y repite el ciclo seis veces. El codo es un pivote animado y el bíceps una geometría
ilustrativa. La revisión biomecánica y la de derechos de publicación siguen pendientes.

## V4 y procedencia

Se usaron exclusivamente datos de [MPFB](https://github.com/makehumancommunity/mpfb2/tree/0bf1118c5918b60c6f86c7ad7f05fa3cf1012613/src/mpfb/data).
La [licencia de los recursos básicos](https://static.makehumancommunity.org/about/license.html)
es CC0 y [permite el uso comercial](https://static.makehumancommunity.org/mpfb/faq/can_i_sell_models.html).
No se ejecuta el complemento. El manifiesto fija la malla, los cuatro targets,
la definición del esqueleto y los pesos. Los materiales, ropa, pelo y mancuerna
se generan en Blender. La referencia de vídeo V3 aporta los rótulos.
Queda pendiente la revisión de la pieza final, incluida la tipografía.

Desde la carpeta del canal, con la V3 previa en `../../out/v3`, el mismo contexto y argumentos de Docker:

```powershell
$rev = '0bf1118c5918b60c6f86c7ad7f05fa3cf1012613'
$dest = New-Item -ItemType Directory -Force "$root/v4"
foreach ($line in Get-Content blender/experiments/v4/mpfb-cc0.sha256) {
    $sha, $asset = $line -split '  '
    $file = Join-Path $dest.FullName (Split-Path $asset -Leaf)
    if (!(Test-Path -LiteralPath $file)) {
        Invoke-WebRequest "https://raw.githubusercontent.com/makehumancommunity/mpfb2/$rev/src/mpfb/data/$asset" -OutFile $file
    }
    if ((Get-FileHash $file).Hash -ne $sha) { throw "SHA256 incorrecto en $asset" }
}
docker --context desktop-linux run @argsGPU --mount "type=bind,source=$root/v4,target=/out" amf-blender:4.5.6 -P /src/curl_v4.py
python blender/compose.py $root --v4
```

La escena contiene una subida animada. Se agruparon los pesos para controlar
los brazos, muñecas y dedos. El resto del cuerpo queda fijo. El agarre es
cinemático, sin simulación de contacto. El color representa la fase del gesto.
