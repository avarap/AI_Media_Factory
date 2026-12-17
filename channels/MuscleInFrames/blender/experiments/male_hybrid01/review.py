"""Audit the V5 copies and render a synchronized comparison."""
import bpy,sys
import numpy as np
from pathlib import Path
from math import radians
out=Path(sys.argv[1]).resolve()

def bones(arm):
    return {b.name:(b.parent.name if b.parent else '',tuple(map(tuple,b.matrix_local))) for b in arm.data.bones}
def positions(obj):
    m=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v=np.empty(len(m.vertices)*3,np.float32)
    m.vertices.foreach_get('co',v)
    return v.reshape(-1,3)
def rig():
    return next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
bpy.ops.wm.open_mainfile(filepath=str(out.parent/'v5/male.blend'),use_scripts=False)
reference=bones(rig())
for label in ('Meshy','MV01'):
    bpy.ops.wm.open_mainfile(filepath=str(out/(label+'.blend')),use_scripts=False)
    sc=bpy.context.scene
    arm=rig()
    assert bones(arm)==reference
    obj=sc.objects[label+' • V5']
    assert obj.modifiers[0].object==arm
    assert all(abs(sum(g.weight for g in p.groups)-1)<1e-4 for p in obj.data.vertices)
    if label=='Meshy':
        assert sum(bool(i.packed_file) for i in bpy.data.images)>=3
    else:
        assert len(obj.data.color_attributes)>0
    sc.frame_set(1)
    start=positions(obj)
    edges=np.empty(len(obj.data.edges)*2,np.int32)
    obj.data.edges.foreach_get('vertices',edges)
    left,right=edges.reshape(-1,2).T
    # Evaluate all edges touching the right arm, including links to the torso.
    active=(start[left,0]<-.125)&(start[left,2]>.6)&(start[left,2]<1.4)
    left,right=left[active],right[active]
    def lengths(p):
        return np.linalg.norm(p[left]-p[right],axis=1)
    base=lengths(start)
    peak=0
    for frame in range(2,50):
        sc.frame_set(frame)
        current=positions(obj)
        assert np.isfinite(current).all()
        peak=max(peak,float((lengths(current)-base).max()))
        if frame==25:
            assert np.linalg.norm(current-start,axis=1).max()>.32
        if frame==49:
            assert np.abs(current-start).max()<1e-5
    print('QA',label,'max edge growth (m)',peak,flush=True)
    assert peak<.035
    sc.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    arm.select_set(True)
    bpy.context.view_layer.objects.active=arm
    bpy.ops.export_scene.gltf(filepath=str(out/(label+'-V5.glb')),use_selection=True,
        export_format='GLB',export_animations=True,export_animation_mode='SCENE',
        export_frame_range=True,export_force_sampling=True,export_def_bones=False)

with bpy.data.libraries.load(str(out/'Meshy.blend'),link=False) as (src,dst):
    dst.objects=['Meshy • V5']
other=dst.objects[0]
sc.collection.objects.link(other.parent)
sc.collection.objects.link(other)
for model,offset in [(arm,-.46),(other.parent,.46)]:
    model.location.x=offset
    model.rotation_euler.z=radians(36)
sc.camera.data.ortho_scale=1.96
sc.render.resolution_x=960
sc.render.resolution_y=960
sc.cycles.samples=4
sc.render.use_persistent_data=True
sc.render.filepath=str(out/'compare/frame-')
sc.render.image_settings.file_format='PNG'
sc.frame_end=48
bpy.ops.render.render(animation=True)
