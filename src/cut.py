"""Centimetre-scale sewn panels and sandal construction in the bind pose."""
from model import *
from math import pi,sin,cos,exp,sqrt
TAU=pi*2
def sat(t):return max(0.,min(1.,t))
def smooth(t):
    t=sat(t);return t*t*(3-2*t)
def blend(a,b,t):
    return {a:1-sat(t),b:sat(t)} if a!=b else {a:1.}
def neckline(m):
    # Pin to both variants of the original neck seam, including its asymmetry.
    a=next(x for x in m.meshes if x.mat.endswith('__face') and x.n>1500)
    v,ix=np.unique(a.v,axis=0,return_inverse=True)
    f=ix[a.ind.astype(int).reshape(-1,3)-a.vi]
    e=np.sort(np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
    e,n=np.unique(e,axis=0,return_counts=True)
    e=e[(n==1)&(v[e[:,0],1]<149)]
    start=np.argmin(v[:,1]+abs(v[:,0]))
    neck=[]
    for i in range(36):
        neck.append(v[start])
        candidates=np.where((e==start).any(axis=1))[0]
        j=candidates[-1]
        start=sum(e[j])-start
        e=np.delete(e,j,axis=0)
    assert neck[1][0]>0 and len(e)==0
    return np.array(neck)
# Base blend used by the full rounded fit. Keep its topology and cup curvature.
CHEST_INCREASE_CM=3.6
# Depth adjustment relative to the saved RoundedFit package, in model cm.
PROFILE_REDUCTION_CM=1.5
def refine_panel(g,points,faces,zones):
    # Split only front panel edges, sharing the inserted points across triangles.
    # The other meshes and their seam positions must remain unchanged.
    vertices=list(points)
    shared={}
    inside=np.zeros(len(points),bool)
    inside[faces[zones=='top']]=True
    inside[faces[zones!='top']]=False
    inside&=(points[:,1]>=124.45)&(points[:,1]<139)&(points[:,2]>1.5)
    def middle(a,b):
        if not (inside[a] and inside[b]):return None
        key=(min(a,b),max(a,b))
        if key in shared:return shared[key]
        wa,wb=g.w[a],g.w[b]
        w={j:.5*(wa.get(j,0)+wb.get(j,0)) for j in wa.keys()|wb.keys()}
        if len(w)>2:return None
        n=len(vertices)
        vertices.append(.5*(points[a]+points[b]))
        g.w.append(w);g.shade.append(.5*(g.shade[a]+g.shade[b]))
        shared[key]=n
        return n
    result=[];materials=[]
    for tri,zone in zip(faces,zones):
        a,b,c=tri
        x,y,z=middle(a,b),middle(b,c),middle(c,a)
        total=sum(k is not None for k in (x,y,z))
        if total==0:parts=[tri]
        elif total==3:parts=[(a,x,z),(x,b,y),(z,y,c),(x,y,z)]
        else:
            while x is None or (total==2 and y is None):
                a,b,c=b,c,a
                x,y,z=y,z,x
            if total==1:parts=[(a,x,c),(x,b,c)]
            else:parts=[(a,x,c),(x,y,c),(x,b,y)]
        result.extend(parts);materials.extend([zone]*len(parts))
    return np.array(vertices),np.array(result),np.array(materials)

# Front contour in the existing bind pose, as height, depth and tangent.
# The lower arc rolls gently under the front. The crown keeps its old depth.
PROFILE=[(124.55,8.10,.19),(125.05,8.52,1.66),(126.1,10.91,1.915),
         (127.45,13.09,.995),(128.8,13.95,.31),(129.81,14.094,0.),
         (131.1,13.97,-.218),(132.8,13.15,-.79),(134.65,10.78,-1.46),
         (136.2,8.40,-1.48),(138,5.95,-1.13),(140.5,3.62,-.84)]
def profile(y):
    for (h0,z0,s0),(h1,z1,s1) in zip(PROFILE,PROFILE[1:]):
        if y<=h1:
            h=h1-h0;t=sat((y-h0)/h)
            return z0+(z1-z0)*smooth(t)+h*t*(1-t)*((1-t)*s0-t*s1)
    return PROFILE[-1][1]

def fit_top(positions,faces,zones):
    # Shape only the interior of the front panel. Keep all joints, the
    # armholes, neckline, underband and the rest of the suit fixed.
    mask=np.zeros(len(positions),dtype=bool)
    mask[faces[zones=='top']]=True
    mask[faces[zones!='top']]=False
    for i in np.flatnonzero(mask):
        x,y,z=positions[i]
        if not (124.55<y<140.5 and z>0):continue
        a=abs(x)
        height=smooth((y-124.55)/4.85)*smooth((140.5-y)/9.95)
        height*=1-.022*((y-129.83)/2.85)**2
        forward=smooth((z-.4)/5.4)
        side=smooth((12.6-a)/5.4)
        fullness=.636+.364*exp(-((a-5.25)/4.35)**2)
        gain=CHEST_INCREASE_CM*height
        positions[i,2]+=gain*forward*side*fullness
        positions[i,0]+=gain*.245*np.sign(x)*smooth(a/9.8)*smooth((z+1)/4.8)*smooth((13.2-a)/2.8)*smooth((136.3-y)/4.2)
        # A smooth arc across each half of the panel tapers into the fabric
        # between the cups. Blend through the existing cut at both armholes.
        width=abs(positions[i,0])
        t=smooth((y-124.55)/1.95)*smooth((137.85-y)/4.35)
        center=3.35+1.29*t
        distance=sqrt(width*width+1.25**2)-sqrt(center*center+1.25**2)
        drop=distance**2/(2*(4.18 if distance<0 else 4.0))
        drop+=.0016*max(distance,0)**4
        shoulder=smooth((y-124.85)/1.2)*smooth((137.65-y)/3.85)
        lateral=smooth((11.25-width)/3.85)*smooth((z-1.1)/2.25)
        panel=profile(y)-drop
        # Let fabric tension bridge the centre rather than flattening the sides.
        panel-=(.78*exp(-((width-8.55)/2.42)**2)+.21*exp(-(width/2.65)**2))*smooth((y-124.8)/2.6)*smooth((136.8-y)/3.45)
        panel-=.33*exp(-((width-7.4)/3.18)**2-((y-126.14)/1.72)**2)
        positions[i,2]+=(panel-positions[i,2])*lateral*shoulder*min(1,CHEST_INCREASE_CM/3.6)
        # Ease the reduction into the fixed straps, underband and side seams.
        # Only forward depth changes, leaving the panel layout and rig intact.
        depth=positions[i,2]
        inset=smooth((depth-6.7)/(14.0-6.7))
        fade=smooth((y-124.55)/1.85)*smooth((138.35-y)/2.9)
        positions[i,2]-=PROFILE_REDUCTION_CM*inset*fade*min(1,CHEST_INCREASE_CM/3.6)
class Pattern:
    def __init__(self,model):
        self.p=[];self.w=[];self.faces=[];self.zone=[];self.shade=[]
        self.model=model
        self.neck=neckline(model)
        self.torso()
        for side in [1,-1]:
            self.shoulder(side)
            self.leg(side)
            self.sandal(side)
    def point(self,p,weights,shade=1.):
        self.p.append(np.array(p,float))
        self.w.append({k:v for k,v in weights.items() if v>1e-5})
        self.shade.append(shade)
        return len(self.p)-1
    def tri(self,a,b,c,zone,flip=False):
        self.faces.append((b,a,c) if flip else (a,b,c));self.zone.append(zone)
    def link(self,r,t,zone,flip=False,loop=True):
        assert len(r)==len(t)
        for j in range(len(r) if loop else len(r)-1):
            i=(j+1)%len(r)
            if (j%2):
                self.tri(r[j],r[i],t[j],zone,flip)
                self.tri(t[j],r[i],t[i],zone,flip)
            else:
                self.tri(r[j],r[i],t[i],zone,flip)
                self.tri(r[j],t[i],t[j],zone,flip)
    def core(self,x,y,z):
        if y<=111:return blend(18,1,smooth((y-106)/7))
        if y<124:return blend(1,2,smooth((y-115)/8))
        if z>3 and y<137:
            return blend(2,17,.78*smooth((z-3)/5)*smooth((137-y)/4)*smooth((y-123)/4))
        return {2:1}
    def torso(self):
        # Hip, waistband, abdomen, underband, bust and armhole. Each ring has
        # separate front and back depths to keep the side silhouette natural.
        rows=[
           (96,15.65,6.5,-13.15,-2.5),(98,15.55,6.8,-13.4,-2.35),
           (100,15.08,7.1,-13.1,-2),(102.5,14.35,7.55,-12.1,-1.7),
           (105,13.72,7.82,-11.04,-1.4),(105.35,13.77,7.87,-11.04,-1.4),
           (107.6,12.91,7.97,-10.23,-1.12),(108,12.67,7.86,-9.95,-1.1),
           (108.18,12.43,7.6,-9.7,-1.1),(109.3,12.04,7.6,-9.16,-.92),
           (111.8,11.37,7.4,-8.45,-.7),(114.25,10.5,7.28,-7.86,-.6),
           (116.8,10.15,7.23,-7.53,-.52),(119.7,10.25,7.46,-7.86,-.48),
           (121.95,10.52,7.52,-8.16,-.6),(122.25,10.8,7.77,-8.43,-.6),
           (122.6,10.9,7.92,-8.55,-.6),(124.55,11.37,8.16,-9.14,-.85),
           (124.95,11.4,8.24,-9.26,-.95),(126.15,11.71,9.19,-9.73,-1.28),
           (128.2,12.32,10.25,-10.35,-1.45),(130.35,12.65,10.59,-10.83,-1.8),
           (132.7,12.66,10.05,-11.15,-2.16),(134.65,12.43,8.84,-11.18,-2.55)]
        # Interpolate the shaped section at smaller height intervals to round
        # the profile in side view without subdividing the neck or armholes.
        if CHEST_INCREASE_CM:
            refined=rows[:18]
            for i in range(18,len(rows)-2):
                a,b=np.array(rows[i]),np.array(rows[i+1])
                prev=np.array(rows[i-1])
                after=np.array(rows[i+2])
                left=(b-prev)*(b[0]-a[0])/(b[0]-prev[0])
                right=(after-a)*(b[0]-a[0])/(after[0]-a[0])
                for t in (0.,1/3,2/3):
                    refined.append(a*(1-smooth(t))+b*smooth(t)+left*t*(1-t)**2-right*t*t*(1-t))
            rows=refined+rows[-2:]
        prev=None
        for i,(h,r,fr,ba,zc) in enumerate(rows):
            ring=[]
            for j in range(48):
                th=TAU*j/48;u=sin(th);v=cos(th)
                x=r*u;y=h
                z=zc+v*((fr-zc) if v>0 else (zc-ba))
                z+=.95*exp(-((h-130)/4.4)**2)*exp(-((abs(x)-5.5)/3.35)**2)*max(0,v)
                z-=.37*exp(-((h-129)/3.6)**2)*exp(-(x/2.4)**2)*max(0,v)
                z-=1.02*exp(-((h-98)/5.8)**2)*exp(-((abs(x)-6)/4.7)**2)*max(0,-v)
                z+=.35*exp(-((h-99)/6)**2)*exp(-(x/2.4)**2)*max(0,-v)
                y-=.98*max(0,v)**3*exp(-((h-106)/4.25)**2)
                y+=.34*u*u*exp(-((h-123)/4)**2)
                ao=1-.14*exp(-((h-108.14)/.84)**2)-.13*exp(-((h-122.2)/1.1)**2)
                ao-=.08*exp(-((h-115.4)/4.4)**2)*u*u
                ring.append(self.point([x,y,z],self.core(x,y,z),ao))
            if prev is None:self.hips=ring
            else:self.link(prev,ring,'shorts' if i<=8 else 'waist' if i<=14 else 'top')
            prev=ring
        self.chest=ring
        self.collar=[self.point(p,{2:1},.84) for p in self.neck]
        self.saddle=[self.point([0,y,z],{18:1},.73) for y,z in [
          (93.9,-11.6),(91.7,-9.35),(90.4,-6.1),(90.1,-3.2),
          (90.4,-.35),(91.6,2.7),(93.5,5.1)]]
    def shoulder(self,s):
        base=[self.chest[j*s%48] for j in range(25)]
        neck=[self.collar[j*s%36] for j in range(19)]
        clav,deltoid,upper,fore,wrist=(11,12,13,14,15) if s>0 else (5,6,7,8,9)
        # Form the neckline and shoulder saddle between the torso and sleeve opening.
        shoulder=[self.point([x*s,y,z],blend(2,clav,w)) for x,y,z,w in [
            (10.06,144.86,-.55,.38),(10.2,145.94,-1.54,.4),(10.3,146.72,-2.9,.42),
            (10.35,147.21,-4.4,.46),(10.24,147.1,-5.92,.42),(10.12,146.46,-7.1,.39),
            (10.01,145.56,-8.29,.37)]]
        self.link(neck[7:14],shoulder,'top',s>0,False)
        front=neck[:8]+[shoulder[0]]
        back=neck[18:12:-1]+[self.point([s*7.75,146,-7.97],blend(2,clav,.1)),
                               self.point([s*8.85,145.83,-8.13],blend(2,clav,.22)),shoulder[-1]]
        edges=[]
        for rear,end in [(False,front),(True,back)]:
            old=base[24:15:-1] if rear else base[:9]; start=old[:]
            edge=[old[-1]]
            for k in range(1,6):
                t=k/5
                if k==5: row=end
                else:
                    row=[]
                    for j,(a,b) in enumerate(zip(start,end)):
                        x,y,z=self.p[a]*(1-t)+self.p[b]*t
                        q=j/8
                        x+=s*sin(pi*t)*(.55*q+.55*q**3)
                        if rear:z-=sin(pi*t)*(.92+.36*q)
                        else:z-=sin(pi*t)*(.53+.14*q)
                        y+=sin(pi*t)*.14
                        row.append(self.point([x,y,z],blend(2,clav,smooth((abs(x)-7)/5)*t*.65)))
                self.link(old,row,'top',(s<0)^rear,False)
                old=row;edge.append(row[-1])
            edges.append(edge)
        prev=base[8:17]+edges[1][1:5]+shoulder[::-1]+edges[0][-2:0:-1]
        assert len(prev)==24
        # Arm sections. The first two are slanted into the deltoid.
        rows=[(12.98,141.15,-3.96,5.73,6.02),(14.68,141.41,-4,5.18,5.55),
            (16.95,141.72,-4.13,4.85,5.07),(19.25,141.54,-4.2,4.53,4.86),
            (22.35,141.33,-4.24,3.96,4.53),(25.8,141.24,-4.23,3.62,4.31),
            (29.4,141.24,-4.22,3.61,4.05),(33.4,141.25,-4.13,3.26,3.62),
            (35.6,141.22,-4,3.26,3.72),(37.35,141.22,-4.14,3.5,3.69),
            (39.05,141.32,-4.22,3.75,3.62),(41.4,141.29,-4.28,3.88,3.79),
            (43.65,141.26,-4.31,3.65,3.61),(47.1,141.27,-4.18,3.21,3.22),
            (51.13,141.28,-4.09,2.6,2.73),(55.5,141.34,-4.04,2.21,2.33),
            (56.1,141.34,-4.04,2.44,2.6),(56.65,141.34,-4.04,2.53,2.7),
            (57.05,141.34,-4.04,2.54,2.7),(60.18,141.28,-4.01,2.64,2.87),
            (61.8,141.26,-3.99,2.43,2.68),(62.35,141.22,-4,1.64,1.71)]
        for k,(xx,cy,cz,ry,rz) in enumerate(rows):
            r=[]
            for j in range(24):
                th=(j-4)*TAU/24
                v=-cos(th);u=-sin(th)
                # Match the polar angle along the lip of the armhole.
                if k<3:
                    # interpolate from a quarter arc below to a wider upper arc
                    ang0=pi*(j-4)/8 if j<=8 else pi/2+pi*(j-8)/16
                    ang0=ang0*(1-k/3)+th*(k/3)
                    v=-cos(ang0);u=-sin(ang0)
                x=xx-max(0,-v)*(.18 if k==0 else .1 if k==1 else 0)
                y=cy+v*ry
                z=cz+u*rz
                if k==0:
                    w=blend(clav,deltoid,.52) if v>-.25 else blend(2,upper,.38)
                elif k==1:w=blend(deltoid,upper,.55)
                elif x<55:w=blend(upper,fore,smooth((x-33)/8.6))
                else:w=blend(fore,wrist,smooth((x-57)/4.5))
                ao=1-.09*max(0,-v)**2-.08*exp(-((x-37)/2.4)**2)*max(0,u)-.15*exp(-((x-55.5)/1.3)**2)
                r.append(self.point([x*s,y,z],w,ao))
            mat='skin' if k<16 else 'aqua' if k==17 else 'ice' if k==18 else 'rubber'
            self.link(prev,r,mat,s<0)
            prev=r
        center=self.point([s*62.35,141.23,-4],{wrist:1})
        for j in range(24):self.tri(prev[j],prev[(j+1)%24],center,'rubber',s<0)

    def leg(self,s):
        prev=[self.hips[j*s%48] for j in range(25)]+self.saddle
        thigh,shin,ankle,toe=(23,24,25,26) if s>0 else (19,20,21,22)
        rows=[
            (92.55,8.24,8.01,-2.8,9.18),(89.9,8.27,7.96,-2.47,9.02),
            (87.55,8.25,7.84,-2.2,8.89),(86.32,8.25,7.79,-2.17,8.81),
            (86.05,8.25,7.59,-2.17,8.61),(85.3,8.23,7.51,-2.14,8.55),
            (82,8.11,7.34,-1.88,8.24),(78,8.01,7.11,-1.63,7.86),
            (72,7.76,6.75,-1.42,7.12),(67,7.51,6.04,-1.44,6.58),
            (62,7.26,5.48,-1.54,5.98),(58,7.26,5.14,-1.58,5.37),
            (56.35,7.36,5.08,-1.48,5.35),(54.8,7.49,5.04,-1.41,5.38),
            (53.12,7.63,4.94,-1.42,5.23),(51.4,7.76,4.86,-1.65,5.06),
            (48.7,7.96,4.81,-2.04,5.34),(44.7,8.19,5.19,-2.61,5.81),
            (41,8.38,5.36,-2.96,5.98),(37.35,8.58,5.32,-3.13,5.82),
            (33.12,8.74,4.98,-3.34,5.44),(29,8.84,4.33,-3.35,4.93),
            (24,8.76,3.51,-3.27,4.25),(20.4,8.62,3.03,-3.1,3.79),
            (16.95,8.46,2.81,-2.93,3.49),(14.3,8.33,2.86,-2.63,3.61),
            (12.48,8.27,3.13,-2.45,3.82),(11.1,8.26,3.02,-2.32,4.05),
            (9.88,8.25,2.91,-2.29,4.11),(8.5,8.25,2.98,-2.13,4.19),
            (7,8.26,3.03,-1.96,4.44),(5.6,8.27,2.97,-1.86,4.43),
            (3.54,8.28,2.81,-1.9,4.08)]
        for k,(yy,cx,rx,cz,rz) in enumerate(rows):
            row=[]
            for j in range(32):
                th=(j-4)*TAU/32;u=sin(th);v=cos(th)
                x=cx+rx*u;y=yy;z=cz+rz*v
                if k<6:
                    y+=(1.6*max(0,u)**2-.46*max(0,-u)**2)*min(1,(k+1)/3)*min(1,(6-k)/2)
                if k==0:
                    p=self.p[prev[j]]
                    x=.59*x+.41*abs(p[0])
                    z=.64*z+.36*p[2]
                    y-=3.15*max(0,-u)**3
                if k==1:y-=1.72*max(0,-u)**3
                if k==2:y-=.46*max(0,-u)**3
                z+=.57*exp(-((yy-55.4)/2.3)**2)*max(0,v)**6
                if yy<14:
                    z+=max(0,v)**2*1.36*exp(-((yy-6)/2.8)**2)
                if yy>70:w=blend(18,thigh,smooth((99.8-yy)/13))
                elif yy>26:w=blend(thigh,shin,smooth((61.-yy-.84*v)/12.1))
                else:w=blend(shin,ankle,smooth((16.8-yy)/8.2))
                ao=1-.075*exp(-((yy-53)/2.2)**2)-.19*exp(-((yy-86)/1.25)**2)-.12*max(0,-u)**3*smooth((yy-58)/25)
                ao-=.11*exp(-((yy-11.8)/2.15)**2)+.12*exp(-((yy-41)/6)**2)*max(0,-v)**3
                row.append(self.point([x*s,y,z],w,ao))
            self.link(prev,row,'shorts' if k<=4 else 'skin',s>0)
            prev=row
    def sandal(self,s):
        # Thin contoured rubber outsole with an inset stripe, moulded footbed,
        # individual toe tips, two vamp straps and a separate ankle band.
        ankle,toe=(25,26) if s>0 else (21,22)
        def wt(z): return blend(ankle,toe,smooth((z-1.9)/6.55))
        def cap(row,pt,zone,flip):
            a=self.point(pt,wt(pt[2]))
            for j in range(len(row)): self.tri(row[j],row[(j+1)%len(row)],a,zone,flip)
        outline=[(7.34,15.68),(5.76,15.34),(4.51,14.35),(3.93,12.56),(3.82,9.6),
                 (3.94,7.33),(4.34,5.03),(4.85,2.14),(4.92,-.54),(4.76,-3.41),
                 (4.87,-5.99),(5.54,-7.4),(6.82,-8.2),(8.36,-8.37),(9.91,-8.12),
                 (11.15,-7.35),(11.94,-5.99),(12.17,-3.65),(12.06,-1.2),(12.36,1.49),
                 (12.97,4.86),(13.34,7.69),(13.48,10.08),(13.15,11.87),
                 (12.25,13.18),(10.96,14.3),(9.29,15.09)]
        outline=outline[::-1]
        prev=None
        for h,scale,zone in [(.04,.93,'rubber'),(.27,1,'rubber'),(1.24,1,'rubber'),
                         (1.48,1,'aqua'),(1.83,.996,'ink'),(2.02,.957,'ink'),(2.08,.85,'footbed')]:
            row=[]
            for x,z in outline:
                y=h+.55*smooth((z-9.7)/5.8)+.2*smooth((-z-5.6)/2.7)
                row.append(self.point([s*(8.32+(x-8.32)*scale),y,3+(z-3)*scale],wt(z)))
            if prev is None: cap(row,[s*8.3,.04,3],'rubber',s>0)
            else:self.link(prev,row,zone,s<0)
            prev=row
        cap(row,[s*8.3,2.04,3],'footbed',s<0)
        # Form the instep and heel in cross sections oriented along the foot.
        prev=None
        for z,cx,rx,top,bot in [(-7.27,8.31,.98,4.78,3.14),(-6.64,8.31,2.07,6.82,2.16),
             (-5.3,8.31,2.84,8.49,1.92),(-3.19,8.26,3.08,10.12,1.8),
             (-.45,8.24,2.95,10.81,1.98),(1.35,8.25,3.08,9.13,2.1),
             (3.23,8.33,3.52,7.89,2.1),(5.65,8.52,4.03,6.69,1.83),
             (7.77,8.54,4.52,5.79,1.74),(9.28,8.48,4.47,5.29,1.87),
             (10.61,8.11,3.73,4.56,2.04),(11.21,7.85,2.88,4.07,2.41)]:
            row=[]
            for i in range(24):
                t=i*TAU/24;u=sin(t);v=cos(t)
                x=cx+rx*u;y=(top+bot)/2+(top-bot)/2*v
                row.append(self.point([x*s,y,z],wt(z),.94-.13*exp(-((z-7.9)/2.4)**2)))
            if not prev:cap(row,[s*cx,4,-7.54],'skin',s<0)
            else:self.link(prev,row,'skin',s>0)
            prev=row
        cap(prev,[s*7.84,3.24,11.27],'skin',s>0)
        for x,rx,z0,z1,ry in [(5.64,1.14,9.04,14.78,1.23),(7.68,.93,9.73,14.62,1.04),
                         (9.37,.84,9.39,13.98,.98),(10.9,.78,9.07,13.21,.92),(12.15,.64,8.69,12.07,.81)]:
            prev=None
            for i in range(9):
                a=-1.36+i*2.8/8;z=(z0+z1)/2+sin(a)*(z1-z0)/2
                cy=2.15+ry+.24*smooth((z-10)/4)
                row=[]
                for j in range(12):
                    t=TAU*j/12;u=sin(t);v=cos(t)
                    row.append(self.point([s*(x+rx*cos(a)*u),cy+ry*cos(a)*v,z],wt(z),.93-.11*abs(u)))
                if prev:self.link(prev,row,'skin',s>0)
                prev=row
            cap(row,[s*x,cy,z1],'skin',s>0)
        for center,width in [(8.55,3.02),(3.23,2.48)]:
            prev=None
            for off,zone in [(-.50,'ink'),(-.44,'ink'),(-.37,'ice'),(-.24,'aqua'),(.31,'sea'),(.41,'aqua'),(.50,'ink')]:
                row=[]
                for j in range(21):
                    t=(j-10)*pi/18
                    z=center+off*width+sin(t)*(.62 if center<5 else -.65)
                    rx=np.interp(z,[0,3,6,9,11],[3.94,4.14,4.71,4.99,4.78])
                    top=np.interp(z,[0,1.35,3.23,5.65,7.77,9.28,10.61,11.21],[11.3,9.58,8.4,7.15,6.32,5.79,5.2,5.03])
                    rx+=.24 if center>5 else .13
                    top+=.27 if center>5 else .35+.60*smooth((3.22-z)/1.45)
                    x=8.44+rx*sin(t)
                    y=2.12+(top-2.12)*cos(t)**.8 if cos(t)>0 else 1.68
                    row.append(self.point([x*s,y,z],wt(z)))
                if prev:self.link(prev,row,zone,s>0,False)
                prev=row
        # Side braces join the footbed to the ankle strap.
        for side in (-1,1):
            last=None
            for y,width,dz in [(1.63,3.37,-3.61),(2.39,3.48,-3.6),(4.94,3.44,-3.26),
                               (7.97,3.32,-2.95),(10.93,3.29,-2.67),(12.19,3.34,-2.27)]:
                row=[]
                for q in range(12):
                    t=q*TAU/12
                    x=s*(8.27+side*width+sin(t)*.32)
                    z=dz+1.27*cos(t)
                    row.append(self.point([x,y,z],blend(ankle-1,ankle,smooth((16.8-y)/8.2))))
                if last:self.link(last,row,'sea' if y>4 else 'ink',s<0)
                last=row
        prev=None
        for h,rx,rz,zone in [(10.51,3.26,4.43,'ink'),(10.83,3.51,4.65,'ink'),
                       (11.34,3.54,4.62,'sea'),(11.59,3.54,4.59,'ice'),
                       (12.73,3.53,4.46,'sea'),(13.02,3.37,4.24,'aqua'),(13.04,2.89,3.35,'ink')]:
            row=[]
            for j in range(24):
                t=TAU*j/24;z=-2.22+rz*cos(t)
                row.append(self.point([s*(8.24+rx*sin(t)),h,z],blend(ankle-1,ankle,smooth((16.8-h)/8.2))))
            if prev:self.link(prev,row,zone,s<0)
            prev=row
