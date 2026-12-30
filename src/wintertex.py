"""Fair Isle jersey, checked skirt, brushed suede and fleece texture sheets."""
from surfaces import *
from winter import swatches
red=np.array([176.,18.,38.])
forest=np.array([10.,68.,49.])
cream=np.array([240.,226.,193.])
brass=np.array([236.,172.,63.])
def stripe(x,w):
    return np.clip(.5+(w-np.abs(x))*8,0,1)
def offset(t,step):
    return (t+step*.5)%step-step*.5
def snowflake(x,y,r):
    # Six branched rays with diamond tips and an open hexagonal centre.
    x=x/r;y=y/r
    angle=(np.arctan2(x,y)+np.pi/6)%(np.pi/3)-np.pi/6
    d=np.hypot(x,y);u=np.abs(d*np.sin(angle));v=d*np.cos(angle)
    ray=np.maximum(u-.052,np.maximum(v-.99,.135-v))
    branch=np.maximum(np.abs(u-(v-.47)*.88)-.064,np.maximum(v-.768,.47-v))
    gem=u+np.abs(v-.91)*.83-.122
    rim=np.abs(v-.214)-.038
    return np.clip(.5-np.minimum.reduce([ray,branch,gem,rim])*r*7.3,0,1)

def jersey(u,v):
    x=u*32-16;y=150-60*(v%.5)
    a=np.abs(x);b=y-131.44-.0065*x*x
    field=mix(red,ink,.08+.36*np.clip((a-7)/6,0,1)+.22*np.exp(-((y-125)/1.4)**2))
    field=mix(field,forest,stripe(np.abs(b)-5.51,.96))
    field=mix(field,cream,stripe(np.abs(b)-4.53,.19))
    field=mix(field,brass,stripe(np.abs(b)-6.44,.125))
    # Gold cross stitches between the two ivory rows of the yoke.
    r=np.abs(offset(x,2.29));s=np.abs(np.abs(b)-5.47)
    cross=np.maximum(stripe(r,.136)*stripe(s,.52),stripe(s,.135)*stripe(r,.48))
    field=mix(field,cream,cross)
    field=mix(field,cream,snowflake(x,b,3.35))
    field=mix(field,cream,snowflake(a-7.7,b,2.35))
    field=mix(field,cream,snowflake(a-13.68,b,1.74))
    for q,h in [(4.17,1.93),(10.45,2.94)]:
        field=mix(field,brass,stripe(np.abs(a-q)+np.abs(np.abs(b)-h),.5))
    field=mix(field,cream,stripe(np.abs(a-4.59)+np.abs(b),.35))
    field=mix(field,cream,stripe(np.abs(offset(x+1.12,2.3))+np.abs(np.abs(b)-7.65),.32))
    # Soft self-shadow beneath the collar.
    shade=1-.30*np.exp(-((y-142-.036*a*a)/2.74)**2)-.11*np.exp(-((y-124.1)/1.47)**2)
    weave=1+.039*np.cos(19*x+1.65*np.cos(12*y))+.017*np.sin(38*x-14*y)
    return field*(shade*weave)[...,None]

def fabrics(u,v):
    h,w=u.shape
    rng=np.random.default_rng(904)
    x=(u-.5)*48;y=110-(v-.024)/.012
    a=(x+.09*(y-94)*np.sign(x)*np.clip(np.abs(x)/18,0,1))/(1+.015*(99-y))
    # Cranberry tartan, wide black-green bands with fine ivory and gold checks.
    p=offset(a+.11,9.3);q=offset(y-86,8.4)
    warp=stripe(p,1.72)
    weft=stripe(q,1.46)
    field=mix(np.array([164.,12.,32.]),np.array([45.,18.,33.]),.58*(warp+weft))
    field=mix(field,forest,.68*(stripe(p,.81)+stripe(q,.76)))
    field=mix(field,np.array([23.,28.,34.]),warp*weft*.79)
    field=mix(field,cream,.78*np.maximum(stripe(np.abs(p)-1.46,.07),stripe(np.abs(q)-1.23,.07)))
    field=mix(field,brass,.82*np.maximum(stripe(np.abs(p)-3.63,.083),stripe(np.abs(q)-3.62,.088)))
    field=mix(field,np.array([102.,9.,24.]),stripe(y-103.82,1.16))
    field*= (1+.035*np.sin(52*(x+y))+.015*np.cos(69*x-33*y))[...,None]
    # Sleeves. Broad patterned stripes, patterned cuffs and a faint wale.
    z=(v-.565)*14.30/.071
    b=u*56+5
    cloth=mix(red,ink,.08+.28*np.cos(1.8*b+.78*np.cos(.89*z))*np.exp(-((b-47)/7.7)**2))
    cloth=mix(cloth,forest,stripe(b-25.48,4.64))
    cloth=mix(cloth,cream,stripe(np.abs(b-25.48)-4.6,.236))
    cloth=mix(cloth,brass,stripe(np.abs(b-25.48)-3.71,.135))
    cloth=mix(cloth,cream,snowflake(b-25.48,offset(z,7.15),2.77))
    cloth=mix(cloth,brass,stripe(np.abs(b-25.48)+np.abs(offset(z+3.575,7.15)),.54))
    cloth=mix(cloth,forest,band(b-51.66))
    cloth=mix(cloth,brass,stripe(b-52.19,.146))
    cloth=mix(cloth,cream,stripe(b-53.49,.41))
    cloth*= (1+.034*np.cos(17*z+np.sin(13*b))+.017*np.cos(22*b-9*z))[...,None]
    field=mix(field,cloth,v>.453)
    colors=np.array([[100,9,27],[178,14,33],[12,75,52],[229,223,200],
                     [232,163,47],[27,22,32],[142,16,32],[69,26,29],
                     [60,9,24],[180,4,28],[255,242,199],[237,228,206]],float)
    tiles=np.clip(((v-.66)/.111).astype(int),0,2)*4+np.minimum(3,(u*4).astype(int))
    swatch=colors[tiles]
    noise=rng.standard_normal((h,w))*.026
    for k in (2,4,8):
        noise+=.029*rng.standard_normal((h//k,w//k)).repeat(k,0).repeat(k,1)
    level=np.where(tiles==3,1.43,np.where(tiles==6,.75,.49))
    sparkle=(np.cos(8*np.pi*u)**2)*.23+.11*np.sin(57*v)+.22*np.exp(-((u-.219)/.025)**2)
    swatch*= (1+noise*level+np.where(tiles==4,sparkle-.12,0))[...,None]
    result=mix(field,swatch,v>=.66)
    # The centre of the hood is embroidered onto the red swatch.
    x=(u-.125)*112
    y=(v-.7155)*236
    base=mix(np.array([132.,10.,28.]),red,.5+.27*np.cos(x*.53)*np.sin(y*.8))
    base=mix(base,ink,stripe(x,.14)*band(np.abs(y)-4.2))
    base=mix(base,cream,.94*snowflake(x,y,3.36))
    base=mix(base,brass,stripe(np.abs(x)+np.abs(y),.53))
    for s in (-1,1):
        base=mix(base,brass,stripe(np.abs(x-s*4.63)+np.abs(y),.41))
    base*= (1+noise*.85)[...,None]
    return mix(result,base,(u<.25)&(v>=.66)&(v<.771))

def waist(u,v):
    img=exposed_uv(u,v)
    x=np.abs(u*28-14)
    y=107+(v-.49)/.029
    # Low contrast along the linea alba, obliques and tendinous intersections.
    def bump(dx,dy):return np.exp(-dx*dx-dy*dy)
    d=.072*bump((x-2.62)/1.84,(y-116.33)/5.8)
    d-=.043*bump(x/.53,(y-117.13)/4)
    d-=.074*bump((x-5.43+.079*(y-116.8))/1.21,(y-116.13)/5.51)
    d-=.066*bump((x-2.47)/2.26,(y-117.6-.14*x)/.62)
    d-=.039*bump((x-2.27)/2.38,(y-113.83+.10*x)/.68)
    d-=.086*bump((x-4.7)/2.9,(y-108.1-.51*x)/.83)
    d-=.12*bump(x/.98,(y-110.48)/.64)
    d-=.092*np.exp(-((y-121.87)/1.07)**2)
    return img*(1+np.where(v>.4,d,0))[...,None]
def winter_maps(t):
    out=fresh_maps(t)
    for n,fn in [('body',jersey),('leg',fabrics),('arm',waist)]:
        out[n+'_BM']=make_tex(t[n+'_BM'],fn)
    return out
