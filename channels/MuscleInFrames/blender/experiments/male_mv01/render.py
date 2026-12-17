"""Inspect the generated 3D surface in Blender without loading earlier studies."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
from math import pi
out=Path(sys.argv[1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=4
sc.cycles.max_bounces=2
sc.cycles.use_denoising=True
sc.render.resolution_x=1440
sc.render.resolution_y=900
sc.render.resolution_percentage=100
sc.view_settings.view_transform='Standard'
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.84,.805,.78)
bpy.ops.wm.ply_import(filepath=str(out/'male.ply'),import_colors='SRGB')
o=bpy.context.object
o.name='MV01'
for f in o.data.polygons:
    f.use_smooth=True
m=bpy.data.materials.new('Projected colour')
m.use_nodes=True
o.data.materials.append(m)
nodes=m.node_tree.nodes
links=m.node_tree.links
c=nodes.new('ShaderNodeVertexColor')
c.layer_name=o.data.color_attributes[0].name
c.location=(-410,260)
shader=nodes['Principled BSDF']
shader.inputs['Specular IOR Level'].default_value=.06
shader.inputs['Roughness'].default_value=.8
links.new(c.outputs['Color'],shader.inputs['Base Color'])
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background']
bg.inputs[0].default_value=(.94,.885,.856,1)
lp=sc.world.node_tree.nodes.new('ShaderNodeLightPath')
factor=sc.world.node_tree.nodes.new('ShaderNodeMath')
factor.operation='MULTIPLY_ADD'
factor.inputs[1].default_value=.55
factor.inputs[2].default_value=.36
sc.world.node_tree.links.new(lp.outputs[0],factor.inputs[0])
sc.world.node_tree.links.new(factor.outputs[0],bg.inputs[1])
def aim(o):
    o.rotation_euler=(Vector((0,0,.9))-o.location).to_track_quat('-Z','Y').to_euler()
for xyz,power in [((-2,-4,4),310),((3,-3,2),150),((0,2,3),200)]:
    bpy.ops.object.light_add(type='AREA',location=xyz)
    l=bpy.context.object
    l.data.energy=power
    l.data.size=4
    aim(l)
bpy.ops.object.camera_add(location=(0,-6,.9))
cam=bpy.context.object
aim(cam)
cam.data.type='ORTHO'
cam.data.ortho_scale=1.96
sc.camera=cam
sc.render.resolution_x=650
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.overlay.show_overlays=False
        area.spaces.active.shading.type='MATERIAL'
bpy.ops.object.select_all(action='DESELECT')
o.select_set(True)
bpy.context.view_layer.objects.active=o
bpy.ops.wm.save_as_mainfile(filepath=str(out/'MV01.blend'),compress=True)
sc.render.resolution_x=1440
sc.render.resolution_y=810
cam.data.ortho_scale=3.48
for x,angle in [(-.42,-.76),(.42,-pi/2),(1.26,pi)]:
    obj=o.copy()
    sc.collection.objects.link(obj)
    obj.location.x=x
    obj.rotation_euler.z=angle
o.location.x=-1.26
sc.render.filepath=str(out/'review.png')
bpy.ops.render.render(write_still=True)
shader.inputs['Base Color'].default_value=(.46,.46,.46,1)
links.remove(shader.inputs['Base Color'].links[0])
sc.render.filepath=str(out/'clay.png')
bpy.ops.render.render(write_still=True)
