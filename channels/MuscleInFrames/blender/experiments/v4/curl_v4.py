"""MPFB adult training figure, in metres. Blender 4.5 / Cycles."""
import math
import os
import sys
from math import sin, cos, pi, radians
import bpy
from mathutils import Vector
sys.path.insert(0, '/src')
from cycles_config import configure

sc = configure()
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
sc.render.resolution_x = sc.render.resolution_y = 1080
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.use_persistent_data = True
sc.cycles.samples = 24
sc.cycles.max_bounces = 4
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.world.color = (.28,.32,.4)
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (.27,.34,.37,1)


def mat(name, rgb, rough=.48, metal=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb,1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


skin = mat('Bronze', (.53,.171,.079))
hair = mat('Espresso', (.026,.009,.014),.39)
black = mat('Iris', (.008,.003,.006),.21)
teal = mat('Jade', (.006,.32,.269))
ink = mat('Midnight', (.009,.033,.061))
lime = mat('Ice', (.19,.88,.69))
coral = mat('Tangerine', (.99,.12,.018))
cream = mat('Ivory', (.96,.847,.71))
steel = mat('Knurled steel', (.45,.53,.58),.26,.79)
rubber = mat('Graphite', (.018,.024,.036),.37)
muscle = mat('Flex', (1,.042,.005))
lip = mat('Lip', (.26,.033,.021))
parent = None


def finish(o,m):
    o.data.materials.append(m)
    o.parent = parent
    for f in o.data.polygons:
        f.use_smooth = True
    return o


def oval(pos, scale, m, tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=pos)
    o = bpy.context.object
    o.scale = scale
    o.rotation_euler.y = tilt
    return finish(o,m)


def tube(a,b,r,m):
    v = Vector(b)-Vector(a)
    o = oval((Vector(a)+Vector(b))*.5,(r,r,v.length/2+r),m)
    o.rotation_euler = v.to_track_quat('Z','Y').to_euler()
    return o


def loft(name, rings, m):
    verts, faces = [], []
    n = 32
    for j,(z,x,y,rx,ry) in enumerate(rings):
        for i in range(n):
            t = i*2*pi/n
            verts.append((x+rx*cos(t),y+ry*sin(t),z))
            if j:
                a = (j-1)*n+i
                b = (j-1)*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
    faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    o = bpy.data.objects.new(name,mesh)
    sc.collection.objects.link(o)
    o.modifiers.new('Smooth','SUBSURF').render_levels = 2
    return finish(o,m)


from mathutils import Matrix, Quaternion
import json
import gzip
import numpy as np
from collections import defaultdict
from pathlib import Path

assets = Path('/out')
rig = json.loads((assets/'rig.default.json').read_text())
weights = json.loads((assets/'weights.default.json').read_text())['weights']
groups = defaultdict(list)
verts = []
for line in (assets/'base.obj').read_text().splitlines():
    if line.startswith('v '):
        verts.append(list(map(float,line.split()[1:4])))
    elif line.startswith('g '):
        group = line.split()[1]
    elif line.startswith('f '):
        groups[group].append([int(x.split('/')[0])-1 for x in line.split()[1:]])
v = np.array(verts)
for label in ['african','asian','caucasian','universal']:
    target = next(assets.glob(label+'-female-young*.gz'))
    with gzip.open(target) as f:
        delta = np.loadtxt(f)
    v[delta[:,0].astype(int)] += delta[:,1:]*(.85 if label=='universal' else 1/3)
v = v[:,[0,2,1]]*[.1,-.1,.1]
v[:,2] -= v[np.unique(groups['body']),2].min()


def joint(name, end='head'):
    spec = rig[name][end]
    ids = np.unique(groups[spec['cube_name']])
    return Vector(v[ids].mean(0))


# Condense the standard rig to the chains needed by this exercise.
bpy.ops.object.armature_add(enter_editmode=True)
arm = bpy.context.object
arm.name = 'MPFB curl'
bones = arm.data.edit_bones
bones[0].name = 'anchor'
for side in ['.R','.L']:
    for name, start, end, par in [('arm','upperarm01','lowerarm01','anchor'),
                                  ('fore','lowerarm01','wrist','arm'+side),
                                  ('palm','wrist','finger3-1','fore'+side)]:
        b = bones.new(name+side)
        b.head, b.tail = joint(start+side), joint(end+side)
        b.parent = bones[par]
    for digit in range(1,6):
        par = 'palm'+side
        for n in range(1,4):
            name = f'finger{digit}-{n}'+side
            b = bones.new(name)
            b.head, b.tail = joint(name), joint(name,'tail')
            b.parent = bones[par]
            par = name
bpy.ops.object.mode_set(mode='OBJECT')
rest = {b.name:b.matrix_local.to_quaternion() for b in arm.data.bones}
bodydata = bpy.data.meshes.new('Athlete')
# Keep the torso within the fabric envelope and the toes inside the shoes.
for pt in v[:13380]:
    x,y,z = pt
    if z<.064:
        pt[1] = max(y,-.155)
        pt[2] = max(z,.021)
    if .99<z<1.253 and abs(x)<.155:
        pt[1] = -.045+(y+.045)*.76
bodydata.from_pydata(v[:13380].tolist(),[],groups['body'])
body = bpy.data.objects.new('Athlete',bodydata)
sc.collection.objects.link(body)
for m in [skin,ink,teal,muscle,lip,hair,lime]:
    bodydata.materials.append(m)
for poly in bodydata.polygons:
    poly.use_smooth = True
    x,y,z = poly.center
    # Opaque full length training suit and short cap sleeves.
    if z < .979 and abs(x)<.245:
        poly.material_index = 1
    if 1.416<z<1.441 and y<-.132 and abs(x)<.025:
        poly.material_index = 4
    if 1.501<z<1.512 and .013<abs(x)<.05 and y<-.127:
        poly.material_index = 5

# Smooth per-vertex overlay follows the deforming skin.
mask = bodydata.color_attributes.new(name='Biceps',type='FLOAT_COLOR',domain='POINT')
for i,(x,y,z) in enumerate(v[:13380]):
    fac = math.exp(-(((z-1.171)/.061)**2+((x+.237)/.059)**2+((y+.052)/.045)**2)**2)
    mask.data[i].color = (fac,fac,fac,1)
tree = skin.node_tree
attr = tree.nodes.new('ShaderNodeVertexColor')
attr.layer_name = 'Biceps'
mix = tree.nodes.new('ShaderNodeMixShader')
overlay = tree.nodes.new('ShaderNodeBsdfPrincipled')
overlay.inputs['Base Color'].default_value = (.96,.055,.008,1)
tree.links.new(attr.outputs['Color'],mix.inputs[0])
tree.links.new(tree.nodes['Principled BSDF'].outputs[0],mix.inputs[1])
tree.links.new(overlay.outputs[0],mix.inputs[2])
tree.links.new(mix.outputs[0],tree.nodes['Material Output'].inputs[0])
vg = {n:body.vertex_groups.new(name=n) for n in rest}
for name, pairs in weights.items():
    dst = 'anchor'
    for prefix,key in [('upperarm','arm'),('lowerarm','fore'),('wrist','palm'),('metacarpal','palm')]:
        if name.startswith(prefix):
            dst = key+name[-2:]
    if name.startswith('finger'):
        dst = name
    for i,weight in pairs:
        if i<13380:
            vg[dst].add([i],weight,'ADD')
body.shape_key_add(name='Rest')
flex = body.shape_key_add(name='Contraction')
for pt in flex.data:
    x,y,z = pt.co
    if x<-.18 and y<-.032 and 1.09<z<1.25:
        pt.co.y -= .012*math.exp(-((z-1.177)/.048)**2-((x+.243)/.052)**2)
deform = body.modifiers.new('Weighted skeleton','ARMATURE')
deform.object = arm
deform.use_deform_preserve_volume = True
body.modifiers.new('Smooth','SUBSURF').render_levels = 2

loft('Jade singlet',[(.963,0,-.055,.141,.103),(.996,0,-.06,.132,.096),
    (1.056,0,-.055,.132,.097),(1.144,0,-.053,.168,.135),
    (1.194,0,-.042,.162,.133),(1.25,0,-.022,.15,.113),
    (1.308,0,-.013,.138,.091),(1.336,0,-.01,.058,.068)],teal)
loft('Trim',[(.956,0,-.055,.143,.105),(.964,0,-.055,.144,.105),
    (.981,0,-.055,.141,.104)],lime)
# Hair, eyes, trainers and garment trims.
oval((0,-.026,1.523),(.083,.103,.08),hair)
oval((0,.042,1.568),(.05,.044,.043),teal)
oval((0,.067,1.606),(.067,.064,.067),hair)
for s in [-1,1]:
    oval((s*.079,-.014,1.302),(.031,.071,.04),teal)
    oval((s*.029,-.111,1.486),(.014,.014,.014),cream)
    oval((s*.029,-.124,1.486),(.006,.003,.006),black)
    oval((s*.072,-.021,1.444),(.005,.005,.007),lime)
    x = s*.163
    oval((x,-.074,.023),(.061,.133,.029),cream)
    oval((x,-.071,.046),(.059,.127,.046),coral)
    oval((x,-.023,.073),(.055,.067,.051),coral)
    tube((x+s*.05,-.015,.057),(x+s*.046,-.108,.049),.005,cream)
    for i in range(4):
        tube((x-.027,-.06-.012*i,.096-i*.004),(x+.027,-.06-.012*i,.096-i*.004),.003,cream)

bpy.ops.object.empty_add()
bell = parent = bpy.context.object
bell.name = 'Grip'
def plate(x,r,w,m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=w,location=(x,0,0),
                                      rotation=(0,pi/2,0))
    o = finish(bpy.context.object,m)
    bevel = o.modifiers.new('Chamfer','BEVEL')
    bevel.width = min(.004,w*.23)
    bevel.segments = 4
    o.modifiers.new('Normals','WEIGHTED_NORMAL')


plate(0,.010,.24,steel)
for side in [-1,1]:
    for x,r,w,m in [(.063,.022,.012,steel),(.088,.07,.038,rubber),
                    (.089,.071,.006,teal),(.107,.054,.007,ink),
                    (.112,.034,.006,coral),(.117,.017,.007,steel)]:
        plate(side*x,r,w,m)
parent = None


def aim(o,target):
    o.rotation_euler = (Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()


def camera(pos,target,scale):
    bpy.ops.object.camera_add(location=pos)
    cam = bpy.context.object
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = scale
    aim(cam,target)
    return cam


cam = sc.camera = camera((-5.45,-2.61,1.39),(0,-.061,.841),1.89)
detail = camera((-.54,-5,1.06),(0,0,0),.34)
bpy.ops.mesh.primitive_plane_add(size=200)
finish(bpy.context.object,mat('Stage',(.46,.59,.56)))
for pos,energy,size,color in [((-2,-3,3),195,2,(1,.83,.68)),
        ((1.6,2,3),330,2,(1,.75,.49)),((2,-1,2),90,2,(.6,.88,1))]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    lamp = bpy.context.object
    lamp.data.energy, lamp.data.size, lamp.data.color = energy,size,color
    aim(lamp,(0,0,1))

def basis(d,t):
    d = d.normalized()
    n = d.cross(t).normalized()
    return Matrix([d,n.cross(d),n]).transposed().to_quaternion()


def rotate(name,world,par,k):
    b = arm.pose.bones[name]
    b.rotation_quaternion = rest[name].inverted() @ par.inverted() @ world @ rest[name]
    b.keyframe_insert('rotation_quaternion',frame=k)


bs = overlay
for k in range(49):
    f = (1-cos(pi*k/48))/2
    f = .82*f+.18*f*f*(3-2*f)
    flex.value = f
    flex.keyframe_insert('value',frame=k)
    bs.inputs['Emission Color'].default_value = (1,.042,.005,1)
    bs.inputs['Emission Strength'].default_value = .03+.44*f
    bs.inputs['Emission Strength'].keyframe_insert('default_value',frame=k)
    for side in ['.R','.L']:
        right = side=='.R'
        sign = -1 if right else 1
        a = radians(16+116*f if right else 7)
        shoulder,elbow,wrist = [joint(n+side) for n in ('upperarm01','lowerarm01','wrist')]
        axis = Vector((0,-sin(a),-cos(a)))
        upper = (elbow-shoulder).rotation_difference(Vector((sign*.29,-.056,-1)))
        fore = (wrist-elbow).rotation_difference(axis)
        rotate('arm'+side,upper,Quaternion(),k)
        rotate('fore'+side,fore,upper,k)
        across = joint('finger2-1'+side)-joint('finger5-1'+side)
        palm = basis(axis,Vector((sign,0,0))) @ basis(joint('finger3-1'+side)-wrist,across).inverted()
        if not right:
            palm = Quaternion(axis,-1.15) @ palm
        rotate('palm'+side,palm,fore,k)
        if right:
            grip = shoulder+upper@(elbow-shoulder)+fore@(wrist-elbow)
            grip += palm@(joint('finger3-1'+side)-wrist)+Vector((0,-cos(a),sin(a)))*.019
            bell.location = grip
            bell.keyframe_insert('location',frame=k)
            detail.location = grip+Vector((-.54,-5,1.06))
            detail.keyframe_insert('location',frame=k)
        for digit in range(1,6):
            prev = palm
            for n in range(1,4):
                name = f'finger{digit}-{n}'+side
                angle = [29,99,172][n-1] if right else [10,23,37][n-1]
                target = Quaternion((1,0,0),-radians(angle)) @ axis
                if digit==1:
                    target = Vector((.45,-cos(a),sin(a))) if right else palm@(joint(name,'tail')-joint(name))
                    if right and n>1:
                        target = Vector((.40,-.28*cos(a)-.85*sin(a),.28*sin(a)-.85*cos(a)))
                direction = palm@(joint(name,'tail')-joint(name))
                rot = direction.rotation_difference(target) @ palm
                rotate(name,rot,prev,k)
                prev = rot

sc.frame_start,sc.frame_end,sc.render.fps = 0,48,24
sc.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath='/out/curl-v4.blend')
for k in ([0,24,48] if os.getenv('PREVIEW') else range(49)):
    sc.frame_set(k)
    for name,camera,res in [('body',cam,1080),('hand',detail,384)]:
        sc.camera = camera
        sc.render.resolution_x = sc.render.resolution_y = res
        sc.render.filepath = f'/out/{name}{k:02}.png'
        bpy.ops.render.render(write_still=True)
