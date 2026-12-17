"""Confirm identical evaluated geometry, camera and activation in both scenes."""
import bpy
import hashlib
from pathlib import Path
import numpy as np

def inspect(version):
    src=Path(f'out/curl-meshy{version}/Meshy-Curl-{version}.blend').resolve()
    bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False)
    sc=bpy.context.scene
    body=sc.objects['MIF_Athlete']
    assert len(sc.objects['SmartRigArmature'].data.bones)==54
    assert (body.data.attributes.get('GripCrease.R') is not None)==(version=='03')
    assert all(im.packed_file for im in bpy.data.images if im.source=='FILE')
    assert sc.frame_end==168 and sc.render.fps==24
    hashes=[]
    for f in range(1,169):
        sc.frame_set(f)
        deps=bpy.context.evaluated_depsgraph_get()
        digest=hashlib.sha256()
        for o in (body,sc.objects['Dumbbell_R']):
            ev=o.evaluated_get(deps)
            coords=np.empty(len(ev.data.vertices)*3,np.float32)
            ev.data.vertices.foreach_get('co',coords)
            digest.update(coords.tobytes())
            digest.update(np.array(ev.matrix_world).tobytes())
        digest.update(np.array(sc.camera.matrix_world).tobytes())
        value=body.active_material.node_tree.nodes['Curl • intensity'].inputs[1].default_value
        hashes.append((digest.hexdigest(),sc.camera.name,sc.camera.data.ortho_scale,value))
    return hashes

old=inspect('02')
new=inspect('03')
diff=[k for k,(a,b) in enumerate(zip(old,new),1) if a!=b]
assert not diff,diff
print('PASS: identical evaluated positions, camera framing and biceps gain on all 168 frames')
