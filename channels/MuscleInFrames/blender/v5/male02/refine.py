"""Standalone Blender 4.5 male study, derived non-destructively from V5 study 01."""
import sys
from pathlib import Path
from math import sin, cos, pi
import bpy
import numpy as np
from mathutils import Vector, Matrix, Quaternion

src = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
if out == src.parent or src.name != 'male.blend':
    raise ValueError('Use male.blend and a separate output directory')
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.open_mainfile(filepath=str(src))
sc = bpy.context.scene
body = sc.objects['V5 • Athlete']
arm = body.modifiers['Skeleton'].object
mesh = body.data
body['version'] = 'V5 male study 02'
sc.name = 'MIF | Male 02'
skin = body.active_material
nodes = skin.node_tree.nodes
link = skin.node_tree.links.new

def material(name, rgb, rough=.48):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb,1)
    b.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*rgb,1)
    return m

def bind(o,m,bone):
    o.data.materials.append(m)
    o.parent = arm
    o.parent_type = 'BONE'
    o.parent_bone = bone
    o.matrix_parent_inverse = (arm.matrix_world @ arm.data.bones[bone].matrix_local @
        Matrix.Translation((0,arm.data.bones[bone].length,0))).inverted()

def curve(name,pts,r,m,bone='head'):
    c=bpy.data.curves.new(name,'CURVE')
    c.dimensions='3D'
    c.bevel_depth=r
    c.bevel_resolution=3
    c.resolution_u=8
    s=c.splines.new('BEZIER')
    s.bezier_points.add(len(pts)-1)
    for pt,co in zip(s.bezier_points,pts):
        pt.co=co[:3]
        pt.radius=co[3] if len(co)>3 else 1
        pt.handle_left_type=pt.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,c)
    sc.collection.objects.link(o)
    bind(o,m,bone)
    return o

espresso=material('Dark roast',(.012,.004,.002))
chestnut=material('Walnut',(.042,.015,.006))
highlight=material('Copper sheen',(.087,.033,.014))
for o in list(sc.objects):
    base=o.name.split('.')[0]
    if base in ('Sweep','Quiff','Brow','Trainer','Heel','Lace','Outsole'):
        bpy.data.objects.remove(o,do_unlink=True)
    elif base in ('Hair base','Nape'):
        o.data.materials[0]=espresso
        if base=='Nape':
            o.scale=(.069,.046,.069)
    elif base in ('Pupil','Iris','Catchlight'):
        o.location.z-=.002
        o.location.y-=.001
        o.scale*=1.19

# Preserve skin weights and the neutral cage. Sculpt in a separate key.
body.shape_key_add(name='Basis')
shape=body.shape_key_add(name='Athletic silhouette')
shape.value=1
v=np.array([p.co[:] for p in mesh.vertices])
x,y,z=v.T.copy()
a=abs(x)
def bell(t,centre,width):
    return np.exp(-((t-centre)/width)**2)

face=bell(z,1.623,.117)*np.clip((-y-.01)/.08,0,1)
v[:,0]+=x*face*(.025+.088*bell(z,1.552,.032))
v[:,1]-=.006*face*bell(z,1.543,.026)
v[:,2]+=(z-1.632)*.32*bell(z,1.632,.014)*bell(a,.03,.021)*face
v[:,2]+=.004*bell(z,1.563,.01)*bell(a,.023,.009)*face
# Broader shoulders, upper back and pecs. Keep hips and wrists anchored.
v[:,0]+=x*(.049*bell(z,1.308,.115)+.047*bell(z,1.46,.06))*np.clip((.35-a)/.1,0,1)
v[:,1]-=.017*bell(z,1.298,.069)*bell(a,.082,.082)*np.clip(-y/.075,0,1)
for side in ('.L','.R'):
    for start,end,gain in [('upperarm01','lowerarm01',.064),('lowerarm01','wrist',.09)]:
        origin=np.array(arm.data.bones[start+side].head_local)
        axis=np.array(arm.data.bones[end+side].head_local)-origin
        t=(v-origin)@axis/(axis@axis)
        delta=v-origin-t[:,None]*axis
        factor=np.clip((.097-np.linalg.norm(delta,axis=1))/.022,0,1)
        v+=delta*(factor*gain*np.sin(pi*np.clip(t,0,1)))[:,None]
# Fabric folds follow rest coordinates so they deform with the skeleton.
torso=(a<.185)&(z>1.015)&(z<1.27)
folds=.004*np.sin(136*z+4*np.sin(14*x)+y*16)*bell(z,1.105,.056)
v[:,1]-=.018*bell(z,1.078,.027)*bell(x,0,.018)*np.clip(-y/.05,0,1)
v[:,1]+=torso*(folds*2.7+.014*bell(z,1.116,.073)+.01*bell(z,1.056,.012))*np.tanh(y*22)
v[:,0]+=torso*np.sign(x)*bell(a,.142,.024)*(.008*bell(z,1.056,.012)+.003*bell(z,1.105,.056)*np.sin(150*z+x*45))
leg=(z<1.046)&(z>.114)&(a<.285)
v[:,0]+=np.sign(x)*.013*bell(a,.15,.084)*bell(z,.938,.14)
axis_x=np.interp(z,[0,.48,.9],[.202,.146,.11])
angle=np.arctan2(y+.018,a-axis_x)
r=.009+.010*bell(z,.28,.19)+.007*bell(z,.59,.12)
r+=.009*np.sin(124*z+3*np.cos(angle)+x*15)*(bell(z,.24,.064)+bell(z,.5,.08))
r+=.008*bell(z,.153,.008)-.005*bell(z,.17,.007)
r*=np.clip((.94-z)/.26,0,1)*np.clip((z-.112)/.022,0,1)*leg
v[:,0]+=np.sign(x)*np.cos(angle)*r
v[:,1]+=np.sin(angle)*r
# Keep the fabric above the ankle, give the joggers a natural break.
v[:,0]+=np.sign(x)*(a>.12)*bell(z,.204,.048)*.009
# Integrate the cuffs into the weighted cage itself.
for sign,side in [(-1,'.R'),(1,'.L')]:
    foot=arm.data.bones['foot'+side].head_local
    d=np.column_stack(((v[:,0]-foot.x+sign*.003)/.048,(v[:,1]-foot.y-.006)/.056))
    radius=np.linalg.norm(d,axis=1)
    amount=(x*sign>0)*np.clip((z-.086)/.028,0,1)*np.clip((.19-z)/.027,0,1)
    v[:,:2]+=d*np.array([.048,.056])*((1/np.maximum(radius,.1)-1)*amount)[:,None]
for pt,co in zip(shape.data,v):
    pt.co=co

def field(name,values):
    mesh.attributes[name].data.foreach_set('value',np.asarray(values,dtype=np.float32))

field('Tank',np.minimum.reduce([.143+.045*np.clip((1.38-z)/.11,0,1)**2-a,
    1.389+np.minimum(.15,12*a*a)+np.where(y>0,.042,0)-z,z-1.045]))
field('Hem',np.minimum.reduce([.174-z,z-.136,a-.11]))
for n in nodes:
    if n.type=='MIX_RGB' and n.label=='Hem':
        n.inputs[2].default_value=(.012,.011,.014,1)
field('Sneakers',.066-z)
field('Joggers',np.minimum.reduce([1.075-z,.29-a,z-.136]))
field('Mouth',np.minimum.reduce([.006-abs(z-1.563)-.004*(a/.023)**2,-y-.146,.024-a]))
beard=np.minimum.reduce([1.569+.17*a+4.8*a*a-z,.074-a,-y-.07,z-1.503-.33*(y+.157)])
moustache=np.minimum.reduce([1.586-.22*a-z,z-1.569+.48*a,.037-a,-y-.14])
field('Stubble',np.minimum(np.maximum(beard,moustache),(a/.028)**2*.012+((z-1.563)/.010)**2*.012-.012))
for n in nodes:
    if n.type=='MIX_RGB':
        if n.label=='Stubble':
            n.inputs[2].default_value=(.036,.014,.007,1)
        if n.label=='Joggers':
            n.inputs[1].default_value=(.352,.14,.054,1)
            n.inputs[2].default_value=(.018,.015,.018,1)
        if n.label=='Mouth':
            n.inputs[2].default_value=(.276,.065,.037,1)
        if n.label=='Tank':
            n.inputs[2].default_value=(.002,.041,.052,1)
# Soften the edges of the short beard.
for n in list(nodes):
    if n.type=='ATTRIBUTE' and n.attribute_name=='Stubble':
        test=n.outputs['Fac'].links[0].to_node
        test.operation='MULTIPLY_ADD'
        test.inputs[1].default_value=115
        test.inputs[2].default_value=.48
        test.use_clamp=True


# Contour the hairline and beard with tapered curves.
for i in range(23):
    u=i/22
    xx=(u-.5)*.136
    curve('Nape lock',[(xx*.9,.02,1.715,.35),(xx,.052-.025*(2*u-1)**2,1.69,.99),
          (xx*.96,.059-.023*(2*u-1)**2,1.656,.94),
          (xx*.8,.041-.019*(2*u-1)**2,1.602+.027*(2*u-1)**2,.05)],
          .009,espresso if i%4 else chestnut)
for s in (-1,1):
    curve('Moustache',[(s*.0003,-.16,1.575,.10),(s*.009,-.159,1.576,.78),
          (s*.021,-.154,1.573,.86),(s*.029,-.147,1.565,.32),
          (s*.032,-.142,1.554,.05)],.0024,chestnut)
    for j in range(6):
        curve('Side wave',[(-s*.047,-.128,1.681+j*.005,.16),
              (s*.079,-.096,1.676+j*.006,.87),(s*.085,-.04,1.69+j*.006,1),
              (s*.071,.011,1.682+j*.006,.84),(s*.044,.045,1.651+j*.005,.15)],
              .009,chestnut if j%3==0 else espresso)
    curve('Brow',[(s*a,b,c,r) for a,b,c,r in [
        (.009,-.156,1.645,.36),(.019,-.156,1.648,1),(.038,-.152,1.655,.93),
        (.05,-.143,1.654,.59),(.059,-.134,1.649,.06)]],.005,espresso)
    curve('Lid',[(s*a,b,c,r) for a,b,c,r in [
        (.016,-.148,1.63,.15),(.028,-.148,1.636,.83),
        (.038,-.147,1.636,1),(.046,-.145,1.633,.04)]],.0012,espresso)
    # Tapered temples and sideburns.
    for j in range(10):
        u=j/9
        curve('Temple',[(s*.068,-.101+.065*u,1.597+.042*u,.12),
            (s*.079,-.096+.058*u,1.65+.011*u,.85),
            (s*.081,-.057+.064*u,1.685,1),
            (s*.061,.028+.013*u,1.681,.84),
            (s*.035,.054,1.624+.031*u,.12)],.009,espresso if j%3 else chestnut)
# Sweep the front locks away from the part in distinct waves.
for i in range(15):
    u=i/14
    x0=-.072+.138*u
    peak=1.737+.022*sin(4.5*u)+.008*cos(i*1.29)
    pts=[(x0,-.116-.02*sin(pi*u),1.665+.023*sin(pi*u)+.006*cos(i*.8),.22),
         (x0-.012+.009*sin(i*.88),-.125-.018*sin(pi*u),peak-.046+.009*cos(i*.87),.9),
         (x0+.013+.014*sin(i*.65),-.119-.017*sin(pi*u),peak-.011,1),
         (x0+.003+.009*sin(i*.65),-.071,peak,.92),
         (x0*.88,-.012,1.748+.009*sin(u*3.14),.92),
         (x0*.8,.041,1.715,.83),(x0*.69,.046,1.663,.1)]
    curve('Wave',pts,.014 if i<12 else .012,chestnut if i%3==0 else espresso)
    for k in (-2,-1,1,2):
        curve('Filament',[(xx+k*.004,yy-.009*rr,zz+.009*rr,rr) for xx,yy,zz,rr in pts],
              .0004,highlight if i%4==0 else chestnut)

# A loose forelock breaks the silhouette of the swept part.
for i in range(4):
    u=i*.003
    curve('Forelock',[(-.044+u,-.091,1.729,.28),(-.029+u,-.141,1.727,1),
          (-.048+u,-.152,1.706,.89),(-.053+u,-.143,1.687,.56),
          (-.038+u,-.15,1.677,.02)],.007,espresso if i!=1 else chestnut)

# Fine grain and variations in growth soften the beard.
tex=nodes.new('ShaderNodeTexNoise')
tex.location=(-970,650)
tex.inputs['Scale'].default_value=315
tex.inputs['Detail'].default_value=2
ramp=nodes.new('ShaderNodeValToRGB')
ramp.location=(-720,650)
ramp.color_ramp.elements[0].position=.28
ramp.color_ramp.elements[0].color=(.009,.003,.001,1)
ramp.color_ramp.elements[1].position=.75
ramp.color_ramp.elements[1].color=(.073,.029,.013,1)
link(tex.outputs['Fac'],ramp.inputs[0])
link(ramp.outputs[0],next(n for n in nodes if n.label=='Stubble').inputs[2])
bump=nodes.new('ShaderNodeBump')
bump.location=(20,620)
bump.inputs['Distance'].default_value=.00045
bump.inputs['Strength'].default_value=.24
link(tex.outputs['Fac'],bump.inputs['Height'])
link(bump.outputs['Normal'],nodes['Principled BSDF'].inputs['Normal'])

# Cross-sections along the shoe from toe to heel.
cream=material('Canvas',(.72,.65,.56),.65)
rubber=material('Rubber',(.59,.51,.425),.73)
lace=material('Cotton',(.91,.855,.767))
def shoe(name,sections,m,bone,centre):
    verts,faces=[],[]
    n=32
    for j,(y,width,bottom,top) in enumerate(sections):
        for i in range(n):
            angle=2*pi*i/n
            dx,dz=cos(angle),sin(angle)
            verts.append((centre+width*np.sign(dx)*abs(dx)**.68,y,
                (bottom+top)/2+(top-bottom)/2*np.sign(dz)*abs(dz)**.63))
            if j:
                p=(j-1)*n+i
                q=(j-1)*n+(i+1)%n
                faces.append((p,p+n,q+n,q))
    faces.extend([tuple(range(n)),tuple(reversed(range(len(verts)-n,len(verts))))])
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(verts,[],faces)
    o=bpy.data.objects.new(name,geo)
    sc.collection.objects.link(o)
    for f in geo.polygons:
        f.use_smooth=True
    o.modifiers.new('Smooth','SUBSURF').render_levels=2
    bind(o,m,bone)

for s,bone in [(-1,'foot.R'),(1,'foot.L')]:
    centre=s*.198
    rings=[(-.228,.021,.043),(-.216,.056,.055),(-.171,.069,.069),
        (-.123,.067,.078),(-.084,.060,.113),(-.039,.061,.123),
        (.018,.056,.110),(.059,.053,.108),(.076,.03,.099)]
    shoe('Footbed',[(y,w+.003,-.015+.011*(y<-.21),.024) for y,w,h in rings],rubber,bone,centre)
    shoe('Midsole',[(y,w+.004,-.006,.032) for y,w,h in rings],lace,bone,centre)
    shoe('Upper',[(y,w,.012,h) for y,w,h in rings],cream,bone,centre)
    for i in range(6):
        y=-.148+i*.014
        h=.081+i*.0073
        for direction in [-1,1]:
            curve('Cotton lace',[(centre+dx,y+direction*dx*.24,h-abs(dx)*.32)
                                  for dx in [-.033,0,.033]],.0023,lace,bone)
    for direction in [-1,1]:
        curve('Stitch',[(centre+direction*w*.94,y,h*.59) for y,w,h in rings[1:-1]],.0019,lace,bone)


# Preview pose only.
for s,side in [(-1,'.R'),(1,'.L')]:
    # Give the forearms a softer inward angle.
    pb=arm.pose.bones['upperarm01'+side]
    q=pb.bone.matrix_local.to_quaternion()
    pb.rotation_quaternion=q.inverted() @ Quaternion((0,1,0),s*.051) @ q @ pb.rotation_quaternion

    # Turn thumbs forward and relax the hands in the presentation pose.
    wrist=arm.pose.bones['wrist'+side]
    basis=wrist.matrix.to_quaternion()
    wrist.rotation_quaternion=basis.inverted() @ Quaternion((0,0,1),s*.68) @ basis
    wrist.scale=(.93,.89,.93)
    ankle=arm.pose.bones['foot'+side]
    basis=ankle.matrix.to_quaternion()
    ankle.rotation_quaternion=basis.inverted() @ Quaternion((0,1,0),-s*.065) @ basis

def aim(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()

sc.world.color=(.19,.166,.148)
for o in sc.objects:
    if o.type=='LIGHT':
        o.data.energy=0
for name,pos,power,size,rgb in [
        ('Key',(-2.2,-2.8,3.8),305,2.1,(1,.84,.69)),
        ('Softbox',(2,-3,2.2),75,2.6,(.96,.97,1)),
        ('Copper',(-1.5,1.3,2.6),145,1.7,(1,.67,.4)),
        ('Edge',(1.4,1.6,2.4),105,1.3,(.52,.88,1))]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    o=bpy.context.object
    o.name=name
    o.data.energy=power
    o.data.size=size
    o.data.color=rgb
    aim(o,(0,0,1.24))
floor=bpy.data.materials['Pearl'].node_tree.nodes['Principled BSDF']
floor.inputs['Emission Color'].default_value=(1,.86,.81,1)
floor.inputs['Emission Strength'].default_value=.05
# Keep ground bounce low while presenting a light seamless background.
ground=bpy.data.materials['Pearl'].node_tree
ground.links.new(ground.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray'],floor.inputs['Emission Strength'])
sc.world.use_nodes=True
world=sc.world.node_tree
background=world.nodes['Background']
background.inputs[0].default_value=(.94,.83,.76,1)
path=world.nodes.new('ShaderNodeLightPath')
strength=world.nodes.new('ShaderNodeMath')
strength.operation='MULTIPLY_ADD'
strength.inputs[1].default_value=1.35
strength.inputs[2].default_value=.09
world.links.new(path.outputs['Is Camera Ray'],strength.inputs[0])
world.links.new(strength.outputs[0],background.inputs[1])
for name in ['Front','Back','Profile']:
    sc.objects[name].data.ortho_scale=1.94
bpy.ops.object.camera_add(location=(0,-4,1.626))
portrait=bpy.context.object
portrait.name='Portrait'
portrait.data.type='ORTHO'
portrait.data.ortho_scale=.38
aim(portrait,(0,0,1.626))
sc.camera=sc.objects['Front']
sc.render.resolution_x=800
sc.render.resolution_y=1200
sc.cycles.samples=32
sc.render.filepath='//preview/'
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=body
body.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'MIF-Male-02.blend'),compress=True)
if 'draft' in sys.argv:
    sc.render.resolution_percentage=60
    sc.cycles.samples=8
for name in ('Portrait','Front','Profile','Back'):
    sc.camera=sc.objects[name]
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
