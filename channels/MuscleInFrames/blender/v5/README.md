# V5 · primer estudio de modelado, 17 diciembre 2026

Escenas independientes de V3. Las referencias semirrealistas de la PR #21 son el objetivo visual. Los .blend locales en out/v5 contienen cuerpo, zapatos, pelo, materiales, tres cámaras y armadura MPFB. Para posar, mostrar la armadura y activar los overlays. En Skin, seleccionar Biceps.R o Biceps.L y pulsar M para conmutar la máscara naranja. La ropa se define sobre la superficie del cuerpo.

## Reproducción desde la raíz en PowerShell
Usar un entorno aislado con Python 3.11, bpy 4.5.3 y numpy 1.26.4. Elegir un directorio nuevo para preservar retoques manuales. El generador escribe de nuevo las escenas y sus vistas.

~~~powershell
$src = 'channels/MuscleInFrames/blender/v5'
$out = 'out/v5-new'
$dest = New-Item -ItemType Directory -Path "$out/data" -ErrorAction Stop
foreach ($line in Get-Content "$src/assets.sha256") {
    $sha, $asset = $line -split '  '
    $file = Join-Path $dest.FullName (Split-Path $asset -Leaf)
    Invoke-WebRequest "https://raw.githubusercontent.com/makehumancommunity/mpfb2/0bf1118c5918b60c6f86c7ad7f05fa3cf1012613/src/mpfb/data/$asset" -OutFile $file
    if ((Get-FileHash $file).Hash -ne $sha) { throw $asset }
}
python "$src/build.py" $out female
python "$src/build.py" $out male
python "$src/verify.py" $out
~~~

Datos base de [MakeHuman MPFB](https://github.com/makehumancommunity/mpfb2/tree/0bf1118c5918b60c6f86c7ad7f05fa3cf1012613/src/mpfb/data), [licencia de recursos base](https://static.makehumancommunity.org/about/license.html). No requiere instalar el complemento.

## Handoff
Windows local, Cycles CPU. Generadas seis vistas 640 × 960. Reapertura y prueba de pose derecha en memoria en las dos escenas, 163 huesos, pesos en todos los vértices y máscaras bilaterales. Blender avisó que no podía guardar la caché de extensiones de usuario. Sin CI, GEEKOM ni integración de movimientos. Pendiente afinar rostros, manos, cabello, calzado, tejidos y forma de la máscara con las fichas antes de probar la animación de curl. Conservar V3 operativa.
