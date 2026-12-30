"""Texture formats used by the uniform. Generate BC1/BC3 mip chains directly."""
from model import *
def unpack565(w):
    r=w>>11;g=w>>5&63;b=w&31
    return np.stack((r*8+r//4,g*4+g//16,b*8+b//4),axis=-1)
def unpack_tex(d):
    h=unpack_from('<I',d,8)[0]
    w,h=(h>>6)&8191,h>>19
    ofs=unpack_from('<I',d,16)[0]
    layers=1 if d[13] in (19,20) else 2
    data=np.frombuffer(d,'<u8',w*h//16*layers,ofs).reshape(-1,layers)
    b=data[:,-1]
    a0,a1=unpack565((b&65535).astype(int)),unpack565(((b>>16)&65535).astype(int))
    lut=np.stack([a0,a1,(a0*2+a1)//3,(a1*2+a0)//3],axis=1)
    if layers==1:
        i=(b&65535)<=((b>>16)&65535)
        lut[i,2]=(a0[i]+a1[i])//2; lut[i,3]=0
    idx=(b[:,None]>>np.arange(32,64,2,dtype='uint64'))&3
    out=lut[np.arange(len(b))[:,None],idx]
    alpha=np.full((len(b),16),255)
    if layers==2:
        u=data[:,0]
        s=(u&255).astype(int);t=((u>>8)&255).astype(int)
        lut=np.stack([s,t]+[((7-i)*s+i*t)//7 for i in range(1,7)],axis=1)
        ix=s<=t
        for i in range(1,5):lut[ix,i+1]=((5-i)*s[ix]+i*t[ix])//5
        lut[ix,6]=0;lut[ix,7]=255
        alpha=lut[np.arange(len(u))[:,None],(u[:,None]>>np.arange(16,64,3,dtype='uint64'))&7]
    return np.concatenate([out,alpha[:,:,None]],axis=2).reshape(h//4,w//4,4,4,4).transpose(0,2,1,3,4).reshape(h,w,4).astype('u1')
def texfiles(slot='pl01',fp=None):
    return {n.split('\\')[-1][5:]:read(c) for n,k,c,l,o in arc(fp or (game/(slot+'.arc'))) if k==0x241f5deb and 'pl01_' in n}
def bc1(rgb):
    # Choose endpoints along the main color axis of each block, then fit selectors.
    h,w,_=rgb.shape
    if min(w,h)<4:
        rgb=np.pad(rgb,((0,max(0,4-h)),(0,max(0,4-w)),(0,0)),mode='edge')
        h,w,_=rgb.shape
    blocks=rgb.reshape(h//4,4,w//4,4,3).transpose(0,2,1,3,4).reshape(-1,16,3).astype('f')
    center=blocks.mean(axis=1,keepdims=True)
    diff=blocks-center
    far=(diff**2).sum(axis=2).argmax(axis=1)
    row=np.arange(len(blocks))
    line=diff[row,far]
    dist=(diff*line[:,None]).sum(2)
    ends=blocks[row[:,None],np.stack([dist.argmax(1),dist.argmin(1)],axis=1)]
    codes=np.rint(ends/255*[31,63,31]).astype(int)@[2048,32,1]
    hi=codes.max(1);lo=codes.min(1)
    p=unpack565(hi);q=unpack565(lo);delta=q-p
    t=((blocks-p[:,None])*delta[:,None]).sum(2)/np.maximum(1,(delta**2).sum(1)[:,None])
    flags=np.array([0,2,3,1],dtype='uint32')[np.rint(t*3).clip(0,3).astype(int)]
    bits=(flags<<np.arange(0,32,2,dtype='uint32')).sum(1)
    return np.column_stack([hi+(lo<<16),bits]).astype('<u4').tobytes()
def make_tex(orig,fn):
    a=unpack_from('<I',orig,8)[0]
    w,h,n=(a>>6)&8191,a>>19,a&63
    data=bytearray(orig[:16+4*n])
    if callable(fn):
        y,x=np.mgrid[:h,:w]
        rgb=fn((x+.5)/w,(y+.5)/h).clip(0,255).astype('f')
        assert rgb.shape==(h,w,3)
    for k in range(n):
        assert len(data)==unpack_from('<I',orig,16+4*k)[0]
        if callable(fn):
            blocks=bc1(rgb)
            if orig[13]==0x18:
                # The hat is BC3. It uses the colour block plus opaque alpha.
                color=np.frombuffer(blocks,'<u8')
                bc3=np.zeros((len(color),2),'<u8')
                bc3[:,0]=65535;bc3[:,1]=color
                data+=bc3.tobytes()
            else:
                assert orig[13] in (0x13,0x14)
                data+=blocks
            if k+1<n:rgb=rgb.reshape(h//2,2,w//2,2,3).mean((1,3))
        else:
            data+=fn*(max(1,w//4)*max(1,h//4))
        w=max(1,w//2);h=max(1,h//2)
    assert len(data)==len(orig)
    return bytes(data)


# Palette values in game texture space. Top and bottom panel motifs meet at both sides.
ink=np.array([104,10,23])
sea=np.array([192,22,39])
aqua=np.array([11,105,55])
ice=np.array([234,233,217])
coral=np.array([226,158,47])
skin=np.array([139,119,109])
palette={'ink':ink,'sea':sea,'aqua':aqua,'ice':ice,'footbed':np.array([34,55,44]),'rubber':np.array([22,27,34])}
def mix(a,b,t):
    t=np.clip(t,0,1)[...,None];return (1-t)*a+t*b
def band(h):return np.clip(.5+h*8,0,1)
def knit(x,y):
    return 1+.019*np.sin(54*x+19*y)*np.sin(51*y-22*x)+.009*np.cos(13*x+4*y)+.008*np.cos(24*y)
def star(x,y,r):
    a=np.arctan2(x,y);rho=np.hypot(x,y)
    edge=(a+np.pi/5)%(np.pi*2/5)-np.pi/5
    return rho*np.cos(np.abs(edge)-np.pi*.30)-r*np.cos(np.pi*.30)
def insignia(img,x,y,left):
    # Embroidered five-point star and two wake marks.
    a=x-5.52;b=y-132.1
    rr=np.hypot(a,b)
    img=mix(img,ink,band(1.94-rr)*left)
    img=mix(img,aqua,band(1.77-rr)*left)
    img=mix(img,ink,band(1.61-rr)*left)
    img=mix(img,coral,band(-star(a,b-.28,1.23))*left)
    for k in [-.84,-1.17]:
        img=mix(img,coral if k< -1 else aqua,band(.128-np.abs(b-k-.16*np.sin(a*3)))*band(1.45-rr)*left)
    return img
def top_uv(u,v):
    x=u*32-16;y=150-60*(v%0.5);rear=(v>=.5)
    a=np.abs(x)
    field=mix(sea,ink,.22+.44*np.cos((y-123)*.28)+.25*(a/12)**2)
    # Curved evergreen side inserts edged with two piping widths.
    d=a-(6.4+.039*(y-121)**2-.55*np.cos((y-122)*.43))
    field=mix(field,aqua*.85,band(d))
    field=mix(field,ice,band(.17-np.abs(d+.48)))
    field=mix(field,sea,band(d-2.26))
    field=mix(field,aqua,band(.14-np.abs(d-2.63)))
    field=mix(field,ink,band(y-134.7-.27*a))
    # A ribbed underband with contrast binding.
    h=y-122.17-.28*(a/11)**2
    field=mix(field,ink,band(2.38-h))
    field=mix(field,ice,band(.17-np.abs(h-2.2)))
    field=mix(field,aqua,band(.31-np.abs(h-.68)))
    field=mix(field,coral,band(.51-np.abs(h-1.15))*band(.9-a))
    field=insignia(field,x,y,~rear)
    field=mix(field,coral,band(-star(x,y-133.35,1.1))*rear)
    # Bound scoop neck and wide athletic straps.
    dy=y-136.2-rear*1.8*np.clip(1-(a/7.9)**2,0,1)
    inner=(.156*a*a-dy)/np.sqrt(1+(.312*a)**2)
    outer=10.07+.041*(144-y)+.021*np.maximum(0,140-y)**2-a
    edge=np.minimum(inner,np.maximum(outer,134.3-y))
    field=mix(field,ink,band(1.16-edge))
    field=mix(field,ice,band(.16-np.abs(.86-edge)))
    field=mix(field,aqua,band(.26-np.abs(.33-edge)))
    field*=knit(x,y)[...,None]
    shade=1-.2*np.exp(-((y-144)/1.85)**2-(x/7.2)**2)-.14*np.exp(-((edge+.18)/.26)**2)
    shade-=.08*np.exp(-((a-4.1)/2.2)**2-((y-141.3)/.62)**2)
    join=np.where(rear,145.4+.58*np.sin(np.minimum(a/7,1)*np.pi*.74),
                  np.interp(a,[0,1.1,1.86,3.31,4.63,5.98,8.03],[141.85,141.98,142.36,142.84,143.4,143.93,144.57]))
    fade=np.clip((y-join+3.33)/3.33,0,1)**1.45
    tint=mix(np.array([79,66,60]),np.array([158,136,125]),(~rear)*np.clip((5.15-a)/1.97,0,1))
    neck=mix(skin*shade[...,None],tint,fade)
    return mix(neck,field,band(edge))
def bottom_uv(u,v):
    x=u*38-19;y=112-34*v;a=np.abs(x)
    field=mix(sea,ink,.44+.28*np.cos((y-89)*.25)+.26*np.cos(a*.28))
    d=a-(8.2+.25*(y-86)+.76*np.sin((y-85)*.27))
    field=mix(field,aqua*.91,band(d))
    field=mix(field,ice,band(.17-np.abs(d+.46)))
    field=mix(field,ink,band(d-2.45))
    field=mix(field,aqua,band(.17-np.abs(d-2.97)))
    wa=y-104.7-.66*np.minimum(1,(a/11)**2)
    field=mix(field,ink,band(wa))
    field=mix(field,aqua,band(.36-np.abs(wa-.65)))
    field=mix(field,ice,band(.15-np.abs(wa-1.53)))
    field=mix(field,coral,band(.54-np.abs(wa-1.39))*band(.9-a))
    hem=y-86-1.55*np.maximum(0,(a-8.25)/7.8)**2+.45*np.maximum(0,(8.25-a)/7.8)**2
    field=mix(field,ink,band(1.32-hem))
    field=mix(field,ice,band(.16-np.abs(hem-1.06)))
    field=mix(field,aqua,band(.2-np.abs(hem-.38)))
    field*=knit(x,y)[...,None]
    field*= (1-.26*np.exp(-(a/3.1)**2-((y-90)/4)**2))[...,None]
    for i,tint in enumerate(palette.values()):
        field=mix(field,tint,(v>.90)&(u>=i/6)&(u<(i+1)/6))
    return field
def exposed_uv(u,v):
    # A small ramp drives ambient occlusion along limbs and fabric edges.
    shade=(.50+u*.61)+.008*np.sin(60*u)*np.cos(106*v)
    x=u*28-14;y=107+(v-.49)/.029
    mid=1-.16*np.exp(-((y-107.58)/1.07)**2)-.15*np.exp(-((y-122.19)/1.25)**2)
    mid-=.05*np.exp(-(x/1.12)**2-((y-118.3)/5)**2)
    mid-=.073*np.exp(-((np.abs(x)-6.93+.15*(y-114))/1.84)**2-((y-115)/6)**2)
    mid-=.32*np.exp(-(x/.43)**2-((y-111.57)/.67)**2)
    mid+=.041*np.exp(-(x/.78)**2-((y-110.66)/.38)**2)
    mid-=.03*np.exp(-((np.abs(x)-3.16)/4.2)**2-((y-118.16)/.9)**2)
    return skin*np.where(v>.4,mid,shade)[...,None]
def hat_uv(u,v):
    # Soft red felt and an ivory fleece swatch share the existing material.
    rng=np.random.default_rng(1225)
    h,w=u.shape
    def noise(grid):
        a=rng.standard_normal((h//grid,w//grid))
        x=u*a.shape[1];y=v*a.shape[0]
        i=x.astype(int);j=y.astype(int)
        sx=x-i;sy=y-j
        sx=sx*sx*(3-2*sx);sy=sy*sy*(3-2*sy)
        ni=(i+1)%a.shape[1];nj=(j+1)%a.shape[0]
        return (1-sy)*((1-sx)*a[j,i]+sx*a[j,ni])+sy*((1-sx)*a[nj,i]+sx*a[nj,ni])
    fleece=.945+.035*noise(16)+.054*noise(8)+.065*noise(4)+.068*noise(2)+.053*noise(1)
    fleece*=1-.09*np.cos((v-.645)/.33*2*np.pi)
    t=(v-.031)/.542
    a=2*np.pi*((u-.014)/.972-.5)
    gathered=np.exp(-((t-.19)/.18)**2)
    phase=a+.09*np.sin(8*t+2*a)-.29*t
    nap=.975+.018*noise(8)+.021*noise(4)+.028*noise(1)
    nap+=.016*np.sin(2*np.pi*141*u+.8*np.sin(2*np.pi*v*65))
    nap+=.055*np.sin(7*phase+1.5*t)*gathered
    nap-=.19*np.exp(-((t-.107)/.052)**2)
    nap-=.11*np.exp(-((t-.79)/.19)**2)*np.maximum(0,-np.sin(a))**3
    return np.where((v>.61)[...,None],fleece[...,None]*[229,226,211],nap[...,None]*[189,19,34])

def fresh_maps(t):
    out={}
    for name,fn,rgb in [('arm',exposed_uv,0x18a2),('body',top_uv,0x10a3),('leg',bottom_uv,0x1082),('cap',hat_uv,0x1082)]:
        out[name+'_BM']=make_tex(t[name+'_BM'],fn)
        out[name+'_NM']=make_tex(t[name+'_NM'],bytes.fromhex('7f7f0000000000001ffc1ffc00000000'))
        out[name+'_CMM']=make_tex(t[name+'_CMM'],pack('<HHI',rgb,rgb,0))
    return out
