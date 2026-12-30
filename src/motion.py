"""Sample skirt clearance against fitted shorts and legs during a stride in Blender."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from winter import *
from mathutils.bvhtree import BVHTree
g=Winter(Model('pl01'))
pts=np.array(g.p)
faces=np.array(g.faces)
zones=np.array(g.zone)
y=pts[faces,1].mean(1)
outer=(faces.min(1)>=g.original_end)&(y>74)&(y<104)&(zones!='lining')
inner=(faces.max(1)<g.original_end)&(y>57)&(y<106)
leg=faces[inner];cloth=faces[outer]
w=np.array([[m.get(k,0.) for k in (19,23)] for m in g.w])
for front,back in [(0,0),(12,-11),(20,-17),(29,-29),(-28,34),(42,-18),(52,-15)]:
    p=pts.copy()
    for i,deg in enumerate([front,back]):
        a=-deg*pi/180
        r=np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])
        d=pts[:,1:]-[99.63,-1.47]
        p[:,1:]+=w[:,i:i+1]*(d@r-d)
    def bvh(f):
        idx,fi=np.unique(f,return_inverse=True)
        return BVHTree.FromPolygons(p[idx].tolist(),fi.reshape(-1,3).tolist(),all_triangles=True)
    hits=bvh(leg).overlap(bvh(cloth))
    info=''
    if hits:
        hit=pts[cloth[np.unique([j for i,j in hits])]].mean(1)
        info=str(hit.min(0).round(1))+' to '+str(hit.max(0).round(1))
    print('Skirt',front,back,len(hits),info)
