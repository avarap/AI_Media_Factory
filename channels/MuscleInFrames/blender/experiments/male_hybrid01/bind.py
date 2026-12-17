"""Bind two static surfaces to copies of the original male V5 skeleton."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from math import radians,cos,pi

root=Path(sys.argv[1]).resolve()
source=Path(sys.argv[2]).resolve()
dest=root/'hybrid01'
dest.mkdir(exist_ok=True)
variant=sys.argv[3]
assert variant in ('MV01','Meshy')
bpy.ops.wm.open_mainfile(filepath=str(root/'v5/male.blend'),use_scripts=False)
sc=bpy.context.scene
arm=next(o for o in sc.objects if o.type=='ARMATURE')
assert len(arm.data.bones)==163
arm.hide_set(False)
for obj in list(sc.objects):
    if obj!=arm and obj.type not in ('CAMERA','LIGHT'):
        bpy.data.objects.remove(obj,do_unlink=True)
bpy.context.view_layer.update()
if variant=='MV01':
    bpy.ops.wm.ply_import(filepath=str(root/'male-mv01/male.ply'),import_colors='SRGB')
else:
    bpy.ops.import_scene.gltf(filepath=str(source),import_pack_images=True)
obj=next(o for o in sc.objects if o.type=='MESH')
obj.name=variant+' • V5'
mesh=obj.data
mesh.transform(obj.matrix_world)
obj.parent=None
obj.matrix_world.identity()
for p in mesh.polygons:
    p.use_smooth=True
if variant=='MV01':
    mat=bpy.data.materials.new('MV01 projection')
    mat.use_nodes=True
    mesh.materials.append(mat)
    color=mat.node_tree.nodes.new('ShaderNodeVertexColor')
    color.layer_name=mesh.color_attributes[0].name
    color.location=(-420,270)
    shader=mat.node_tree.nodes['Principled BSDF']
    mat.node_tree.links.new(color.outputs['Color'],shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value=.84
    shader.inputs['Specular IOR Level'].default_value=.12

def positions(data):
    coords=np.empty(len(data.vertices)*3,np.float32)
    data.vertices.foreach_get('co',coords)
    return coords.reshape(-1,3).astype(float)

v=positions(mesh)
v[:,2]-=v[:,2].min()
v*=1.795/v[:,2].max()
v[:,0]-=(v[:,0].max()+v[:,0].min())/2
if variant=='Meshy':
    v[:,1]-=.053
x,y,z=v.T
a=abs(x)
def smooth(t):
    t=np.clip(t,0,1)
    return t*t*(3-2*t)

# Blend across anatomical regions without transferring shirt weights to the hands.
arms=smooth((a-np.interp(z,[.64,.74,.92,1.1,1.31,1.46,1.55],
    [.28,.261,.235,.176,.16,.115,.118]))/.051)*smooth((z-.68)/.058)*smooth((1.54-z)/.1)
# Flood connected hands and forearms below the armpits. Merge coincident UV seams
# for classification only. The imported UVs and vertex order are preserved.
edges=np.empty(len(mesh.edges)*2,np.int32)
mesh.edges.foreach_get('vertices',edges)
edges=edges.reshape(-1,2)
band=(z>.665)&(z<1.17)
selected=edges[band[edges].all(axis=1)]
_,ids=np.unique(np.round(v,5),axis=0,return_inverse=True)
regions=np.zeros(len(v),bool)
regions[ids[band&(a>.282)&(z<1.03)]]=True
p,q=ids[selected].T
while True:
    active=regions[p]^regions[q]
    if not active.any():
        break
    regions[p[active]]=True
    regions[q[active]]=True
print('connected',np.sum(regions[ids]),np.sum(regions[ids]&(a<.14)))
assert not np.any(regions[ids]&(a<.14))
fade=smooth((z-1.096)/.073)
arms=arms*fade+regions[ids]*(1-fade)
legs=smooth((1.01-z)/.15)*(1-arms)
core=1-arms-legs
weights={}
def chain(amount,labels,borders):
    previous=amount
    for name,(centre,width) in zip(labels,borders):
        below=amount*smooth((centre+width-z)/(2*width))
        weights[name]=np.maximum(previous-below,0)
        previous=below
    weights[labels[-1]]=previous

chain(core,['head','neck02','spine01','spine02','spine03','spine04','spine05','root'],
      [(1.555,.035),(1.49,.045),(1.286,.065),(1.16,.045),(1.09,.025),(1.02,.04),(.948,.025)])
for sign,side in [(-1,'.R'),(1,'.L')]:
    chain(arms*(sign*x>0),[s+side for s in ('upperarm01','upperarm02','lowerarm01','lowerarm02','wrist')],
          [(1.31,.043),(1.155,.079),(1.029,.05),(.91,.046)])
    chain(legs*(sign*x>0),[s+side for s in ('upperleg01','upperleg02','lowerleg01','lowerleg02','foot')],
          [(.83,.045),(.51,.066),(.293,.063),(.102,.054)])
total=sum(weights.values())
assert total.min()>.999
# Inverse linear blend skinning retains all original bone rest matrices.
# Transform each source point to the rig's bind space, then test reconstruction.
blend=np.zeros((len(v),3,4),dtype=np.float64)
for name,w in weights.items():
    bone=arm.pose.bones[name]
    mat=np.array(bone.matrix @ bone.bone.matrix_local.inverted())[:3]
    blend+=w[:,None,None]*mat
    group=obj.vertex_groups.new(name=name)
    ids=np.flatnonzero(w>.999999)
    if len(ids):
        group.add(ids.tolist(),1,'REPLACE')
    for idx in np.flatnonzero((w>0)&(w<=.999999)):
        group.add([int(idx)],float(w[idx]),'REPLACE')
rest=np.linalg.solve(blend[:,:,:3],(v-blend[:,:,3])[:,:,None])[:,:,0]
mesh.vertices.foreach_set('co',np.ascontiguousarray(rest,dtype=np.float32).ravel())
if mesh.has_custom_normals:
    bpy.context.view_layer.objects.active=obj
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
mesh.update()
obj.parent=arm
mod=obj.modifiers.new('V5 • 163','ARMATURE')
mod.object=arm
mod.use_deform_preserve_volume=False
arm.show_in_front=True
arm.data.display_type='STICK'
sc.render.fps=24
sc.frame_start=1
sc.frame_end=48
sc.render.resolution_x=540
sc.render.resolution_y=900
sc.render.resolution_percentage=100
sc.camera=sc.objects['Front']
sc.camera.location.z=.90
sc.camera.data.ortho_scale=1.94
sc.cycles.samples=6
sc.view_settings.view_transform='Standard'
sc.view_settings.look='None'
sc.world.color=(.34,.33,.32)
sc.world.use_nodes=True
world=sc.world.node_tree
bg=world.nodes['Background']
bg.inputs[0].default_value=(.94,.885,.856,1)
lp=world.nodes.new('ShaderNodeLightPath')
factor=world.nodes.new('ShaderNodeMath')
factor.operation='MULTIPLY_ADD'
factor.inputs[1].default_value=.60
factor.inputs[2].default_value=.28
world.links.new(lp.outputs[0],factor.inputs[0])
world.links.new(factor.outputs[0],bg.inputs[1])
for light in sc.objects:
    if light.type=='LIGHT':
        light.data.energy*=.48
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.004))
floor=bpy.context.object
floor.name='Studio'
mat=bpy.data.materials.new('Off-white')
mat.use_nodes=True
surf=mat.node_tree.nodes['Principled BSDF']
surf.inputs['Base Color'].default_value=(.85,.83,.8,1)
surf.inputs['Emission Color'].default_value=(.9,.85,.82,1)
surf.inputs['Emission Strength'].default_value=.32
floor.data.materials.append(mat)
def pose_error():
    bpy.context.view_layer.update()
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.max(np.linalg.norm(positions(ev.data)-v,axis=1))
error=pose_error()
print('max error',error,flush=True)
assert error<.00002
# A diagnostic curl, not a loaded exercise or a retargeted Meshy clip.
pb=arm.pose.bones['lowerarm01.R']
initial=pb.rotation_quaternion.copy()
basis=pb.matrix.to_quaternion()
for frame in range(1,50,2):
    angle=-radians(98)*(.5-.5*cos(2*pi*(frame-1)/48))
    pb.rotation_quaternion=initial @ basis.inverted() @ Quaternion((1,0,0),angle) @ basis
    pb.keyframe_insert('rotation_quaternion',frame=frame,group='Right elbow')
arm.animation_data.action.name='V5 curl QA'
sc.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
arm.select_set(True)
bpy.context.view_layer.objects.active=obj
sc.render.filepath='//preview/'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.type='MATERIAL'
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(dest/(variant+'.blend')),compress=True)
for frame in [1,25]:
    sc.frame_set(frame)
    if frame==25:
        sc.camera.location=(-4,-4,.90)
        sc.camera.rotation_euler=(Vector((0,0,.90))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    actual=positions(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
    length=np.linalg.norm(actual[edges[:,0]]-actual[edges[:,1]],axis=1)
    original=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
    print('stretch',frame,(length-original).max(),v[edges[np.argmax(length-original)]],flush=True)
    sc.render.filepath=str(dest/f'{variant}-{frame}.png')
    bpy.ops.render.render(write_still=True)
print('PASS',variant,len(v),len(mesh.polygons),flush=True)
