from pathlib import Path
import sys, json, hashlib
from math import radians, pi, cos
import bpy
import numpy as np
from mathutils import Vector, Quaternion, Euler, Matrix
from mathutils.bvhtree import BVHTree

out=Path('out/curl-meshy02').resolve()
out.mkdir(parents=True,exist_ok=True)
if (out/'Meshy-Curl-02.blend').exists():
    raise FileExistsError('Keep the completed study. Use a fresh working directory with the source under out/male-v5-final.')
src=out.parent/'male-v5-final/MIF-Male-V5.blend'
if hashlib.sha256(src.read_bytes()).hexdigest()!='822bffcf2314d7837ea9918def76671e73c3aeadf81d45098937803b5cf35512':
    raise ValueError('Different source mesh. Recalibrate grip offsets before rendering.')
bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False)
sc=bpy.context.scene
arm=sc.objects['SmartRigArmature']
body=sc.objects['MIF_Athlete']
db=sc.objects['Dumbbell_R']
bones=arm.pose.bones
def bone(n):
    return bones['mixamorig:Right'+n]
def coords(o):
    mesh=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v=np.empty(len(mesh.vertices)*3,np.float32)
    mesh.vertices.foreach_get('co',v)
    return v.reshape(-1,3)
def transform(m,v):
    m=np.asarray(m)
    return v @ m[:3,:3].T+m[:3,3]
def local():
    bpy.context.view_layer.update()
    return transform(db.matrix_world.inverted() @ body.matrix_world,coords(body))
fingers=['Index','Middle','Ring','Pinky','Thumb']
regions={n:[] for n in fingers+['Palm']}
for p in body.data.vertices:
    label=body.vertex_groups[max(p.groups,key=lambda g:g.weight).group].name
    if 'RightHand' in label:
        regions[next((n for n in fingers if n in label),'Palm')].append(p.index)
cfg=json.loads(Path(__file__).with_name('pose.json').read_text())
assert len(bones)==54 and db.parent_bone==bone('Hand').name
def stats(label):
    v=local()*1000
    print(label,'minimum radius mm', {key:round(float(np.linalg.norm(v[ids,:2],axis=1).min()),2) for key,ids in regions.items()},flush=True)
stats('original')
# Slightly adduct the little finger toward the ring finger.
bone('HandPinky1').rotation_euler.x+=radians(4)
# Fit measured across the palm and all five digits in handle-local coordinates.
tilt=Vector((0,0,1)).rotation_difference(Vector(cfg['slope']).normalized())
db.matrix_world=db.matrix_world @ Matrix.Translation(Vector(cfg['offset_mm'])*.001) @ tilt.to_matrix().to_4x4()
bpy.context.view_layer.update()
db.matrix_world=db.matrix_world @ Matrix.Translation((0,0,-.0065))
for p in db.data.vertices:
    p.co.z+=.011 if p.co.z>0 else -.011
bevel=db.modifiers.new('Soft rim','BEVEL')
bevel.width=.002
bevel.segments=3
bevel.limit_method='ANGLE'
db.modifiers.new('Plate normals','WEIGHTED_NORMAL')
# A closed proxy excludes the metal core after skin deformation.
bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.0174,depth=.16)
proxy=bpy.context.object
proxy.name='Contact • handle'
proxy.parent=db
proxy.matrix_basis=Matrix.Identity(4)
proxy.hide_render=True
proxy.display_type='WIRE'
proxy.hide_set(True)
group=body.vertex_groups.new(name='Contact.R')
group.add(sum(regions.values(),[]),1,'REPLACE')
wrap=body.modifiers.new('Contact • grip','SHRINKWRAP')
wrap.target=proxy
wrap.wrap_method='NEAREST_SURFACEPOINT'
wrap.wrap_mode='OUTSIDE'
wrap.vertex_group=group.name
stats('fit')
# Local smoothing of the elbow only, after dual-quaternion skinning.
fore=bone('ForeArm')
elbow=np.array(fore.bone.head_local)
co=np.array([p.co[:] for p in body.data.vertices])
radius=np.linalg.norm(co-elbow,axis=1)
eg=body.vertex_groups.new(name='Elbow.R')
for idx in np.flatnonzero(radius<.103):
    eg.add([int(idx)],float(np.clip((.103-radius[idx])/.05,0,1)),'REPLACE')
sm=body.modifiers.new('Elbow • crease','CORRECTIVE_SMOOTH')
sm.vertex_group=eg.name
sm.iterations=4
sm.factor=.42
sm.smooth_type='LENGTH_WEIGHTED'
sm.use_pin_boundary=False
# Use continuous, rest-space coordinates to shade the muscle, including the lateral view.
nt=body.active_material.node_tree
nodes=nt.nodes
link=nt.links.new
shader=nodes.get('Principled BSDF')
mix=nodes['Biceps.R']
mix.mute=False
def mathnode(op,x,y):
    n=nodes.new('ShaderNodeMath')
    n.operation=op
    n.location=(x,y)
    return n
def attr(name,x,y):
    n=nodes.new('ShaderNodeAttribute')
    n.attribute_name=name
    n.location=(x,y)
    return n
mask=attr('Flex.R',-630,-1000)
uv=attr('FlexUV.R',-630,-1260)
wave=nodes.new('ShaderNodeTexWave')
wave.location=(-375,-1250)
wave.bands_direction='X'
wave.inputs['Scale'].default_value=4.4
wave.inputs['Distortion'].default_value=.41
link(uv.outputs['Vector'],wave.inputs['Vector'])
fiber=mathnode('MULTIPLY_ADD',-155,-1220)
fiber.inputs[1].default_value=.35
fiber.inputs[2].default_value=.65
link(wave.outputs['Fac'],fiber.inputs[0])
intensity=mathnode('MULTIPLY',-370,-985)
link(mask.outputs['Fac'],intensity.inputs[0])
intensity.inputs[1].default_value=1.48
intensity.use_clamp=True
colored=mathnode('MULTIPLY',45,-1160)
link(intensity.outputs[0],colored.inputs[0])
link(fiber.outputs[0],colored.inputs[1])
ramp=nodes.new('ShaderNodeValToRGB')
ramp.location=(245,-1210)
r=ramp.color_ramp
r.elements[0].color=(.26,.012,.001,1)
r.elements[1].color=(1,.36,.006,1)
r.elements.new(.55).color=(.94,.043,.001,1)
link(colored.outputs[0],ramp.inputs[0])
link(ramp.outputs[0],mix.inputs[2])
edge=mathnode('MULTIPLY_ADD',-115,-960)
edge.inputs[1].default_value=2.9
edge.inputs[2].default_value=-.29
edge.use_clamp=True
link(intensity.outputs[0],edge.inputs[0])
gain=mathnode('MULTIPLY',95,-950)
gain.name='Curl • intensity'
link(edge.outputs[0],gain.inputs[0])
link(gain.outputs[0],mix.inputs[0])
link(mix.outputs[0],shader.inputs['Base Color'])
link(ramp.outputs[0],shader.inputs['Emission Color'])
emission=mathnode('MULTIPLY',340,-930)
link(gain.outputs[0],emission.inputs[0])
emission.inputs[1].default_value=.24
link(emission.outputs[0],shader.inputs['Emission Strength'])
shader.inputs['Specular IOR Level'].default_value=.16
for ob in sc.objects:
    if ob.type=='LIGHT':
        ob.data.energy*=.68
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.94,.9,.875,1)
cam=sc.camera
def view(target,angle,scale):
    cam.location=Vector(target)+Vector(angle)
    cam.rotation_euler=(-Vector(angle)).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=scale
def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)
def phase(frame):
    n=(frame-1)%cfg['cycle']
    return ease(n/cfg['up'])*ease(1-(n-cfg['up']-cfg['hold'])/cfg['down'])
def lerp(name,c):
    a,b=cfg[name]
    return a+(b-a)*c
q=(arm.matrix_world@fore.bone.matrix_local).to_quaternion()
fore.rotation_mode='QUATERNION'
for n in ['Arm','ForeArmTwist','Hand']:
    bone(n).rotation_mode='XYZ'
upper=bone('Arm')
upper.rotation_euler=Euler(tuple(map(radians,(-3,8,-10))))
bpy.context.view_layer.update()
direction=(arm.matrix_world.to_3x3()@(fore.head-upper.head)).normalized()
basis=(arm.matrix_world@upper.matrix).to_quaternion()
upper.rotation_mode='QUATERNION'
upper.rotation_quaternion=upper.rotation_quaternion @ basis.inverted() @ direction.rotation_difference(Vector((-.056,-.015,-.208)).normalized()) @ basis
bpy.context.view_layer.update()
for f in range(1,2*cfg['cycle']+2):
    c=phase(f)
    fore.rotation_quaternion=q.inverted()@Quaternion((1,0,0),-radians(lerp('flex',c)))@q@Quaternion((0,1,0),radians(lerp('fore',c)))
    fore.keyframe_insert('rotation_quaternion',frame=f)
    for n,key in [('ForeArmTwist','twist'),('Hand','wrist')]:
        pb=bone(n)
        pb.rotation_euler=Euler((0,radians(lerp(key,c)),0))
        pb.keyframe_insert('rotation_euler',frame=f)
    gain.inputs[1].default_value=lerp('intensity',c)
    gain.inputs[1].keyframe_insert('default_value',frame=f)
sc.render.fps=cfg['fps']
sc.frame_start=1
sc.frame_end=2*cfg['cycle']
sc.render.resolution_x=1080
sc.render.resolution_y=1920
sc.render.resolution_percentage=100
sc.cycles.samples=cfg['samples']
sc.cycles.use_denoising=True
sc.cycles.use_adaptive_sampling=True
sc.cycles.max_bounces=3
sc.render.use_persistent_data=True
sc.render.image_settings.file_format='PNG'
sc.render.film_transparent=False
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='CUDA'
prefs.get_devices()
for d in prefs.devices:
    d.use=d.type=='CUDA'
    if d.use:
        print('CUDA',d.name,flush=True)
        sc.cycles.device='GPU'
def main_view():
    view((-.17,-.107,1.255),(-5,-1,.44),1.275)
ids=set(sum(regions.values(),[]))
polys=[p.vertices[:] for p in body.data.polygons if any(i in ids for i in p.vertices)]
def contact():
    v=local()
    tree=BVHTree.FromPolygons(v.tolist(),polys)
    closest=[tree.find_nearest((0,0,i/1000))[3]*1000 for i in range(-78,79)]
    hand=v[(np.linalg.norm(v[:,:2],axis=1)<.060)&(abs(v[:,2])<.115)]
    plate=78-max(abs(hand[:,2])*1000)
    return float(min(closest)),float(plate)
def collisions():
    graph=bpy.context.evaluated_depsgraph_get()
    def surface(o):
        data=o.evaluated_get(graph).data
        data.calc_loop_triangles()
        faces=np.empty(len(data.loop_triangles)*3,np.int32)
        data.loop_triangles.foreach_get('vertices',faces)
        pts=transform(db.matrix_world.inverted()@o.matrix_world,coords(o))
        return BVHTree.FromPolygons(pts.tolist(),faces.reshape(-1,3).tolist(),all_triangles=True)
    return len(surface(db).overlap(surface(body)))
def detail():
    view(db.matrix_world.translation.lerp(arm.matrix_world@fore.head,.095),(1.32,-4,2.1),.705)
main_view()
wide=cam
wide.name='Profile'
cam=wide.copy()
cam.data=wide.data.copy()
sc.collection.objects.link(cam)
cam.name='Grip'
sc.timeline_markers.new('Profile',frame=1).camera=wide
sc.timeline_markers.new('Grip',frame=cfg['cycle']+1).camera=cam
metrics=[]
for f in range(1,sc.frame_end+1):
    sc.frame_set(f)
    if f>cfg['cycle']:
        detail()
        cam.keyframe_insert('location',frame=f)
    radius_mm,space_mm=contact()
    elbow_pos=arm.matrix_world@fore.head
    metrics.append(dict(frame=f,radius=radius_mm,space=space_mm,intersections=collisions(),elbow=list(elbow_pos)))
    if f%20==0:
        print('checked',f,flush=True)
(out/'checks.json').write_text(json.dumps(metrics,indent=2))
assert max(m['intersections'] for m in metrics)==0
assert min(m['radius'] for m in metrics)>15.5
assert min(m['space'] for m in metrics)>0
assert np.max(np.ptp([m['elbow'] for m in metrics],axis=0))<.0005
sc.frame_set(1)
sc.camera=wide
sc.render.filepath='//frames/curl-'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=body
body.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Meshy-Curl-02.blend'),compress=True)
if 'render' in sys.argv:
    bpy.ops.render.render(animation=True)
