"""Hand material refinement for the isolated Meshy 02 scene."""
from pathlib import Path
import hashlib
import sys
import bpy
import numpy as np
from mathutils import Vector

out=Path('out/curl-meshy03').resolve()
out.mkdir(exist_ok=True,parents=True)
src=out.parent/'curl-meshy02/Meshy-Curl-02.blend'
if hashlib.sha256(src.read_bytes()).hexdigest()!='dda0c3102a72419bf48d04b257edd1e245cea78ccddff934bfa5755500ddb497':
    raise ValueError('Recheck the source geometry before applying this local adjustment')
bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False)
sc=bpy.context.scene
body=sc.objects['MIF_Athlete']
nt=body.active_material.node_tree
nodes=nt.nodes
link=nt.links.new
shader=nodes['Principled BSDF']
sc.frame_set(101)
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA'
prefs.get_devices()
for d in prefs.devices:
    d.use=d.type=='CUDA'
    if d.use:
        print(d.name,flush=True)
        sc.cycles.device='GPU'

def proof(name):
    sc.render.use_border=True
    sc.render.use_crop_to_border=True
    sc.render.border_min_x=.22
    sc.render.border_max_x=.80
    sc.render.border_min_y=.22
    sc.render.border_max_y=.60
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)

if 'diagnose' in sys.argv:
    print([(n.name,n.image.name,[i.to_node.name for i in n.outputs[0].links]) for n in nodes if n.type=='TEX_IMAGE'],flush=True)
    print([(n.name,n.inputs[1].links[0].from_node.name if n.inputs[1].links else '') for n in nodes if n.type=='MIX_RGB'],flush=True)
    proof('before')
    emission=nodes.new('ShaderNodeEmission')
    link(shader.inputs['Base Color'].links[0].from_socket,emission.inputs[0])
    link(emission.outputs[0],next(n for n in nodes if n.type=='OUTPUT_MATERIAL').inputs[0])
    proof('albedo')


def fix_crease():
    # Landmarks from the unlit skin pass, in normalized camera coordinates at frame 101.
    # Trace the crease to the evaluated surface, then attach falloff to mesh vertices.
    from mathutils.bvhtree import BVHTree
    camera=sc.camera
    graph=bpy.context.evaluated_depsgraph_get()
    obj=body.evaluated_get(graph)
    mesh=obj.data
    assert len(mesh.vertices)==len(body.data.vertices)
    points=np.array([obj.matrix_world @ p.co for p in mesh.vertices])
    tree=BVHTree.FromPolygons(points.tolist(),[p.vertices[:] for p in mesh.polygons])
    direction=camera.matrix_world.to_quaternion() @ Vector((0,0,-1))
    landmarks=[(354,184),(358,222),(346,254),(333,295),(318,337)]
    scale=camera.data.ortho_scale
    distance=np.full(len(points),np.inf)
    for start,end in zip(landmarks,landmarks[1:]):
        for x,y in np.linspace(start,end,10):
            pos=camera.matrix_world @ Vector((((238+x)-540)*scale/1920,(192-y)*scale/1920,0))
            hit,_,_,_=tree.ray_cast(pos,direction)
            if hit is None:
                raise ValueError('Missing grip landmark')
            distance=np.minimum(distance,np.linalg.norm(points-np.array(hit),axis=1))
    mask=np.clip((.017-distance)/.010,0,1)
    mask=mask*mask*(3-2*mask)
    print('mask vertices',np.count_nonzero(mask),flush=True)
    assert 8<np.count_nonzero(mask)<700
    attr=body.data.attributes.new('GripCrease.R','FLOAT','POINT')
    attr.data.foreach_set('value',mask.astype(np.float32))
    data=nodes.new('ShaderNodeAttribute')
    data.attribute_name=attr.name
    data.location=(30,990)
    original=shader.inputs['Base Color'].links[0].from_socket
    floor=nodes.new('ShaderNodeMixRGB')
    floor.blend_type='SCREEN'
    floor.inputs[0].default_value=1
    floor.inputs[2].default_value=(.495,.170,.054,1)
    floor.location=(260,1140)
    link(original,floor.inputs[1])
    # Restrict recovery to the dark pigment so the lit sides retain their texture.
    ramp=nodes.new('ShaderNodeMapRange')
    ramp.location=(15,1380)
    ramp.interpolation_type='SMOOTHERSTEP'
    ramp.inputs[1].default_value=.035
    ramp.inputs[2].default_value=.36
    ramp.inputs[3].default_value=1
    ramp.inputs[4].default_value=0
    link(original,ramp.inputs[0])
    link(ramp.outputs[0],floor.inputs[0])
    weight=nodes.new('ShaderNodeMath')
    weight.operation='MULTIPLY'
    weight.inputs[1].default_value=.66
    weight.location=(280,890)
    link(data.outputs['Fac'],weight.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB')
    mix.name=mix.label='Grip • crease recovery'
    mix.location=(510,1020)
    link(weight.outputs[0],mix.inputs[0])
    link(original,mix.inputs[1])
    link(floor.outputs[0],mix.inputs[2])
    link(mix.outputs[0],shader.inputs['Base Color'])

if 'diagnose' not in sys.argv:
    fix_crease()
    if 'proof' in sys.argv:
        proof('corrected')
        for f in (85,95,115,143):
            sc.frame_set(f)
            sc.render.resolution_percentage=52
            proof('pose'+str(f))

    if 'render' in sys.argv:
        master=out/'Meshy-Curl-03.blend'
        if master.exists():
            raise FileExistsError(master)
        sc.frame_set(1)
        sc.render.use_border=False
        sc.render.resolution_percentage=100
        sc.render.image_settings.compression=8
        sc.render.filepath='//frames/curl-'
        sc.cycles.use_denoising=True
        sc.cycles.denoiser='OPENIMAGEDENOISE'
        sc.cycles.denoising_use_gpu=True
        bpy.ops.wm.save_as_mainfile(filepath=str(master),compress=True)
        bpy.ops.render.render(animation=True)
