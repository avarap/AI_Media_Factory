"""Reopen the revision, render a turnaround and test right-arm deformation in memory."""
import sys
from pathlib import Path
from math import pi
import bpy
from mathutils import Quaternion, Matrix

out=Path(sys.argv[1]).resolve()
bpy.ops.wm.open_mainfile(filepath=str(out/'MIF-Male-02.blend'))
sc=bpy.context.scene
body=sc.objects['V5 • Athlete']
arm=body.modifiers['Skeleton'].object
assert len(arm.data.bones)==163
assert len(body.data.vertices)==13380
assert body.data.shape_keys.key_blocks['Athletic silhouette'].value==1
assert all(any(group.group<163 and group.weight>0 for group in v.groups) for v in body.data.vertices)
assert not bpy.data.libraries
sc.cycles.samples=16
sc.camera=sc.objects['Front']
sc.render.resolution_x=600
sc.render.resolution_y=900
arm.hide_set(False)
bpy.context.view_layer.update()
pb=arm.pose.bones['lowerarm01.R']
q=pb.bone.matrix_local.to_quaternion()
initial=pb.rotation_quaternion.copy()
wrist=arm.pose.bones['wrist.R']
before=wrist.head.copy()
pb.rotation_quaternion=q.inverted() @ Quaternion((1,0,0),-1.25) @ q @ initial
bpy.context.view_layer.update()
assert (wrist.head-before).length>.1
mix=body.active_material.node_tree.nodes['Biceps.R']
mix.mute=False
sc.render.filepath=str(out/'Flex.png')
bpy.ops.render.render(write_still=True)
mix.mute=True
pb.rotation_quaternion=initial
bpy.context.view_layer.update()
assert (wrist.head-before).length<.0001

# Render three evaluated instances for comparison. Never save them into the master.
graph=bpy.context.evaluated_depsgraph_get()
copies=[]
for obj in list(sc.objects):
    if obj.type not in ('MESH','CURVE') or obj.name=='Plane':
        continue
    evaluated=obj.evaluated_get(graph)
    geo=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=graph)
    for offset,angle in [(-.88,0),(0,-pi/2),(.88,pi)]:
        clone=bpy.data.objects.new('View',geo)
        clone.matrix_world=Matrix.Translation((offset,0,0)) @ Matrix.Rotation(angle,4,'Z') @ evaluated.matrix_world
        copies.append(clone)
for obj in list(sc.objects):
    if obj.type in ('MESH','CURVE') and obj.name!='Plane':
        obj.hide_render=True
for obj in copies:
    sc.collection.objects.link(obj)
sc.render.resolution_x=1536
sc.render.resolution_y=1024
sc.camera.data.ortho_scale=2.91
sc.render.filepath=str(out/'Turnaround.png')
bpy.ops.render.render(write_still=True)
print('PASS: standalone model, 163 bones, populated weights, right arm pose and recovery')
