"""Cropped winter clothes in Jill's original rest pose, units in cm."""
from cut import *
from santa import spline,fleece

# Shorten only the lower plaid panel. The hem moves as a unit in cm.
HEM_RAISE_CM=3.0
swatches=['velvet','cranberry','pine','plush','gold','soot','boots','leather','lining','berry','gloss','cable']
outfit_zones={'__leg':['skirt','sleeve','hood',*swatches],'__arm':['skin','waist'],'__body':['top']}
def outfit_uv(z,x,y,d,shade):
    if z=='skirt':return .5+x/48,.024+(110-y)*.012
    if z=='hood':return .125+x/112,.7155+(y-137.8)/236
    if z=='velvet':return .375+.057*np.sin(x*.14),.88+.055+.022*np.sin(y*.7)
    k=swatches.index(z)
    u=.5+.42*np.sin(x*.074+d*.036+.22)
    v=.5+.425*np.sin(y*.096-d*.067)
    if z=='plush':
        u=.50+.42*np.sin(x*.078+d*.086)
        v=.50+.40*np.sin(y*.28+d*.06)
    if z in ('gold','gloss','berry'):
        u=.5+.38*np.cos(3.3*y-.22*x+.54*d)
        v=.50+.39*np.sin(2.49*x+1.9*y+.67*d)
    return (k%4+u)*.25, .66+(k//4+v)*.111

def drape(g,v,f,zone):
    # Round out the sweatshirt over the fitted base, ease it at the band.
    top=np.unique(f[zone=='top'])
    for i in top:
        x,y,z=v[i];a=abs(x)
        if i in g.collar:continue
        t=smooth((y-121.92)/2.45)*smooth((145.2-y)/6.1)
        crease=.17*sin(y*2+.77*x+.21*z)*exp(-((y-125.6)/2.1)**2)
        ease=.74+.5*exp(-((y-125.6)/2.1)**2)+crease
        v[i,0]+=x/12*t*ease
        v[i,2]+=(z+1.8)*.086*t*ease
        forward=smooth((z-1)/4.4)
        fill=2.*exp(-((y-125.74)/2.55)**2)+.46*exp(-((y-129.7)/4.3)**2)
        v[i,2]+=forward*t*(fill+.69*exp(-(a/3.65)**2-((y-130.7)/5)**2))
        # Relax the knit over the front and smooth its turn towards the waist.
        if z>1. and 122.1<y<140.5:
            center=np.interp(y,[122,123,124.6,125.7,127,128,129.8,131,133,135,137,139,140.5],
                             [7.7,9.2,11.11,12.32,13.17,13.51,13.57,13.28,12.24,10.42,8.08,5.37,3.89])
            curve=center-.016*a*a-.00018*a**4
            v[i,2]+=(curve-v[i,2])*(.76*smooth((11.1-a)/5.25)*smooth((y-122.1)/3.3)*smooth((140.5-y)/3.73))
    # Subtle paired muscle relief fading towards both the waist and hips.
    for i in np.unique(f[zone=='waist']):
        x,y,z=v[i];a=abs(x)
        if z<.2:continue
        win=smooth((y-108.1)/2.7)*smooth((121.92-y)/1.48)*smooth(z/3)
        d=.19*exp(-((a-2.43)/1.94)**2)
        d-=.09*exp(-(a/.86)**2)+.13*exp(-((a-5.79+.075*(y-116))/1.12)**2)
        d+=.074*exp(-((a-7.68)/1.41)**2)
        d-=(.073*exp(-((y-117.54-.16*a)/.69)**2)+.05*exp(-((y-113.85+.10*a)/.75)**2))*exp(-((a-2)/2.9)**2)
        d-=.28*exp(-(x/.63)**2-((y-111.57)/.67)**2)
        v[i,2]+=win*d

class Winter(Pattern):
    def __init__(self,m):
        super().__init__(m)
        self.zone=['velvet' if z=='shorts' else z for z in self.zone]
        self.original_end=len(self.p)
        # Recess the covered seat of the undershorts below the swinging skirt.
        for i in np.unique(np.array(self.faces)[np.array(self.zone)=='velvet']):
            x,y,z=self.p[i]
            self.p[i][2]+=.98*smooth((-z-6.6)/4)*smooth((y-91)/5)*smooth((104.4-y)/4.7)
        self.sections=[(0,'Base')]
        for name,fn in [('Hoodie hem',self.hem),('Hood and ties',self.hood),('Navel ring',self.jewel),('Tartan skirt and belt',self.skirt)]:
            self.sections.append((len(self.p),name))
            fn()
        for s in (-1,1):
            self.sections.append((len(self.p),'Boot L' if s==1 else 'Boot R'))
            self.boot(s)

    def link(self,r,t,zone,flip=False,loop=True):
        if zone=='waist':
            prev=r
            for part in [.25,.5,.75]:
                row=[]
                for a,b in zip(r,t):
                    v=self.p[a]*(1-part)+self.p[b]*part
                    row.append(self.point(v,self.core(*v),self.shade[a]*(1-part)+self.shade[b]*part))
                super().link(prev,row,zone,flip,loop);prev=row
            r=prev
        super().link(r,t,zone,flip,loop)
    def shoulder(self,s):
        start=len(self.zone)
        super().shoulder(s)
        sleeve=set()
        for j in range(start,len(self.zone)):
            if self.zone[j]=='top':continue
            tri=self.faces[j];x=sum(abs(self.p[k][0]) for k in tri)/3
            if x<56.6:
                self.zone[j]='sleeve';sleeve.update(tri)
            elif x<60.2:self.zone[j]='pine'
            else:self.zone[j]='soot'
        for i in sleeve:
            x,y,z=self.p[i];a=abs(x)
            cy=141.25;cz=-4.1
            unfold=smooth((a-10.)/9)
            angle=np.arctan2(y-cy,z-cz)
            fold=.22*cos(.96*a+1.6*sin(angle+.16*a))+.115*sin(2.15*a-2*sin(angle+.9))
            gathering=1+.22*cos(6*angle+a*.12)+.095*sin(9*angle+.34*a)
            loft=1.17+.59*exp(-((a-47)/8)**2)+.52*exp(-((a-52)/2.4)**2)
            extra=unfold*((loft+fold)*gathering*(1-smooth((a-51.4)/4.2))+.38*smooth((a-51.4)/3.4))
            self.p[i][1]+=extra*sin(angle)
            self.p[i][2]+=extra*cos(angle)
    def leg(self,s):
        start=len(self.zone)
        super().leg(s)
        links=self.faces[start:];zones=self.zone[start:]
        del self.faces[start:];del self.zone[start:]
        for face,zone in zip(links,zones):
            if min(self.p[k][1] for k in face)<33:continue
            self.faces.append(face);self.zone.append('velvet' if zone=='shorts' else zone)
    def sandal(self,s):pass

    def row(self,n,fn,w):
        out=[]
        for j in range(n):
            t=TAU*j/n
            p=fn(t)
            out.append(self.point(p,w(*p) if callable(w) else w))
        return out
    def cap(self,row,p,w,z,reverse):
        centre=self.point(p,w(*p) if callable(w) else w)
        for j,i in enumerate(row):self.tri(i,row[(j+1)%len(row)],centre,z,reverse)
    def ball(self,center,radius,w,z,n=12,h=7):
        p=np.array(center);r=np.array(radius)
        old=None
        for k in range(1,h):
            b=pi*(k/h-.5)
            def pos(t):
                fold=1+.071*fleece(t,b)*cos(b) if z=='plush' else 1
                return p+r*np.array([sin(t)*cos(b),sin(b),cos(t)*cos(b)])*fold
            row=self.row(n,pos,w)
            if k==1:self.cap(row,p-r*[0,1,0],w,z,True)
            else:self.link(old,row,z)
            old=row
        self.cap(old,p+r*[0,1,0],w,z,False)

    def tube(self,path,radius,w,z,n=8,loop=False):
        path=np.asarray(path,dtype=float);rows=[]
        def norm(v):return v/max(1e-12,np.linalg.norm(v))
        for i,p in enumerate(path):
            a=path[(i-1)%len(path)] if i or loop else p
            b=path[(i+1)%len(path)] if loop or i+1<len(path) else p
            axis=norm(b-a)
            if not i:
                u=np.eye(3)[np.argmin(abs(axis))]
            u=norm(u-axis*np.dot(u,axis))
            v=np.cross(u,axis)
            if loop:
                # Rings here are planar (XY) or wrap the body (XZ).
                u=np.array([0.,0.,1.]) if np.ptp(path[:,2])<.001 else np.array([0.,1.,0.])
                u=norm(u-axis*np.dot(u,axis));v=np.cross(u,axis)
            r=radius(i) if callable(radius) else radius
            row=self.row(n,lambda t:p+r*(sin(t)*u+cos(t)*v),w)
            if rows:self.link(rows[-1],row,z)
            rows.append(row)
        if loop:self.link(rows[-1],rows[0],z)
        else:
            self.cap(rows[0],path[0],w,z,True)
            self.cap(rows[-1],path[-1],w,z,False)
    def cord(self,coords,r,w,z='cable',steps=18,n=8):
        ctrl=np.array(coords,float)
        self.tube([spline(ctrl,i/steps) for i in range(steps+1)],r,w,z,n)
    def clasp(self,c,rx,ry,w,wire):
        x,y,d=c
        path=[]
        for j in range(32):
            a=j*TAU/32
            def square(k):return np.sign(k)*abs(k)**.45
            path.append([x+rx*square(sin(a)),y+ry*square(cos(a)),d])
        self.tube(path,wire,w,'gold',8,True)
        self.tube([[x-rx,y,d],[x+.22*rx,y,d+.04]],wire*.62,w,'gold')
        self.ball([x+.22*rx,y,d+.046],wire*.92,w,'gloss',8,5)

    def hem(self):
        w={2:1.}
        old=None
        for y,rx,rz,z in [(122.36,10.44,7.79,'pine'),(121.68,10.92,8.15,'pine'),(121.53,11.34,8.57,'pine'),
                           (121.83,11.48,8.68,'pine'),(122.13,11.51,8.7,'pine'),(122.36,11.52,8.71,'gold'),
                           (122.66,11.54,8.76,'pine'),(123.14,11.56,8.82,'cable'),(123.48,11.58,8.93,'pine'),
                           (123.84,11.61,9.14,'pine'),(124.13,11.46,9.23,'pine'),(124.38,11.17,9.11,'velvet')]:
            r=self.row(64,lambda t:[rx*sin(t),y+.28*sin(t)**2,-.36+rz*cos(t)+max(cos(t),0)**3*.39*(y-121.55)],w)
            if old:self.link(old,r,z)
            old=r

    def jewel(self):
        # A polished small gold hoop, garnet drop and two points of reflected light.
        def w(x,y,z):return self.core(x,y,z)
        self.tube([[0,112.10,6.97],[0,112.10,7.65]],.107,w,'gold',10)
        path=[[.615*sin(j*TAU/32),111.44+.67*cos(j*TAU/32),7.74] for j in range(32)]
        self.tube(path,.096,w,'gold',10,True)
        self.ball([0,112.10,7.64],[.215,.225,.27],w,'gold')
        self.ball([-.067,112.19,7.87],.067,w,'gloss',8,5)
        self.ball([0,110.79,7.79],[.342,.34,.29],w,'gold')
        self.ball([0,110.8,7.967],[.237,.24,.191],w,'berry')
        self.ball([-.071,110.90,8.115],.066,w,'gloss',8,5)


    def hood(self):
        w={2:1.}
        # Tapered outer hood pooled between the shoulder blades.
        old=None
        rows=[(128.7,1.8,-11.55,.64),(129.35,4.1,-11.7,1.1),(131,6.57,-11.53,1.77),
              (133.5,8.45,-11.04,2.55),(136.2,9.31,-10.66,2.78),(138.5,10.02,-10.48,2.91),
              (140.75,10.36,-10.53,3.18),(143.2,10.82,-10.32,3.48),(145.44,10.62,-9.9,3.52),
              (146.1,10.16,-9.6,3.44),(146.72,9.29,-9.16,3.17),(146.97,7.87,-9.19,2.62),
              (146.87,6.34,-9.12,2.23),(146.36,4.15,-9.01,1.66),(145.73,2.91,-9.01,1.14)]
        for k,(y,rx,cz,rz) in enumerate(rows):
            def pt(a):
                drift=sin(pi*k/(len(rows)-1))
                fold=.44*sin(1.03*y+1.65*abs(sin(a))+.5)*drift
                slit=(.45*exp(-(sin(a)/.129)**2)+.18*sin(9*a))*drift
                return [rx*sin(a),y+(1.18*sin(a)**2+.3*sin(a))*drift,cz+cos(a)*(rz+fold-slit)+1.23*sin(a)**2]
            r=self.row(56,pt,w)
            if old:self.link(old,r,'lining' if k>=12 else 'pine' if k==11 else 'hood')
            else:self.cap(r,[0,128.31,-11.6],w,'hood',True)
            old=r
        self.cap(r,[0,145.35,-9.05],w,'lining',False)
        # Wide turned-over collar. The front dips below the neck seam.
        def edge(a):
            c=cos(a)
            return np.array([8.13*sin(a),145.44-3.54*c+1.65*sin(a)**2-.95*c*c,-3.91+7.69*c])
        collar=np.array([edge(j*TAU/72) for j in range(72)])
        self.tube(collar,lambda i:1.73+.47*sin(i*TAU/72)**2,w,'pine',14,True)
        trimmed=collar.copy()
        for j,p in enumerate(trimmed):
            a=j*TAU/72
            p+=np.array([.86*sin(a),1.02,.95*cos(a)])
        self.tube(trimmed,lambda i:1.37+.115*sin(i*1.92)+.084*cos(i*2.58),w,'plush',14,True)
        # The inner lip of the hood folds over and drops behind the collar.
        def scoop(x):
            t=x/10.
            return [x,142.53+3.81*t*t,-14.11+4.15*t*t]
        curve=[scoop(x) for x in np.linspace(-10,10,45)]
        self.tube(curve,.73,w,'pine',10)
        self.tube([[x,y+.32,z-.56] for x,y,z in curve],.38,w,'plush',10)
        # Aglets terminate above the knit motif.
        for s in (-1,1):
            x=2.8*s
            self.ball([x,141.16,4.89],[.51,.53,.36],w,'gold')
            self.ball([x,141.15,5.08],[.305,.316,.28],w,'soot')
            end=134.6+.76*s
            def weight(x,y,z):return blend(2,17,.73*smooth((137-y)/4))
            line=[[x,141.15,5.14],[x,140.65,5.97],[2.67*s,139.07,6.97],[2.56*s,137.04,8.61],
                  [2.73*s,135.68+.41*s,10.37-.64*s],[3.05*s,end,11.86-.91*s]]
            self.cord(line,.166,weight,steps=18)
            x,y,z=line[-1]
            self.tube([[x,y+.18,z-.25],[x,y-.39,z+.42]],.26,weight,'gold',10)
            self.ball([x,y-.71,z+.69],.69,weight,'plush',16,10)

    def skirt(self):
        # Two weights per vertex. Share the front and back fold across thighs.
        def wt(x,y,z):
            if y>=103:return blend(18,1,smooth((y-106)/7))
            influence=smooth((100.5-y)/12)
            if abs(x)<5.35 and y<=88.5:return blend(19,23,smooth((x+5.35)/10.7))
            if abs(x)<5.35:influence*=.53+.47*smooth(abs(x)/5.35)
            return blend(18,23 if x>0 else 19,influence)
        self.hem_vertices=[]
        def section(y,rx,front,back,amount=0,inner=0,tuft=0):
            lift=HEM_RAISE_CM*sat((94.-y)/(94.-80.7))
            def profile(t):
                u=sin(t);v=cos(t)
                q=smooth((106-y)/10)
                power=1.-.32*q
                # A rounded rectangular section with pressed folds opening below the yoke.
                xx=u*(.027+.973*u*u)**((power-1)*.5)
                zz=v*(.027+.973*v*v)**((power-1)*.5)
                f=14*t+.08*sin(4*t)+.044*(y-90)
                pl=(.79*cos(f)-.21*cos(2*f)+.17*sin(2*f))*amount
                side=sin(t)**2
                d=.085*tuft*fleece(t,y)+pl-inner
                zc=(front+back)*.5
                h=y-.84*max(v,0)**3*exp(-((y-106)/4.8)**2)
                h+=amount*(.46*cos(f)+.56*side+.19*sin(t*3))+.07*tuft*cos(t*21+y)
                return [xx*(rx+d),h+lift,zc+zz*((front-back)*.5+d*(1-.67*max(-v,0)**2))]
            row=self.row(112,profile,wt)
            if y<=80.7:self.hem_vertices.extend(row)
            return row
        # Knit yoke and inset evergreen belt above the bias-cut plaid.
        top=[(108.03,12.40,7.64,-9.78,0,'pine'),(108.76,12.96,8.02,-10.14,0,'pine'),
             (108.64,13.3,8.38,-10.55,0,'pine'),(108.34,13.41,8.51,-10.66,0,'gold'),
             (107.78,13.58,8.62,-10.78,0,'pine'),(105.34,14.29,8.69,-11.86,0,'pine'),
             (105.13,14.35,8.68,-11.95,0,'gold'),(104.77,14.32,8.59,-11.95,0,'pine'),
             (104.4,14.43,8.21,-11.95,0,'velvet'),(102.5,14.99,8.00,-12.83,.03,'skirt'),
             (100,15.93,7.87,-13.9,.075,'skirt'),(97,16.86,7.92,-14.45,.17,'skirt'),
             (94,17.29,8.4,-14.48,.34,'skirt'),(91,17.86,8.82,-14.4,.56,'skirt'),
             (88,18.47,9.27,-14.3,.8,'skirt'),(85,19.31,9.87,-14.25,1.,'skirt'),
             (82,20.13,10.39,-14.32,1.15,'skirt'),(80.7,20.53,10.66,-14.35,1.23,'skirt'),
             (80.4,20.64,10.76,-14.4,1.24,'gold'),(79.81,20.73,10.85,-14.4,1.24,'pine')]
        rows=[]
        for y,rx,b,d,q,z in top:
            r=section(y,rx,b,d,q)
            if rows:self.link(rows[-1],r,z,True)
            rows.append(r)
        for y,rx,b,d in [(79.65,21.01,11.07,-14.57),(79.19,21.38,11.47,-14.62),
                           (78.58,21.5,11.55,-14.66),(77.91,21.49,11.51,-14.6),
                           (77.46,21.24,11.24,-14.55),(77.34,20.78,10.92,-14.18),(77.61,20.49,10.54,-13.89)]:
            r=section(y,rx,b,d,1.24,tuft=1)
            self.link(rows[-1],r,'plush',True);rows.append(r)
        # Return along the lining so the hem is visible from low cameras.
        for y,rx,b,d,q,z in top[:7:-1]:
            r=section(y,rx,b,d,q,inner=.32)
            self.link(rows[-1],r,'lining',True);rows.append(r)
        self.clasp((0,105.86,8.83),2.97,1.58,wt,.24)
        for s in [-1,1]:
            self.ball([s*4.47,105.87,8.18],[.23,.235,.205],wt,'gold',10,6)


    def boot(self,s):
        shin,ankle,toe=(24,25,26) if s>0 else (20,21,22)
        def wt(x,y,z):
            if y<9.0:return blend(ankle,toe,smooth((z-2)/6.5))
            return blend(shin,ankle,smooth((16.8-y)/8.2))
        # A single lasted boot from the welt and rounded toe to the open lining.
        shapes=[
        (.11,4.89,15.27,-8.24,'soot'),(.42,5.16,15.57,-8.47,'soot'),
        (1.28,5.23,15.69,-8.53,'soot'),(1.48,5.11,15.56,-8.52,'soot'),
        (1.71,5.09,15.52,-8.49,'leather'),(1.89,5.15,15.56,-8.45,'gold'),
        (2.12,5.17,15.56,-8.38,'leather'),(2.35,4.83,15.18,-8.13,'leather'),
        (2.96,4.84,15.11,-8.09,'cranberry'),(3.75,4.8,14.86,-8.03,'boots'),
        (4.48,4.74,14.37,-7.99,'boots'),(5.14,4.58,13.4,-8,'boots'),
        (5.65,4.46,11.92,-8.02,'boots'),(6.21,4.31,9.03,-8.12,'boots'),
        (6.85,4.15,7.48,-8.1,'boots'),(8.32,4.14,5.78,-7.96,'boots'),
        (9.75,4.04,4.26,-7.64,'cranberry'),(10.23,4.13,4.05,-7.62,'boots'),
        (11.57,4.16,3.15,-7.61,'boots'),(12.44,4.18,3.02,-7.55,'boots'),
        (13.21,4.12,2.93,-7.52,'boots'),(14.25,4.21,2.96,-7.46,'boots'),
        (15.85,4.37,2.81,-7.39,'boots'),(16.9,4.42,2.67,-7.54,'cranberry'),
        (17.64,4.58,2.78,-7.79,'boots'),(18.47,4.53,2.51,-7.8,'boots'),
        (19.45,4.47,2.45,-7.84,'boots'),(21.1,4.58,2.43,-8,'boots'),
        (24.7,4.93,2.45,-8.8,'boots'),(27.9,5.35,2.73,-9.29,'boots'),
        (30.85,5.95,3.21,-9.79,'boots'),(32.11,6.14,3.37,-9.95,'boots'),
        (32.33,6.34,3.55,-10.16,'leather'),(32.65,6.44,3.69,-10.21,'gold'),
        (34.96,6.85,4.11,-10.54,'pine'),(35.19,6.85,4.11,-10.54,'gold'),
        (35.84,6.72,4.03,-10.37,'pine'),(36.19,6.63,3.97,-10.4,'boots'),
        (36.42,6.92,4.20,-10.54,'plush'),(36.72,7.3,4.63,-10.96,'plush'),
        (37.25,7.53,4.91,-11.22,'plush'),(38.13,7.63,4.99,-11.28,'plush'),
        (39.28,7.62,5.01,-11.31,'plush'),(40.48,7.57,4.94,-11.22,'plush'),
        (41.19,7.36,4.73,-10.93,'plush'),(41.54,6.94,4.43,-10.57,'plush'),
        (41.62,6.48,3.99,-10.06,'plush'),(41.37,6.08,3.54,-9.59,'plush'),
        (40.85,5.91,3.12,-9.18,'plush'),(40.35,5.75,2.88,-8.89,'lining'),
        (39.02,5.49,2.47,-8.56,'lining')]
        old=None
        for k,(y,rx,front,back,z) in enumerate(shapes):
            def section(t):
                foot=smooth((10-y)/6.8)
                u=sin(t);v=cos(t)
                # Wider toe bed with a shaped arch and a low stacked heel.
                arch=exp(-((v+.19)/.28)**2)
                width=1+(abs(v)**2*.29-.126*max(0,-v)-.172*arch+.022*v)*foot
                x=8.23*s+rx*u*width-s*.34*foot*v
                d=.5*(front+back+(front-back)*v*(1+.109*foot*u*u))
                h=y+.33*max(0,v)**3*foot+.84*arch*smooth((2.81-y)/2.53)
                if z=='plush':
                    a=.122*fleece(t,y*1.13)+.075*sin(t*12+1.95*y)
                    x+=a*u;d+=a*v
                    h+=.18*sin(3*t+s)+.076*cos(t*16+.8*y)
                if 7<y<31:
                    f=.186*cos(2*y+1.8*sin(t*2)+.7*s)*exp(-((y-16)/5.6)**2)*(1-max(v,0)**3)
                    x+=u*f;d+=v*f
                return (x,h,d)
            row=self.row(48,section,wt)
            if old:self.link(old,row,z)
            else:self.cap(row,[s*8.23,.13,2],wt,'soot',True)
            old=row
        # Twin stitched seams at the rear of the boot shaft.
        for side in [-1,1]:
            path=[[s*8.23+side*.56,y,back+.01] for y,rx,front,back,z in shapes[9:32]]
            self.tube(path,.113,wt,'leather',6)
        self.clasp((s*8.23,33.76,3.97),2.02,1.12,wt,.181)
        # Waxed ivory criss-cross laces and brass eyelets.
        def depth(y):
            return float(np.interp(y,[a[0] for a in shapes[:32]],[a[2] for a in shapes[:32]]))
        eye=[]
        for k,y in enumerate([10.6,13.62,16.74,19.92,23.1,26.24,29.46]):
            offset=1.49+.067*k
            eye.append([])
            for side in [-1,1]:
                x=s*8.23+side*offset
                d=depth(y)-.23
                self.ball([x,y,d],[.419,.397,.33],wt,'gold',10,6)
                self.ball([x,y,d+.25],[.254,.248,.17],wt,'soot',8,5)
                eye[-1].append(np.array([x,y,d+.37]))
        for k in range(len(eye)-1):
            for j in range(2):
                a=eye[k][j];b=eye[k+1][1-j];middle=(a+b)/2
                middle[2]=depth(middle[1])+.285+.30*j
                self.cord([a,middle,b],.146,wt,'cable',6,7)
        self.cord([eye[0][0],[s*8.23,10.38,depth(10.38)+.34],eye[0][1]],.141,wt,'cable',6,7)
