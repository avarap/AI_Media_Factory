"""Confirm that both GLBs can be imported and still move in Blender."""
import bpy,sys
from pathlib import Path
out=Path(sys.argv[1])
for label in ['MV01','Meshy']:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.fps=24
    bpy.ops.import_scene.gltf(filepath=str(out/(label+'-V5.glb')))
    rig=next(o for o in sc.objects if o.type=='ARMATURE')
    obj=next(o for o in sc.objects if o.type=='MESH')
    assert len(rig.data.bones)==163 and rig.animation_data.action
    if label=='MV01':
        assert len(obj.data.color_attributes)>0
    else:
        assert len(bpy.data.images)>=3
    wrist=rig.pose.bones['wrist.R']
    sc.frame_set(1)
    start=(rig.matrix_world @ wrist.head).copy()
    sc.frame_set(25)
    distance=(rig.matrix_world @ wrist.head-start).length
    assert distance>.25
    print('PASS',label,distance,flush=True)
