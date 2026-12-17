"""Build standalone V5 studies from checksum-pinned MakeHuman geometry."""
import gzip, hashlib, json, sys
from pathlib import Path
from collections import defaultdict
import numpy as np

out = Path(sys.argv[1]).resolve()
data = out / 'data'
for line in Path(__file__).with_name('assets.sha256').read_text().splitlines():
    digest, path = line.split()
    if hashlib.sha256((data / Path(path).name).read_bytes()).hexdigest().lower() != digest.lower():
        raise ValueError(path)
if sys.argv[2] not in ('female','male'):
    raise ValueError('Expected female or male')
female = sys.argv[2] == 'female'
sex = 'female' if female else 'male'
rig = json.loads((data/'rig.default.json').read_text())
weights = json.loads((data/'weights.default.json').read_text())['weights']
groups = defaultdict(list)
verts = []
for line in (data/'base.obj').read_text().splitlines():
    if line.startswith('v '):
        verts.append(list(map(float,line.split()[1:4])))
    elif line.startswith('g '):
        group = line.split()[1]
    elif line.startswith('f '):
        groups[group].append([int(x.split('/')[0])-1 for x in line.split()[1:]])
v = np.array(verts)
for label, strength in zip(['african','asian','caucasian','universal'],[.22,.18,.60,.84 if female else .98]):
    with gzip.open(next(data.glob(f'{label}-{sex}-young*.gz'))) as f:
        delta = np.loadtxt(f)
    v[delta[:,0].astype(int)] += delta[:,1:]*strength
v = v[:,[0,2,1]]*[.1,-.1,.1]
count = np.max(groups['body'])+1
v[:,2] -= v[:count,2].min()

def joint(name, end='head'):
    spec = rig[name][end]
    if 'cube_name' in spec:
        return v[np.unique(groups[spec['cube_name']])].mean(0)
    if 'vertex_index' in spec:
        return v[spec['vertex_index']]
    return v[spec['vertex_indices']].mean(0)
import bpy
from mathutils import Vector, Matrix, Quaternion
from math import sin, cos, pi
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = 'MIF V5 '+sex
sc.render.engine='CYCLES'
sc.cycles.samples=12
sc.cycles.use_denoising=True
sc.cycles.max_bounces=3
sc.render.resolution_x=640
sc.render.resolution_y=960
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.world=bpy.data.worlds.new('Pearl')
sc.world.color=(.44,.42,.4)
sc.render.film_transparent=False
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'

def mat(name,c):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*c,1)
    m.use_nodes=True
    node=m.node_tree.nodes['Principled BSDF']
    node.inputs['Base Color'].default_value=m.diffuse_color
    node.inputs['Roughness'].default_value=.57
    return m

skin=mat('Skin',(.52,.213,.093))
teal=mat('Petrol',(.003,.051,.067))
dark=mat('Charcoal',(.036,.031,.036))
hair=mat('Espresso',(.035,.013,.008))
lock=mat('Chestnut',(.065,.024,.011))
ivory=mat('Ivory',(.91,.83,.72))
sole=mat('Sole',(.62,.54,.48))
iris=mat('Coffee',(.038,.013,.004))
black=mat('Pupil',(.004,.002,.001))
lip=mat('Lips',(.37,.082,.052))
bpy.ops.object.armature_add(enter_editmode=True)
arm=bpy.context.object
arm.name='V5 • '+sex
bones=arm.data.edit_bones
bones.remove(bones[0])
for name,spec in rig.items():
    b=bones.new(name)
    b.head,b.tail=joint(name),joint(name,'tail')
    b.roll=spec['roll']
for name,spec in rig.items():
    if spec['parent']:
        bones[name].parent=bones[spec['parent']]
bpy.ops.object.mode_set(mode='OBJECT')
arm.data.display_type='STICK'
arm.hide_set(True)
mesh=bpy.data.meshes.new('V5 topology')
eye=joint('eye.L')
shoulder=joint('upperarm01.L')
waist=joint('upperleg01.L')[2]+.135
# Add volume around the bone axes, leaving the joint centres unchanged.
for side in ['.L','.R']:
    for a,b,gain in [('upperarm01','lowerarm01',.17 if female else .28),
                     ('lowerarm01','wrist',.09 if female else .15)]:
        origin=joint(a+side)
        axis=joint(b+side)-origin
        t=((v[:count]-origin)@axis)/(axis@axis)
        delta=v[:count]-origin-t[:,None]*axis
        radius=np.linalg.norm(delta,axis=1)
        influence=np.clip((.09-radius)/.024,0,1)*np.sin(pi*np.clip(t,0,1))**1.4
        v[:count]+=delta*influence[:,None]*gain
    centre=joint('upperarm01'+side)
    delta=v[:count]-centre
    v[:count]+=delta*np.exp(-np.sum(delta**2,axis=1)[:,None]/.006)*(.26 if female else .36)
# Ease the fitted fabric across the chest and the front rise.
for pt in v[:count]:
    px,py,pz=pt
    if abs(px)<.16 and py<-.075:
        height=shoulder[2]-pz
        if female and .08<height<.28:
            pt[1]+=.55*min(0.055,max(0,-py-.139))*sin(pi*(height-.08)/.20)**2
        if not female and pz<waist and pz>waist-.22:
            pt[1]+=.5*max(0,-py-.102)*sin(pi*(waist-pz)/.22)**2
mesh.from_pydata(v[:count].tolist(),[],groups['body'])
body=bpy.data.objects.new('V5 • Athlete',mesh)
sc.collection.objects.link(body)
body['version']='V5 study 01'
for name,items in weights.items():
    vg=body.vertex_groups.new(name=name)
    for i,w in items:
        if i<count:
            vg.add([i],w,'REPLACE')
def deform(obj):
    mod=obj.modifiers.new('Skeleton','ARMATURE')
    mod.object=arm
    mod.use_deform_preserve_volume=True
    obj.modifiers.new('Finish','SUBSURF').render_levels=2
deform(body)
# Interpolate signed distances before thresholding, even on a coarse cage.
mesh.materials.append(skin)
for f in mesh.polygons:
    f.use_smooth=True
nodes=skin.node_tree.nodes
link=skin.node_tree.links.new
bsdf=nodes['Principled BSDF']
bsdf.inputs['Roughness'].default_value=.68
previous=None
def layer(name,values,material,index):
    global previous
    field=mesh.attributes.new(name,'FLOAT','POINT')
    field.data.foreach_set('value',np.asarray(values,dtype=np.float32))
    attr=nodes.new('ShaderNodeAttribute')
    attr.attribute_name=name
    attr.location=(-1600+index*225, -440)
    threshold=nodes.new('ShaderNodeMath')
    threshold.operation='GREATER_THAN'
    threshold.inputs[1].default_value=0
    threshold.location=(-1600+index*225,-215)
    link(attr.outputs['Fac'],threshold.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB')
    mix.label=name
    mix.location=(-1600+index*225,90)
    link(threshold.outputs[0],mix.inputs[0])
    if previous is None:
        mix.inputs[1].default_value=skin.diffuse_color
    else:
        link(previous,mix.inputs[1])
    mix.inputs[2].default_value=material.diffuse_color
    previous=mix.outputs[0]
    link(previous,bsdf.inputs['Base Color'])

x,y,z=v[:count].T
x=abs(x)
h=z-shoulder[2]
neck=-.028+np.minimum(.156,23*x*x)+np.where(y>0,.034,0)
width=shoulder[0]-.046+.052*np.clip((-h-.012)/.12,0,1)**2
layer('Joggers',np.minimum(waist-z,.30-x),dark,0)
layer('Tank',np.minimum.reduce([width-x,neck-h,z-waist+.005]),teal,1)
layer('Hem',np.minimum(.006-abs(z-waist),.19-x),mat('Binding',(.004,.069,.083)),2)
dy=y-eye[1]
dz=z-eye[2]
if not female:
    beard=np.minimum.reduce([-.082+.60*x-dz,.044-dy+(.03+dz)*.29,dz+.135-.22*(.03-dy),
        np.maximum(x-.026,abs(dz+.067)-.013),.071-x])
    layer('Stubble',beard,hair,3)
layer('Mouth',np.minimum(.006-abs(dz+.064)-.005*(x/.026)**2,-dy-.016),lip,4)
layer('Sneakers',.078-z,ivory,5)

# Separate left/right masks remain available in the neutral file.
for side in ['.L','.R']:
    start=joint('upperarm01'+side)
    axis=joint('lowerarm01'+side)-start
    t=(v[:count]-start)@axis/(axis@axis)
    vg=body.vertex_groups.new(name='Biceps'+side)
    for i in np.where((t>.19)&(t<.96))[0]:
        offset=v[i]-start-t[i]*axis
        if np.linalg.norm(offset)<.083 and offset[1]<-.007:
            vg.add([int(i)],float(sin(pi*(t[i]-.19)/.77)*np.clip((-offset[1]-.015)/.032,0,1)),'REPLACE')

    strength=np.zeros(count)
    for vertex in mesh.vertices:
        for g in vertex.groups:
            if g.group==vg.index:
                strength[vertex.index]=g.weight
    attr=mesh.attributes.new('Flex'+side,'FLOAT','POINT')
    attr.data.foreach_set('value',strength.astype(np.float32))
    src=nodes.new('ShaderNodeAttribute')
    src.attribute_name=attr.name
    k=0 if side=='.L' else 1
    src.location=(-250+k*240,-460)
    factor=nodes.new('ShaderNodeMath')
    factor.operation='MULTIPLY'
    factor.location=(-250+k*240,-210)
    link(src.outputs['Fac'],factor.inputs[0])
    factor.inputs[1].default_value=1.45
    ramp=nodes.new('ShaderNodeValToRGB')
    ramp.location=(-280+k*285,-740)
    ramp.color_ramp.elements[0].color=(.42,.012,.001,1)
    ramp.color_ramp.elements[1].color=(1,.34,.005,1)
    ramp.color_ramp.elements.new(.65).color=(1,.045,.001,1)
    link(src.outputs['Fac'],ramp.inputs[0])
    mix=nodes.new('ShaderNodeMixRGB')
    mix.name=mix.label='Biceps'+side
    mix.location=(-250+k*240,100)
    link(factor.outputs[0],mix.inputs[0])
    link(previous,mix.inputs[1])
    link(ramp.outputs['Color'],mix.inputs[2])
    mix.inputs[0].default_value=0
    mix.mute=True
    previous=mix.outputs[0]
    link(previous,bsdf.inputs['Base Color'])
bsdf.location=(270,90)
nodes['Material Output'].location=(590,90)

def bind(o,m,bone):
    o.data.materials.append(m)
    o.parent=arm
    o.parent_type='BONE'
    o.parent_bone=bone
    o.matrix_parent_inverse=(arm.matrix_world @ arm.pose.bones[bone].matrix @
        Matrix.Translation((0,arm.data.bones[bone].length,0))).inverted()
    return o

def oval(name,pos,size,m,bone='head',tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=16,location=pos)
    o=bpy.context.object
    o.name=name
    o.scale=size
    o.rotation_euler.y=tilt
    for f in o.data.polygons:
        f.use_smooth=True
    return bind(o,m,bone)

def strand(name,points,r,m,bone='head'):
    c=bpy.data.curves.new(name,'CURVE')
    c.dimensions='3D'
    c.bevel_depth=r
    c.bevel_resolution=3
    s=c.splines.new('BEZIER')
    s.bezier_points.add(len(points)-1)
    for pt,co in zip(s.bezier_points,points):
        pt.co=co[:3]
        pt.radius=co[3] if len(co)>3 else 1
        pt.handle_left_type=pt.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,c)
    sc.collection.objects.link(o)
    bind(o,m,bone)

ex,ey,ez=eye
for sign,side in [(-1,'.R'),(1,'.L')]:
    x=sign*ex
    oval('Eye',(x,ey-.001,ez),(.015,.015,.015),ivory)
    oval('Iris',(x,ey-.015,ez),(.006,.002,.006),iris)
    oval('Pupil',(x,ey-.017,ez),(.003,.001,.0035),black)
    oval('Catchlight',(x-.001,ey-.018,ez+.002),(.001,.0006,.001),ivory)
    strand('Brow',[(sign*a,ey+b-.007,ez+c,r) for a,b,c,r in
        [(.012,-.021,.016,.65),(.032,-.019,.021,1),(.052,-.007,.016,.15)]],.0048,hair)
    foot=joint('foot'+side)
    x,y,_=foot
    bone='foot'+side
    oval('Trainer',(x,y-.053,.041),(.065,.154,.058),ivory,bone)
    oval('Heel',(x,y,.075),(.056,.076,.056),ivory,bone)
    oval('Outsole',(x,y-.053,.009),(.067,.157,.028),sole,bone)
    for i in range(5):
        strand('Lace',[(x+dx,y-.044-.013*i,.109-i*.004-abs(dx)*.24) for dx in [-.03,0,.03]],.0025,sole,bone)
cy=ey+.084
oval('Hair base',(0,cy,ez+.047),(.086,.106,.074),hair)
oval('Nape',(0,cy+.055,ez+.021),(.073,.051,.069),hair)
for i in range(32):
    a=2*pi*i/32
    strand('Sweep',[(.081*cos(a),cy+.099*sin(a),ez+.018-.036*sin(a),.28),
        (.082*cos(a),cy+.095*sin(a),ez+.065-.014*sin(a),1),
        (.054*cos(a)-.009,cy+.063*sin(a)+.008,ez+.106,.94),
        (0,cy+.045,ez+.114,.35)],.012 if female else .016,lock if i%4==0 else hair)
if female:
    oval('Bun',(0,cy+.061,ez+.14),(.066,.06,.062),hair)
    for i in range(24):
        a=2*pi*i/24
        strand('Curl',[((.071+.012*sin(6*t+i))*cos(a+t*.38)*sin(t),
            cy+.061+(.069+.012*cos(5*t+i))*sin(a+t*.38)*sin(t),ez+.14+.063*cos(t)+.008*sin(i+6*t)) for t in np.linspace(0,pi,10)],.009,lock if i%3==0 else hair)
    for s in [-1,1]:
        strand('Loose curl',[(s*(.071+.006*sin(t*12)),cy-.062+.008*cos(t*13),ez+.066-.139*t,1-t*.94) for t in np.linspace(0,1,16)],.005,hair)
else:
    for i in range(9):
        x=-.060+.013*i
        strand('Quiff',[(x,cy-.075,ez+.068,.5),(x+.017,cy-.087,ez+.088+.019*sin(i*.41),1),
            (x+.023,cy-.049,ez+.112+.016*sin(i*.45),1),(x,cy+.03,ez+.112,.3)],.015,lock if i%3==0 else hair)

def aim(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
# A relaxed preview pose; preserve neutral bind coordinates.
for side,direction in [('.L',1),('.R',-1)]:
    for label,axis,angle in [('upperarm01','Y',.39*direction),('upperleg01','Y',.065*direction),('lowerarm01','X',.58)]:
        pb=arm.pose.bones[label+side]
        q=pb.bone.matrix_local.to_quaternion()
        pb.rotation_quaternion=q.inverted() @ Quaternion((0,1,0) if axis=='Y' else (1,0,0),angle) @ q
bpy.context.view_layer.update()
for pos,power in [((-2,-3,3.8),305),((2,1,3),200)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    light=bpy.context.object
    light.data.energy=power
    light.data.shape='DISK'
    light.data.size=2.4
    aim(light,(0,0,1))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.015))
bpy.context.object.data.materials.append(mat('Pearl',(.94,.91,.87)))
cams=[]
for title,pos in [('Front',(0,-5)),('Profile',(5,0)),('Back',(0,5))]:
    h=.84 if female else .88
    bpy.ops.object.camera_add(location=(*pos,h))
    cam=bpy.context.object
    cam.name=title
    cam.data.type='ORTHO'
    cam.data.ortho_scale=1.94 if female else 2.08
    aim(cam,(0,0,h))
    cams.append(cam)
sc.camera=cams[0]
sc.render.filepath='//preview/'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_perspective='CAMERA'
        space.overlay.show_overlays=False
        space.shading.type='MATERIAL'
        space.region_3d.view_camera_zoom=8
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=body
body.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/f'{sex}.blend'),compress=True)
for cam in cams:
    sc.camera=cam
    sc.render.filepath=str(out/f'{sex}-{cam.name}.png')
    bpy.ops.render.render(write_still=True)
