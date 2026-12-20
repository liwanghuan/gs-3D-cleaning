"""Read-only: are the 3D points that the 8 disputed images see in GOF on the laser surface?"""
import sys, struct, json, numpy as np
R0=""; sys.path.insert(0, R0+"src")
from colmap_io import qvec_to_R
from align_reference import read_tnt_log, umeyama, to_h, apply, rot_angle_deg, crop_mask
from scipy.spatial import cKDTree
SP=R0+"data/models_laser/Courthouse_run1/sparse/0/"
def rd(f,fmt): return struct.unpack("<"+fmt, f.read(struct.calcsize("<"+fmt)))
imgs={}
with open(SP+"images.bin","rb") as f:
    for _ in range(rd(f,"Q")[0]):
        iid,*v=rd(f,"idddddddi"); q=np.array(v[0:4]); t=np.array(v[4:7]); name=b""
        while (c:=f.read(1))!=b"\0": name+=c
        n=rd(f,"Q")[0]; d=np.frombuffer(f.read(24*n),dtype=[("x","<f8"),("y","<f8"),("p","<i8")])
        imgs[name.decode()]=dict(q=q,t=t,p3=d["p"][d["p"]>=0])
pid,xyz={},[]
with open(SP+"points3D.bin","rb") as f:
    for i in range(rd(f,"Q")[0]):
        p,x,y,z,r,g,b,e=rd(f,"QdddBBBd"); tl=rd(f,"Q")[0]; f.read(8*tl); pid[p]=i; xyz.append((x,y,z))
xyz=np.array(xyz)
names=sorted(imgs); log=read_tnt_log(R0+"data/tnt/courthouse/Courthouse_COLMAP_SfM.log")
Rw=np.stack([qvec_to_R(imgs[n]["q"]) for n in names]); tw=np.stack([imgs[n]["t"] for n in names])
Ci=-np.einsum("nji,nj->ni",Rw,tw); Ct=log[:,:3,3]
Tg=np.loadtxt(R0+"data/tnt/courthouse/Courthouse_trans.txt")
bad=["000292.jpg","000293.jpg","000294.jpg","000402.jpg","000795.jpg","000796.jpg","000880.jpg","000881.jpg"]
keep=np.array([n not in bad for n in names])
s,R,t=umeyama(Ci[keep],Ct[keep]); T=Tg@to_h(s,R,t)
# subsampled scan via memmap (every 10th point)
hdr=open(R0+"data/tnt/courthouse/Courthouse.ply","rb").read(400); off=hdr.index(b"end_header\n")+len(b"end_header\n")
mm=np.memmap(R0+"data/tnt/courthouse/Courthouse.ply",dtype=[("x","<f8"),("y","<f8"),("z","<f8"),("c","u1",3)],mode="r",offset=off,shape=(59142190,))
sc=np.stack([mm["x"][::10],mm["y"][::10],mm["z"][::10]],1).astype(np.float64); del mm
crop=json.load(open(R0+"data/tnt/courthouse/Courthouse.json")); sc=sc[crop_mask(sc,crop)]
tree=cKDTree(sc); print("scan subsample (every 10th, in crop):",len(sc))
def nn(ids):
    P=apply(T,xyz[[pid[i] for i in ids if i in pid]]); d,_=tree.query(P,workers=2); return d
rng=np.random.default_rng(0)
ctrl=[n for n in rng.choice(np.array(names)[keep],8,replace=False)]
print("name        n_pts  NN-to-scan p50   p90   share<0.25m   (metres, scan frame; subsampled scan adds ~cm)")
for grp,lst in (("disputed",bad),("control",ctrl)):
    for n in lst:
        d=nn(imgs[n]["p3"]); print(f"{grp:8s} {n} {len(d):6d} {np.median(d):8.3f} {np.percentile(d,90):6.3f} {np.mean(d<0.25):8.2f}")
# where do the two candidate camera centres sit? distance from each to the scan
i=[names.index(n) for n in bad]
Cg=apply(T,Ci[i]); Cl=apply(Tg,Ct[i])
for n,a,b in zip(bad,Cg,Cl):
    print(n,"GOF centre->nearest scan %.2f m | T&T centre->nearest scan %.2f m | GOF-T&T gap %.1f m"%(tree.query(a)[0],tree.query(b)[0],np.linalg.norm(a-b)))
