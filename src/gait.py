"""Bake a gentle, periodic secondary rotation on Jill's joint ID 24.
Modify an existing track in place and append the sample data. All original
event, root, timing and unrelated track offsets stay valid.
"""
from pathlib import Path
import json, struct, zlib
from hashlib import sha256
import numpy as np
from model import arc, read, root, Model

LMT=0x76820d81
COMMON=r'motion\pl\pl01\pl01_0cmn'
WEAPON_PREFIX=r'motion\pl\pl01\pl01_2w'
# Loop roles inferred from forward distances, frame counts and the hip cycle.
BASE={40:'walk',41:'back',42:'run',50:'walk',51:'walk',52:'run',53:'run',81:'walk',82:'run'}
ARMED={1:'walk',2:'walk',3:'walk',4:'run',5:'back',6:'back',17:'run',18:'run'}
# Peak pitch, lateral turn and roll in degrees. The mesh has up to 78% influence.
GAIN={'run':(2.78,.48,.16),'walk':(1.49,.26,.09),'back':(1.19,.21,.07)}
RECORD=struct.Struct('<4BfII4fI')
STATIC=root/'StaticHoodie'
WEPS=root/'Originals'/'wep'
PACKAGE=root/'Package'/'nativePC'/'arc'

def require(cond,msg):
    if not cond:raise ValueError(msg)

def clips(d):
    magic,v,count=struct.unpack_from('<4sHH',d)
    require(magic==b'LMT\0' and v==67,'Unsupported motion resource')
    for i,off in enumerate(struct.unpack_from('<%dI'%count,d,8)):
        if off==0:continue
        base,n,frames,loop=struct.unpack_from('<IIIi',d,off)
        yield i,off,frames,loop,[(base+j*36,RECORD.unpack_from(d,base+j*36)) for j in range(n)]

def unique(tracks,joint,channel=0):
    found=[(off,t) for off,t in tracks if t[3]==joint and t[1]==channel]
    require(len(found)==1,f'Unexpected track for {joint}/{channel}')
    return found[0]

def schedule(name):
    if name==COMMON:return BASE
    require(name.startswith(WEAPON_PREFIX),name)
    if name.endswith('2w06'):return {i:ARMED[i] for i in (1,4,5,6)}
    return ARMED

def interp(samples,duration,n):
    dt=np.asarray(duration,int)
    require(dt[-1]==0 and np.all(dt[:-1]>0) and dt.sum()==n-1,'Key spacing mismatch')
    return np.stack([np.interp(np.arange(n),np.cumsum(dt)-dt,v) for v in samples.T],axis=1)

def root_loc(d,t,n):
    require(t[0]==4 and t[5]%8==0 and t[11]!=0,'Unknown hip encoding')
    words=np.frombuffer(d,'<u2',t[5]//2,t[6]).reshape(-1,4)
    scale,bias=np.frombuffer(d,'<f4',8,t[11]).reshape(2,4).astype(float)
    xyz=words[:,:3]/65535.*scale[:3]+bias[:3]
    require(np.max(abs(xyz[0]-t[7:10]))<.01,'Hip reference mismatch')
    return interp(xyz,words[:,3],n)

def unpack6(d,t,n):
    require(t[0]==6 and t[5]%8==0 and t[11]==0,'Unexpected rotation encoding')
    key=np.frombuffer(d,'<u8',t[5]//8,t[6])
    vals=np.stack([((key>>i)&16383).astype(int) for i in (42,28,14,0)],axis=1)
    vals[vals>=8192]-=16384
    q=vals/4096.
    require(np.max(abs(q[0]-t[7:11]))<.00026,'Rotation reference mismatch')
    q=interp(q,key>>56,n)
    return q/np.linalg.norm(q,axis=1,keepdims=True)

def encode(q):
    out=bytearray()
    for j,components in enumerate(q):
        x,y,z,w=np.rint(4096*components).astype(int).tolist()
        bits=((x&16383)<<42)|((y&16383)<<28)|((z&16383)<<14)|(w&16383)
        if j+1<len(q):bits|=1<<56
        out+=struct.pack('<Q',bits)
    return bytes(out)

def cycle(d,tracks,n,gait):
    # A steady-state damped response to vertical acceleration, evaluated for
    # one complete loop. Suppress small high-frequency capture noise and
    # blend the two foot impacts with their measured timing and asymmetry.
    hip=root_loc(d,unique(tracks,0,1)[1],n)
    left=unpack6(d,unique(tracks,16)[1],n)
    right=unpack6(d,unique(tracks,20)[1],n)
    freq=2*np.pi*np.fft.rfftfreq(n)
    w0=.89
    response=freq**2/(w0*w0-freq**2+2j*.68*w0*freq)
    response*=np.exp(-(freq/1.04)**4)
    response[5:]=0
    y=np.fft.irfft(np.fft.rfft(hip[:,1])*response,n=n)
    # Use the alternating thigh phase for a small side-to-side carry.
    side=np.fft.rfft(left[:,0]-right[:,0])
    side[0]=0;side[2:]=0
    side=np.fft.irfft(side*np.exp(-1.65j*freq),n=n)
    def normalized(v):
        v=v-v.mean()
        require(np.max(abs(v))>.002,'No stride variation')
        return v/np.max(abs(v))
    pitch,yaw,roll=np.deg2rad(GAIN[gait])
    rv=np.stack([-pitch*normalized(y),yaw*normalized(side),-roll*normalized(np.roll(side,1))],axis=1)
    angle=np.linalg.norm(rv,axis=1,keepdims=True)
    q=np.column_stack([rv*.5*np.sinc(angle/(2*np.pi)),np.cos(angle*.5)])
    return q

def bake(d,name):
    plan=schedule(name)
    out=bytearray(d);applied={}
    for i,off,n,loop,tracks in clips(d):
        if i not in plan:continue
        gait=plan[i]
        dist=struct.unpack_from('<f',d,off+24)[0]
        require(loop==0 and (dist<-75 if gait=='back' else dist>70) and 16<=n<=45,(name,i,dist,n))
        addr,t=unique(tracks,24)
        require(t[:7]==(2,0,0,24,1.,0,0) and t[11]==0 and np.allclose(t[7:11],[0,0,0,1],atol=.0001),'Expected the original stationary chest track')
        q=cycle(d,tracks,n,gait)
        encoded=encode(q)
        out+=bytes((-len(out))%16)
        ptr=len(out)
        out+=encoded
        RECORD.pack_into(out,addr,6,*t[1:5],len(encoded),ptr,*q[0],0)
        applied[i]=gait
    require(applied==plan,('Missing movement loops',name,set(plan)-set(applied)))
    return bytes(out)

def repack(path,name):
    source=path.read_bytes()
    entries=list(arc(path))
    out=bytearray(source[:entries[0][-1]])
    count=0
    for j,(nm,k,c,l,o) in enumerate(entries):
        if nm==name and k==LMT:
            changed=bake(read(c),nm)
            c=zlib.compress(changed,9)
            l=(l&0xe0000000)|len(changed)
            count+=1
        struct.pack_into('<3I',out,8+j*80+68,len(c),l,len(out))
        out+=c
    require(count==1,'Motion list not unique')
    return bytes(out)


def filehash(file):
    return sha256(file.read_bytes()).hexdigest()

WEAPON_FILES=tuple('wep'+code+'.arc' for code in ('11','12','13','14','16','17','18','19','19a','19f','1a','1b','1c'))
def build_weapons():
    inputs=json.loads((root/'inputs.json').read_text())
    report={fn:inputs[fn] for fn in WEAPON_FILES}
    require(set(report)==set(WEAPON_FILES),'Unexpected weapon list')
    dest=PACKAGE/'wep';dest.mkdir(exist_ok=True,parents=True)
    for fn,props in report.items():
        require(filehash(WEPS/fn)==props['original'],'Weapon backup changed: '+fn)
        payload=repack(WEPS/fn,props['motion'])
        (dest/fn).write_bytes(payload)
        props['mod']=sha256(payload).hexdigest()
        props['loops']=schedule(props['motion'])
    (root/'gait_manifest.json').write_text(json.dumps(report,indent=2))
    print('Prepared',len(report),'armed sets')

def surface_offsets(player):
    model=Model('pl01',next(read(c) for n,k,c,l,o in arc(player) if k==0x58a15856 and n.endswith('pl01')))
    chest=next(j for j in range(model.nb) if model.d[model.bo+j*24]==24)
    pivot=model.lo-np.frombuffer(model.d,'<f4',16,model.bo+88*model.nb+64*chest).reshape(4,4)[3,:3]
    mesh=next(a for a in model.meshes if a.mat.endswith('__body'))
    joints=mesh.vert[:,20:24].copy().view('<f2')
    w=mesh.vert[:,6:8].copy().view('<i2').ravel()/32767.
    w=w*(joints[:,0]==chest)+(1-w)*(joints[:,1]==chest)
    return (mesh.v[w>0]-pivot)*w[w>0,None]*10.

def measurements(q,points):
    # Difference relative to the same pose with the joint in its rest rotation.
    u=q[:,None,:3]
    delta=2*np.cross(u,np.cross(u,points[None])+q[:,None,3:]*points[None])
    dist=np.linalg.norm(delta,axis=2)
    next_frame=np.roll(delta,-1,axis=0)
    velocity=next_frame-delta
    acceleration=np.roll(velocity,-1,axis=0)-velocity
    peak=lambda a:float(np.linalg.norm(a,axis=-1).max())
    return [float(dist.max()),float(abs(delta[:,:,1]).max()),peak(velocity),peak(acceleration),peak(velocity[-1]),peak(delta.mean(0))]

def verify_resource(before,after,motion,points):
    orig=list(arc(before));modified=list(arc(after))
    require(len(orig)==len(modified),'Archive member count')
    cur=orig[0][-1]
    require(before.read_bytes()[:8]==after.read_bytes()[:8],'Archive header changed')
    changes=[]
    for a,b in zip(orig,modified):
        n,k,c,l,o=b
        require(a[:2]==b[:2] and a[3]>>29==l>>29 and o==cur,'Archive resource mismatch')
        cur+=len(c)
        data=zlib.decompress(c)
        require(len(data)==(l&0x1fffffff),'Resource size mismatch')
        if a[2]==c:
            require(a[3]==l,'Resource metadata changed')
            continue
        require(n==motion and k==LMT,'Unexpected change to '+n)
        changes.append((read(a[2]),data))
    require(cur==after.stat().st_size and len(changes)==1,'Wrong number of edited resources')
    old,new=changes[0]
    reference=bytearray(new[:len(old)])
    cursor=len(old);values=[]
    for i,off,n,loop,tracks in clips(old):
        if i not in schedule(motion):continue
        pos,t=unique(tracks,24)
        current=RECORD.unpack_from(new,pos)
        gait=schedule(motion)[i]
        require(t[0]==2 and current[0]==6 and current[1:5]==t[1:5],'Expected one replacement rotation')
        require(current[5]==8*n and current[6]==(cursor+15)//16*16,'Sample count or alignment')
        require(not any(new[cursor:current[6]]),'Invalid stream padding')
        cursor=current[6]+current[5]
        require(cursor<=len(new),'Track exceeds motion resource')
        q=unpack6(new,current,n)
        expect=cycle(old,tracks,n,gait)
        require(np.allclose(q,expect,atol=.00017) and np.allclose(q[0],current[7:11],atol=.00018),'Motion readback mismatch')
        stats=measurements(q,points)
        peak,up,speed,acc,wrap,bias=stats
        require((3.2<peak<4.3 if gait=='run' else 1.2<peak<2.35) and speed<2.95 and bias<.06,(before.name,i,gait,stats))
        require(acc<2.3 and wrap<=speed+.0001,'Loop continuity check')
        values.append((before.name,i,gait,n,*stats))
        reference[pos:pos+36]=old[pos:pos+36]
    require(cursor==len(new) and bytes(reference)==old,'Unrelated motion or event data changed')
    require(len(values)==len(schedule(motion)),'Incomplete set')
    return values

def verify_gaits():
    base=PACKAGE
    source=json.loads((STATIC/'manifest.json').read_text())
    for r in source:require(filehash(STATIC/r['filename'])==r['mod'],'Saved outfit changed')
    require(filehash(base/'pl'/'ep01.arc')==filehash(STATIC/'ep01.arc'),'Unexpected cinematic change')
    points=surface_offsets(base/'pl'/'pl01.arc')
    results=verify_resource(STATIC/'pl01.arc',base/'pl'/'pl01.arc',COMMON,points)
    props=json.loads((root/'gait_manifest.json').read_text())
    require(set(props)==set(WEAPON_FILES),'Unknown file')
    for fn,v in props.items():
        require(filehash(WEPS/fn)==v['original'] and filehash(base/'wep'/fn)==v['mod'],'Weapon archive mismatch: '+fn)
        results+=verify_resource(WEPS/fn,base/'wep'/fn,v['motion'],points)
    print('STAGED',len(results),'loop tracks checked, all other tracks and resources identical')
    for gait in GAIN:
        stats=np.array([r[4:] for r in results if r[2]==gait])
        print(gait,len(stats),'peak mm range',stats[:,0].min().round(3),stats[:,0].max().round(3),'max peak/vertical/step/acc/wrap/bias',stats.max(0).round(3))
    return results
