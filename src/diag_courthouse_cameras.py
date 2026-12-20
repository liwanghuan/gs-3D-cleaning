"""Read-only diagnosis of the Courthouse alignment failure (2026-12-20): per-camera residuals,
inlier refit, the cameras with metre-scale errors. Run from the repository root. Changes nothing."""
import sys, numpy as np
sys.path.insert(0, "src")
from colmap_io import read_sparse, qvec_to_R
from align_reference import read_tnt_log, umeyama, to_h, apply, rot_angle_deg
cams, images, (pts, err, track) = read_sparse("data/models_laser/Courthouse_run1/sparse/0")
imgs = sorted(images.values(), key=lambda im: im["name"])
log = read_tnt_log("data/tnt/courthouse/Courthouse_COLMAP_SfM.log")
Rw = np.stack([qvec_to_R(im["qvec"]) for im in imgs]); tw = np.stack([im["tvec"] for im in imgs])
Ci = -np.einsum("nji,nj->ni", Rw, tw); Rci = np.transpose(Rw,(0,2,1))
Ct = log[:, :3, 3]; Rct = log[:, :3, :3]
Tg = np.loadtxt("data/tnt/courthouse/Courthouse_trans.txt")
def resid(mask):
    s,R,t = umeyama(Ci[mask], Ct[mask]); T = Tg @ to_h(s,R,t)
    e = np.linalg.norm(apply(T,Ci)-apply(Tg,Ct),axis=1); a = rot_angle_deg(R@Rci, Rct); return e,a
e,a = resid(np.ones(len(Ci),bool))
print("all-camera fit: RMS %.3f median %.3f" % (np.sqrt((e**2).mean()), np.median(e)))
# iterative inlier refit (diagnostic only)
m = np.ones(len(Ci),bool)
for it in range(10):
    e,a = resid(m); thr = max(3*np.median(e[m]), 1e-6); m = e < thr
e,a = resid(m)
print("after inlier refit: inliers %d of %d; inlier RMS %.4f m, median %.4f; outlier median %.2f m" % (m.sum(), len(m), np.sqrt((e[m]**2).mean()), np.median(e[m]), np.median(e[~m]) if (~m).any() else 0))
print("orientation err inliers median %.3f deg, outliers median %.1f deg" % (np.median(a[m]), np.median(a[~m]) if (~m).any() else 0))
idx = np.where(~m)[0]
if len(idx):
    runs=[]; st=idx[0]; pv=idx[0]
    for i in idx[1:]:
        if i!=pv+1: runs.append((st,pv)); st=i
        pv=i
    runs.append((st,pv))
    print("outlier index runs (name order):", [(imgs[s]['name'],imgs[e_]['name'],e_-s+1) for s,e_ in runs][:20], "n runs", len(runs))
for thr in (0.1,0.5,1,5):
    print("cameras with error < %.1f m under inlier fit: %d" % (thr, (e<thr).sum()))
# is the Inria trajectory self-consistent? consecutive-camera step lengths, scaled
s,R,t = umeyama(Ci[m], Ct[m])
st_i = np.linalg.norm(np.diff(Ci,axis=0),axis=1)*s; st_t = np.linalg.norm(np.diff(Ct,axis=0),axis=1)
r = st_i/np.maximum(st_t,1e-9)
print("consecutive step ratio GOF/T&T (should be ~1): median %.3f, p5 %.3f, p95 %.3f" % (np.median(r), np.percentile(r,5), np.percentile(r,95)))
# images registered in GOF sparse vs points
print("GOF sparse: images %d, points %d" % (len(images), len(pts)))
big = np.where(e>=1.0)[0]
print("cameras with error >= 1 m:", [(imgs[i]['name'], round(float(e[i]),2), round(float(a[i]),1)) for i in big])
# neighbours in T&T order: are these isolated jumps in T&T or in GOF?
for i in big:
    j=[k for k in (i-1,i+1) if 0<=k<len(Ci)]
    dt=[np.linalg.norm(Ct[i]-Ct[k]) for k in j]; di=[np.linalg.norm(Ci[i]-Ci[k])*s for k in j]
    print(imgs[i]['name'], "step to neighbours T&T %s  GOF %s" % (np.round(dt,2), np.round(di,2)))
# with those excluded, all-camera RMS of the remaining set fitted on all of them
keep = e<1.0
e2,a2 = resid(keep)
print("fit on %d cameras with error<1 m: RMS %.4f median %.4f max %.4f" % (keep.sum(), np.sqrt((e2[keep]**2).mean()), np.median(e2[keep]), e2[keep].max()))
