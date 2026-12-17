"""Fit an implicit field to the approved three-view male character sheet."""
from pathlib import Path
import hashlib
from scipy.ndimage import distance_transform_edt
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
import torch
from torch import nn
from skimage.measure import marching_cubes
import trimesh

src=Path('/ref/hombre.png')
assert hashlib.sha256(src.read_bytes()).hexdigest()=='6e1247ada3354cd59534570610483855920837f74626774e14f7943c7176c8cb'
rgb=cv2.imread(str(src))[:,:,::-1].copy()
mask=(rgb[:,:,1]<190)|(rgb[:,:,2]<177)
rows=np.arange(1024)
torch.manual_seed(42)
device='cuda'
print(torch.cuda.get_device_name())

def edge(center,lo,hi):
    out=[]
    for row in mask:
        indices=np.flatnonzero(row[lo:hi])
        out.append([lo+indices[0]-center,lo+indices[-1]-center] if len(indices) else [0,0])
    return np.array(out,dtype=float).T

# Relative coordinates in sheet pixels. Normalize left/right widths to match the
# symmetric rest pose. Back and front have opposite camera directions.
fl,fr=edge(315,100,540)
bl,br=edge(1218,990,1440)
pl,pr=edge(765,620,890)
w=(fr-fl+br-bl)/4
mid=(fr+fl+br+bl)/4
def interp(pairs):
    return np.interp(rows,*zip(*pairs))

def gaps(cx,mirror):
    coords=cx+mirror*np.arange(210)
    area=mask[:,coords]
    inside=np.zeros(1024)
    outside=np.zeros(1024)
    leg=np.zeros(1024)
    for j in range(312,890):
        seq=area[j]
        if j<575:
            off=np.where(~seq[63:155])[0]+63
            if len(off):
                inside[j]=off.min()
                end=np.where(seq[int(inside[j]):])[0]
                outside[j]=end[0]+inside[j] if len(end) else 0
        if j>=548:
            m=np.where(seq[:100])[0]
            leg[j]=m.min() if len(m) else 0
    return np.array([inside,outside,leg])
inner,outer,leg=np.mean([gaps(cx,s) for cx in (315,1218) for s in (-1,1)],0)
torso=w.copy()
torso[227:335]=interp([(226,w[226]),(250,109),(289,99),(315,94),(335,inner[335])])[227:335]
torso[335:570]=inner[335:570]
torso[570:590]=interp([(569,inner[569]),(590,w[590])])[570:590]
arm_center=(outer+w)/2
arm_radius=(w-outer)/2
def fill(a,start,stop,pairs):
    a[start:stop]=interp(pairs)[start:stop]
fill(arm_center,192,335,[(195,98),(223,108),(257,116),(300,120),(335,arm_center[335])])
fill(arm_radius,192,335,[(195,0),(208,17),(236,27),(267,34),(309,31),(335,arm_radius[335])])
fill(arm_center,474,588,[(474,arm_center[474]),(504,181),(536,184),(564,183),(584,176)])
fill(arm_radius,474,588,[(474,arm_radius[474]),(512,22),(540,18),(565,11),(579,2),(584,0)])
fill(torso,526,590,[(526,105),(552,106),(572,105),(590,w[590])])
fill(torso,880,985,[(880,96),(892,97),(918,112),(942,123),(961,126),(973,114),(981,0)])
fill(leg,880,985,[(880,58),(895,57),(935,51),(960,46),(973,55),(981,89)])
fill(pl,887,986,[(887,-12),(895,-22),(913,-43),(934,-68),(946,-99),(962,-104),(972,-94),(983,0)])
fill(pr,887,986,[(887,41),(909,54),(940,60),(965,61),(973,55),(983,0)])
torso[:35]=0
# Constrain the shoulder cap to the observed outer silhouette.
arm_radius[:206]=0
arm_center[206:335]=np.minimum(arm_center[206:335],w[206:335]-arm_radius[206:335]-1)
arm_radius[206:335]*=np.clip((rows[206:335]-206)/32,0,1)**.5
arm_center[206:335]=w[206:335]-arm_radius[206:335]-1
fill(arm_radius,488,584,[(488,19),(511,18),(529,14),(549,11),(560,9),(575,3),(580,0)])
fill(arm_center,488,584,[(488,182),(512,185),(550,187),(566,181),(580,175)])
arm_radius[:195]=0
arm_radius[580:]=0
# Overlapping rounded sections for hips and legs, with separate arms.
def section(cx,rx,cy,ry):
    return np.stack(np.broadcast_arrays(cx,rx,cy,ry),axis=-1)
depth=(pl+pr)/2
ry=(pr-pl)/2
mid=np.clip(mid,-3,3)
sections=[section(mid,np.where(rows<559,torso*np.clip((561-rows)/51,0,1)**.42,0),depth,ry)]
for sign in (-1,1):
    sections.append(section(sign*(torso+leg)/2,np.where((rows>=491)&(rows<975),(torso-leg)/2,0),depth,ry*np.clip((rows-487)/53,0,1)**.5))
    sections.append(section(sign*arm_center,arm_radius,interp([(206,10),(292,2),(344,11),(460,-10),(580,-28)]),
                            arm_radius*1.06+interp([(440,0),(490,7),(560,6)])))
# The two leg volumes separate at the crotch.
for k in (1,3):
    sections[k][490:563,1]+=np.clip((562-rows[490:563])/38,0,1)*3
    sections[k][490:563,0]-=np.sign(sections[k][490:563,0])*np.clip((562-rows[490:563])/38,0,1)*3
params=gaussian_filter1d(np.stack(sections,axis=1),3.2,axis=0)
params[:,:,1:4:2]=np.maximum(params[:,:,1:4:2],.1)
print(params[350])
# Thin palms in the frontal view. Model separate tapered fingers below them.
for k,sign in [(2,-1),(4,1)]:
    params[479:583,k,0]=sign*interp([(479,182),(503,183),(527,185),(550,183)])[479:583]
    params[479:583,k,1]=interp([(479,16),(508,16),(523,13),(539,.1)])[479:583]
    params[479:583,k,3]=interp([(479,22),(507,26),(521,23),(539,.1)])[479:583]
# Reduce the profile nose's influence on the cheeks.
nose=np.exp(-((rows-125)/8)**2)*9
params[:,0,2]+=nose*.5
params[:,0,3]-=nose*.5
params=torch.tensor(params,dtype=torch.float32,device=device)

def teacher(p,detail=False):
    x,y,j=p.unbind(1)
    cx,rx,cy,ry=params[j.long().clamp(0,1023)].unbind(2)
    u=(x[:,None]-cx)/rx
    v=(y[:,None]-cy)/ry
    dist=((u*u+v*v).sqrt()-1)*torch.minimum(rx,ry)
    dist+=torch.relu(3-rx)*8
    if detail:
        idx=dist.argmin(1)
        key=(torch.arange(len(idx),device=device),idx)
        return torch.stack([u[key],v[key],idx,cx[key],rx[key],cy[key],ry[key]],1)
    # Smooth union at shoulders and hips.
    sdf=-3*torch.logsumexp(-dist/3,dim=1)
    sdf-=10*torch.exp(-((j-125)/9)**2-(x/9)**2)*torch.sigmoid(-y/5)
    # End points in the occluded hand are estimates, not measured joint positions.
    for digit,length in enumerate((55,61,57,46,36)):
        thumb=digit==4
        t=((j-(497 if thumb else 513))/length).clamp(0,1)
        px=167-9*t if thumb else 186-6*t*t+2*digit
        py=-42-12*t if thumb else -43+11*digit+(digit-1.5)*2*t
        pz=(497 if thumb else 513)+length*t
        radius=(7.5 if thumb else 5.9)-t*1.6
        f=((x.abs()-px)**2+(y-py)**2+(j-pz)**2).sqrt()-radius
        sdf=torch.minimum(sdf,f)
    return sdf

# Multiscale coordinate MLP learns a regularized signed distance. The skip
# connection retains silhouette detail that a small network smooths away.
freq=2**torch.arange(6,device=device)*.014
net=nn.Sequential(nn.Linear(39,96),nn.SiLU(),nn.Linear(96,96),nn.SiLU(),
                  nn.Linear(96,64),nn.SiLU(),nn.Linear(64,1)).cuda()
def predict(p):
    t=(p[:,:,None]*freq).flatten(1)
    return net(torch.cat([p/500,t.sin(),t.cos()],1)).flatten()*30
opt=torch.optim.AdamW(net.parameters(),lr=.002)
torch.set_float32_matmul_precision('high')
size=torch.tensor([432,246,952],device=device)
origin=torch.tensor([-216,-123,29],device=device)
for i in range(1601):
    p=torch.rand((16384,3),device=device)*size+origin
    target=teacher(p).clamp(-40,40)
    loss=((predict(p)-target).abs()/(1+target.abs()*.08)).mean()
    opt.zero_grad()
    loss.backward()
    opt.step()
    if i%400==0:
        print(i,round(loss.item(),3))
    if i==1200:
        opt.param_groups[0]['lr']=.0004

@torch.no_grad()
def extract():
    grid=[]
    for start in range(29,981,4):
        p=torch.cartesian_prod(torch.arange(start,start+4,device=device),
                               torch.arange(-123,123,2,device=device),
                               torch.arange(-216,216,2,device=device))[:,[2,1,0]].float()
        alpha=torch.where((p[:,2]>492)&(p[:,2]<590)&(p[:,0].abs()>140),.06,.35)
        values=teacher(p)*(1-alpha)+predict(p)*alpha
        grid.append(values.reshape(4,123,216).cpu().numpy())
    verts,faces,_,_=marching_cubes(np.stack(grid).reshape(-1,123,216),level=0,spacing=(1,2,2))
    xyz=verts[:,[2,1,0]]+[-216,-123,29]
    xyz[:,2]=974-xyz[:,2]
    m=trimesh.Trimesh(xyz,faces)
    m=max(m.split(only_watertight=False),key=lambda obj:len(obj.faces))
    m.fix_normals()
    trimesh.smoothing.filter_taubin(m,iterations=6)
    return m

m=extract()
xyz=np.array(m.vertices)
xyz[:,2]=974-xyz[:,2]
u,v,idx,cx,rx,cy,ry=teacher(torch.tensor(xyz,device=device,dtype=torch.float32),True).cpu().numpy().T
j=np.clip(np.rint(xyz[:,2]),36,972).astype(int)
# Reproject only foreground pixels. Resolve occlusions before interpolation.
valid=mask.copy()
valid[:885]&=((rgb[:885,:,0].astype(int)-rgb[:885,:,2])>31)|(rgb[:885,:,0]<180)
valid[885:]=True
valid=cv2.erode(valid.astype(np.uint8),np.ones((4,4),np.uint8))
iy,ix=distance_transform_edt(1-valid,return_distances=False,return_indices=True)
def sample(x):
    key=(j,np.rint(x).astype(int))
    return rgb[iy[key],ix[key]].astype(float)
x=cx+np.clip(u,-.95,.95)*np.maximum(0,rx-2)
front=sample(315+x)
back=sample(1218-x)
side=sample(765+cy+np.clip(v,-.96,.96)*(ry-2))
weight=np.clip(.5+v*3,0,1)[:,None]
color=front*(1-weight)+back*weight
side_weight=np.clip((np.abs(u)-.61)*3,0,1)*np.where((j<202)|(j>890),1,0)
color=color*(1-side_weight[:,None])+side*side_weight[:,None]
# Front and rear arms differ in pose. Prevent the shirt from bleeding onto the skin.
limb=((idx==2)|(idx==4))&(j>214)
bad=limb&((color[:,0]-color[:,2]<35)|(color[:,0]<130))
color[bad]=front[bad]*.5+np.array([211,132,78])*.5
digits=(j>510)&(j<590)&(abs(xyz[:,0])>139)
color[digits]=np.clip(color[digits]*.32+np.array([216,139,87])*.68,0,255)
color[limb]*=.94
color[j>893]*=.89
color[(j<202)]*=.95
m.vertices/=520
m.visual.vertex_colors=color.astype(np.uint8)
print(len(m.vertices),len(m.faces),m.is_watertight,m.bounds)
m.export('/out/male.ply')
# glTF uses Y-up. Keep the PLY Z-up for Blender.
m.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
m.export('/out/male.glb')
torch.save(net.state_dict(),'/out/field.pt')
