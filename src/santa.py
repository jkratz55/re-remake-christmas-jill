"""Head-bone Santa cap for both Jill rigs. Units are game centimetres."""
from model import *
from math import sin,cos,pi,exp,sqrt,ceil
from struct import pack_into
TAU=pi*2

def normalized(v):
    return v/np.maximum(1.e-9,np.linalg.norm(v,axis=1,keepdims=True))

def spline(rows,t):
    h=t*(len(rows)-1); i=min(int(h),len(rows)-2);u=h-i
    a,b,c,d=rows[max(i-1,0)],rows[i],rows[i+1],rows[min(i+2,len(rows)-1)]
    return b+u*.5*(c-a+u*(2*a-5*b+4*c-d+u*(3*(b-c)+d-a)))

def fleece(a,b):
    return .48*sin(17*a+3*sin(7*b))+.30*cos(27*a-9*b)+.23*sin(39*a+5*b)+.18*cos(13*a+13*b)

def hat_geometry():
    p=[];uv=[];tri=[];seams=[]
    # Each row describes the outer and inner edges of a soft fold in the
    # cloth, followed by the centre and radius along the front-to-back axis.
    sections=np.array([
        [ 8.08,165.20, -8.21,165.20,-1.58,9.65],
        [ 8.12,167.43, -8.36,167.12,-1.58,9.82],
        [ 8.21,169.30, -8.45,169.13,-1.64,9.48],
        [ 7.52,171.75, -8.10,171.22,-1.73,8.91],
        [ 6.16,174.62, -7.99,172.97,-1.92,8.08],
        [ 4.50,177.68, -8.04,174.12,-2.22,7.13],
        [ 1.90,180.42, -8.22,174.83,-2.56,6.03],
        [-1.60,182.49, -8.57,175.22,-2.96,5.04],
        [-5.81,183.08, -9.15,175.20,-3.42,4.27],
        [-9.75,181.87, -9.59,174.68,-3.76,3.57],
        [-12.35,179.00,-9.78,173.65,-4.11,2.99],
        [-13.65,175.66,-9.97,172.34,-4.43,2.42],
        [-13.92,172.66,-10.54,170.89,-4.68,1.91],
        [-13.61,169.90,-11.47,169.00,-4.81,1.30],
        [-12.99,167.53,-12.05,167.28,-4.91,.67]],float)
    def felt(t,a):
        xo,yo,xi,yi,zc,rz=spline(sections,t)
        # Fine gathered creases start behind the cuff and soften towards the tip.
        phase=a+.09*sin(8*t+2*a)-.29*t
        pleat=.038*sin(7*phase+1.5*t)+.019*cos(12*phase-.4)+.011*sin(19*phase+4*t)
        gather=exp(-((t-.18)/.157)**2)
        fold=.028*sin(44*t+2.6*cos(a+.4))*gather+.022*sin(19*t+3*a)*sin(pi*t)
        r=1+pleat*(.17+.83*gather)+fold
        u=sin(a)*r
        x=(xo+xi)*.5+(xo-xi)*.5*u
        y=(yo+yi)*.5+(yo-yi)*.5*u+.34*cos(a)*exp(-((t-.05)/.15)**2)
        z=zc+rz*cos(a)*r
        return x,y,z
    def brim(t,a):
        # Rounded fleece band with a soft edge, tipped slightly over the hair.
        b=TAU*t-pi*.5
        r=cos(b)
        q=fleece(a,b)
        drift=.13*sin(3*a+.15)+.07*cos(7*a)
        y=165.89+.40*sin(a)+.57*cos(a)+drift+2.32*sin(b)+.109*q
        width=1.15*r+.10*q+.07*sin(9*a)
        return ((8.42+width)*sin(a)-.11,y,-1.53+(10.22+width)*cos(a))
    pomcenter=np.array([-12.51,165.56,-4.94])
    def pom(t,a):
        b=(t-.5)*pi*.963
        r=3.01+.17*fleece(a,b)*cos(b)+.094*sin(9*b+sin(11*a)*cos(b))+.065*cos(8*a+2*b)*cos(b)
        return pomcenter+r*np.array([sin(a)*cos(b),sin(b)*1.05,cos(a)*cos(b)])
    def surface(fn,steps,rings,u0,u1,v0,v1,loop=False,caps=()):
        rows=[]
        for i in range(rings+1):
            t=i/rings
            row=[]
            for j in range(steps+1):
                a=TAU*(j/steps-.5)
                row.append(len(p));p.append(fn(t,a))
                uv.append((u0+(u1-u0)*j/steps,v0+(v1-v0)*t))
            seams.append((row[0],row[-1]))
            if rows:
                old=rows[-1]
                for j in range(steps):
                    a,b,c,d=old[j],old[j+1],row[j+1],row[j]
                    if (i+j)%2:tri.extend([(a,b,c),(a,c,d)])
                    else:tri.extend([(a,b,d),(b,c,d)])
            rows.append(row)
        if loop:seams.extend(zip(rows[0],rows[-1]))
        for first,center in caps:
            idx=len(p);p.append(center);uv.append(((u0+u1)*.5,v0 if first else v1))
            side=rows[0 if first else -1]
            for j in range(steps):
                a,b=side[j:j+2]
                tri.append((b,a,idx) if first else (a,b,idx))
    surface(felt,64,42,.014,.986,.031,.573,
            caps=[(True,(0,165.28,-1.58)),(False,(-12.52,167.07,-4.91))])
    surface(brim,112,22,.018,.982,.645,.975,loop=True)
    surface(pom,72,34,.30,.69,.665,.962,
            caps=[(True,pomcenter-[0,3.15,0]),(False,pomcenter+[0,3.15,0])])
    return np.array(p),np.array(uv),np.array(tri),seams

def cap_mesh(m,make_bounds):
    a=next(q for q in m.meshes if q.mat.endswith('__cap'))
    assert a.vf==0xa8fab018 and a.stride==20
    bone=int(a.vert[0,6:8].copy().view('<u2')[0])
    assert bone==4 and np.all(a.vert[:,6:8].copy().view('<u2')==bone)
    p,uv,f,seams=hat_geometry()
    faces=p[f]
    fn=normalized(np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0]))
    n=np.zeros_like(p);t=np.zeros_like(p)
    delta=uv[f[:,1:]]-uv[f[:,:1]]
    du=normalized(((faces[:,1]-faces[:,0])*delta[:,1,1:]-(faces[:,2]-faces[:,0])*delta[:,0,1:])*np.sign(np.linalg.det(delta))[:,None])
    for i in range(3):
        np.add.at(n,f[:,i],fn)
        np.add.at(t,f[:,i],du)
    for i,j in seams:
        n[i]=n[j]=n[i]+n[j]
        t[i]=t[j]=t[i]+t[j]
    n=normalized(n)
    t-=n*np.sum(n*t,axis=1,keepdims=True)
    bad=np.linalg.norm(t,axis=1)<1e-6
    t[bad]=np.cross(n[bad],np.eye(3)[np.argmin(abs(n[bad]),axis=1)])
    t=normalized(t)
    data=np.zeros((len(p),20),'u1')
    data[:,:6]=np.rint((p-m.lo)/(m.hi.max()-m.lo.min())*32767).astype('<i2').view('u1')
    data[:,6]=bone
    data[:,8:11]=np.rint(127*(1+n));data[:,11]=254
    data[:,12:15]=np.rint(127*(1+t));data[:,15]=0
    data[:,16:20]=uv.astype('<f2').view('u1')
    return a.i,(data,f.ravel(),make_bounds(m,p,np.full((len(p),1),bone,dtype=int)))

def extend_bounds(slot,model_bytes):
    # Expand the header and inverse bind scale together. Quantize from the
    # completed blue model's coordinate frame so matching seams stay welded.
    m=Model(slot,model_bytes)
    out=bytearray(model_bytes)
    hat=next(q for q in m.meshes if q.mat.endswith('__cap'))
    high=ceil(hat.v[:,1].max()+.08)
    old=m.hi.max()-m.lo.min()
    new=high-m.lo.min()
    assert old<new and high<195
    pack_into('<f',out,100,float(high))
    center=np.array(unpack_from('<3f',out,64))
    r=max(np.linalg.norm(a.v-center,axis=1).max() for a in m.meshes)
    pack_into('<f',out,76,max(r+.35,unpack_from('<f',out,76)[0]))
    inv=np.frombuffer(out,'<f4',m.nb*16,m.bo+88*m.nb).reshape(-1,4,4)
    inv[:,:3,:3]*=new/old
    joint=m.lo-inv[4,3,:3]
    radius=np.linalg.norm(hat.v-joint,axis=1).max()+.35
    pack_into('<f',out,m.bo+4*24+4,max(radius,unpack_from('<f',out,m.bo+4*24+4)[0]))
    for a in m.meshes:
        offset=m.vo+a.vb+a.vi*a.stride
        dst=np.frombuffer(out,'u1',a.stride*a.n,offset).reshape(a.n,a.stride)
        xyz=np.rint((a.v-m.lo)*(32767./new)).astype('<i2')
        dst[:,:6]=xyz.view('u1')
    return bytes(out)
