"""Audit the saved blend independently, checking movement and repeated poses."""
from pathlib import Path
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view

out = Path("out/curl-meshy02").resolve()
bpy.ops.wm.open_mainfile(filepath=str(out/"Meshy-Curl-02.blend"), use_scripts=False)
sc=bpy.context.scene
arm=sc.objects['SmartRigArmature']
body=sc.objects['MIF_Athlete']
bell=sc.objects['Dumbbell_R']
fore=arm.pose.bones['mixamorig:RightForeArm']
hand=arm.pose.bones['mixamorig:RightHand']
gain=body.active_material.node_tree.nodes['Curl • intensity']
assert len(arm.data.bones)==54
assert len([im for im in bpy.data.images if im.packed_file])>=3
assert bell.parent == arm and bell.parent_bone==hand.name
assert len(sc.timeline_markers)==2
poses=[]
axes=[]
margins=[]
lighting=[]
angles=[]
for f in range(1,sc.frame_end+1):
    sc.frame_set(f)
    assert sc.camera.name==('Profile' if f<=sc.frame_end//2 else 'Grip')
    poses.append(np.array(bell.matrix_world))
    axes.append(np.array((arm.matrix_world @ hand.matrix).inverted() @ bell.matrix_world))
    lighting.append(gain.inputs[1].default_value)
    angles.append(np.degrees((fore.head-fore.parent.head).angle(hand.head-fore.head)))
    points=[world_to_camera_view(sc,sc.camera,bell.matrix_world @ p.co) for p in bell.data.vertices]
    uv=np.array([p[:2] for p in points])
    margins.append(min(uv.min(),1-uv.max()))
assert min(margins)>0
assert np.max(np.ptp(axes,axis=0)) < 1e-5
assert max(lighting)>.98 and min(lighting)<.5
first,second=np.split(np.array(poses),2)
assert np.allclose(first,second,atol=1e-5)
print('Verified',len(poses),'frames, min projected margin',min(margins),
      'angle range',min(angles),max(angles),'gain',min(lighting),max(lighting),
      'hand-relative matrix drift',np.max(np.ptp(axes,axis=0)))
