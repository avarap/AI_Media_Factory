"""Reopen both files, check skinning and render a temporary biceps test."""
import sys
from pathlib import Path
import bpy
from mathutils import Quaternion

out = Path(sys.argv[1]).resolve()
for sex in ('female', 'male'):
    bpy.ops.wm.open_mainfile(filepath=str(out / f'{sex}.blend'))
    sc = bpy.context.scene
    body = sc.objects['V5 • Athlete']
    arm = body.modifiers['Skeleton'].object
    assert len(arm.data.bones) == 163
    assert all(sc.objects[k].type == 'CAMERA' for k in ('Front','Profile','Back'))
    assert all(any(g.group < 163 and g.weight > 0 for g in v.groups) for v in body.data.vertices)
    for side in ['.L','.R']:
        assert max(a.value for a in body.data.attributes['Flex'+side].data) > .8
    arm.hide_set(False)
    bone = arm.pose.bones['lowerarm01.R']
    q = bone.bone.matrix_local.to_quaternion()
    before = arm.pose.bones['wrist.R'].head.copy()
    bone.rotation_quaternion = q.inverted() @ Quaternion((1,0,0),-1.25) @ q @ bone.rotation_quaternion
    bpy.context.view_layer.update()
    assert (arm.pose.bones['wrist.R'].head-before).length > .1
    body.active_material.node_tree.nodes['Biceps.R'].mute = False
    sc.render.filepath = str(out / f'{sex}-test.png')
    bpy.ops.render.render(write_still=True)
    print('PASS',sex,flush=True)
