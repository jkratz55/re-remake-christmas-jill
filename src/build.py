"""Rebuild a local costume from the installed, unmodified default-slot archives."""
from cut import *
import gait
from winter import HEM_RAISE_CM, Winter, outfit_zones, outfit_uv, drape
from wintertex import *
from santa import cap_mesh,extend_bounds
from struct import pack_into
from hashlib import sha256
import json
root=Path(__file__).resolve().parent
dest=root/'Package'/'nativePC'/'arc'/'pl'
def unit(x):
    return x/np.maximum(1e-12,np.linalg.norm(x,axis=-1,keepdims=True))
def bounds(m,p,ids):
    ret=bytearray()
    for i in sorted(np.unique(ids)):
        inv=np.frombuffer(m.d,'<f4',16,m.bo+m.nb*24+(m.nb+i)*64).reshape(4,4)
        pts=p[(ids==i).any(1)]
        local=(pts-m.lo)/(m.hi.max()-m.lo.min())@inv[:3,:3]+inv[3,:3]
        mn=local.min(0)-.15;mx=local.max(0)+.15
        center=(mn+mx)*.5;half=(mx-mn)*.5
        transform=np.eye(4);transform[3,:3]=center
        ret+=pack('<I12x32f',i,*center,np.linalg.norm(half),*mn,0,*mx,0,*transform.ravel(),*half,0)
    return bytes(ret)
def generate(m,preview=None):
    g=Winter(m)
    v=np.array(g.p)
    f=np.array(g.faces);zone=np.array(g.zone)
    # Keep arm and leg joint surfaces round while preserving the hard trim edges.
    edges=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    assert np.unique(edges,axis=0).shape==edges.shape
    for low,high in [(9,21),(9,20),(9,19)]:
        ix=(np.arange(len(v))<g.original_end)&(abs(v[:,0])>low)&(abs(v[:,0])<high)&(v[:,1]>133)
        adj=np.zeros_like(v)
        np.add.at(adj,edges[:,0],v[edges[:,1]])
        adj/=np.maximum(1,np.bincount(edges[:,0],minlength=len(v)))[:,None]
        v[ix]=.62*v[ix]+.38*adj[ix]
    if CHEST_INCREASE_CM:
        v,f,zone=refine_panel(g,v,f,zone)
    pattern_coords=v.copy()
    # Preserve the exact tuft and piping coordinates, cut the plaid at its new height.
    trim_coords=pattern_coords.copy()
    trim_coords[g.hem_vertices,1]-=HEM_RAISE_CM
    fit_top(v,f,zone)
    drape(g,v,f,zone)
    pts=v[f]
    fn=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
    assert np.isfinite(fn).all()
    normals=np.zeros_like(v)
    for i in range(3):np.add.at(normals,f[:,i],unit(fn))
    normals=unit(normals)
    face=next(a for a in m.meshes if a.mat.endswith('__face') and a.n>1500)
    for index in g.collar:
        j=np.argmin(np.linalg.norm(face.v-v[index],axis=1))
        normals[index]=unit(face.vert[j,8:11]/127.-1.)
    cmap={int(m.d[m.bo+j*24]):j for j in range(m.nb)}
    base=Model('pl01') if m.slot!='pl01' else m
    ids=[];values=[]
    for w in g.w:
        assert len(w)<=2 and abs(sum(w.values())-1)<.00001
        bones=sorted(w,key=w.get,reverse=True)
        ids.append([cmap[base.d[base.bo+24*i]] for i in (bones[0],bones[-1])])
        values.append(w[bones[0]])
    ids=np.array(ids);values=np.array(values);shade=np.array(g.shade)
    assert set(zone)==set(z for values in outfit_zones.values() for z in values),set(zone)
    for match,zones in outfit_zones.items():
        a=next(x for x in m.meshes if x.mat.endswith(match) and x.vf==0xc31f201c)
        positions=[];uvs=[];faces=[]
        start=0
        labels=[]
        for z in zones:
            where=zone==z
            if z=='top':
                rear=pts[:,:,2].mean(1)<-3.6
                selectors=[where&~rear,where&rear]
            elif z=='sleeve':
                front=pts[:,:,2].mean(1)>-4.0
                selectors=[where&front,where&~front]
            elif z=='waist':
                front=pts[:,:,2].mean(1)>0.0
                selectors=[where&front,where&~front]
            else:selectors=[where]
            for j,sel in enumerate(selectors):
                if preview is not None:
                    # Preview-only names. The game keeps its original material slots.
                    yref=pts[sel,:,1].mean(1)
                    if z=='top':label='Cropped hoodie__body'
                    elif z=='waist':label='Midriff'
                    elif z=='skin':label='Legs'
                    elif z=='sleeve':label='Knit sleeves'
                    else:label='Undershorts' if z=='velvet' else 'Wrist cuffs'
                    rowlabels=np.full(len(yref),label,dtype='U36')
                    if z not in ('top','skin','waist','sleeve'):
                        first=f[sel].min(1)
                        for threshold,name in g.sections[1:]:
                            rowlabels[first>=threshold]=name
                    labels.append(rowlabels)
                ix,face=np.unique(f[sel].ravel(),return_inverse=True)
                coords=trim_coords if z in ('plush','gold','pine') else pattern_coords
                x,y,zz=coords[ix].T
                if z=='top':u=(x+16)/32;t=(150-y)/60+j*.5
                elif z=='sleeve':
                    theta=np.arctan2(zz+4,y-141.25)
                    theta=np.where((theta<-2) if j==0 else (theta>2),theta+2*np.pi*(1-2*j),theta)
                    u=(abs(x)-5)/56
                    t=.565+.071*theta/np.pi
                elif z=='waist' and not j:u=(x+14)/28;t=.49+(y-107)*.029
                elif z in ('skin','waist'):u=(shade[ix]-.5)/.61;t=.2+.13*np.sin(y*.49+x*.56+zz*.27)
                else:u,t=outfit_uv(z,x,y,zz,shade[ix])
                assert max(t)<1 and min(t)>0 and min(u)>0 and max(u)<1,(z,min(u),max(u),min(t),max(t))
                uvs.append(np.column_stack([u,t]))
                positions.append(ix)
                faces.append(face.reshape(-1,3)+start)
                start+=len(ix)
        ix=np.concatenate(positions);uv=np.vstack(uvs);tri=np.vstack(faces)
        if preview is not None:preview[match]=(np.concatenate(labels),tri)
        p=v[ix];n=normals[ix];bones=ids[ix]
        tangent=np.zeros_like(n);orient=np.zeros(len(ix))
        delta=uv[tri[:,1:]]-uv[tri[:,:1]]
        diff=p[tri[:,1:]]-p[tri[:,:1]]
        det=np.linalg.det(delta);sign=np.where(det<0,-1,1)
        tang=unit((diff[:,0]*delta[:,1,1:]-diff[:,1]*delta[:,0,1:])*sign[:,None])
        for j in range(3):
            np.add.at(tangent,tri[:,j],tang)
            np.add.at(orient,tri[:,j],sign)
        tangent-=np.sum(n*tangent,axis=1)[:,None]*n
        bad=np.linalg.norm(tangent,axis=1)<.001
        tangent[bad]=np.cross(n[bad],np.eye(3)[np.argmin(abs(n[bad]),axis=1)])
        tangent=unit(tangent)
        verts=np.zeros((len(ix),24),'u1')
        verts[:,:8]=np.rint(np.column_stack([(p-m.lo)/(m.hi.max()-m.lo.min()),values[ix]])*32767).astype('<i2').view('u1')
        verts[:,8:11]=np.rint((n+1)*127);verts[:,11]=254
        verts[:,12:15]=np.rint((tangent+1)*127);verts[:,15]=np.where(orient<=0,254,0)
        verts[:,16:20]=uv.astype('<f2').view('u1')
        verts[:,20:24]=bones.astype('<f2').view('u1')
        wb=bounds(m,p,bones)
        yield a.i,(verts,tri.astype(int).ravel(),wb)
def rebuild(m):
    changed=dict(generate(m))
    hat_index,hat_data=cap_mesh(m,bounds)
    changed[hat_index]=hat_data
    selected=[a for a in m.meshes if a.i in changed or a.mi<=6 or a.mi==8 or a.mi>=17]
    sequence=sorted(a.cid for a in selected)
    out=bytearray(m.d[:m.mo]);vb=bytearray();ib=bytearray();wb=bytearray()
    count=0
    prev=None
    for a in selected:
        if a.i in changed:
            verts,ind,b=changed[a.i]
            key=None
        else:
            verts=a.vert;ind=a.ind.astype(int)-a.vi
            # The uniform's collar baked a dark rim over the bottom of the neck.
            # Move only those front seam UVs just inside the lit part of the map.
            if a.mat.endswith('__face') and a.n>1500:
                verts=verts.copy()
                off=20 if a.stride==64 else 24
                for p in neckline(m):
                    if p[2]<1:continue
                    j=np.flatnonzero(np.linalg.norm(a.v-p,axis=1)<.0001)
                    shift=np.interp(abs(p[0]),[0,1.09,1.86,3.31],[11,9,5,6])
                    v=verts[j,off+2:off+4].copy().view('<f2')
                    verts[j,off+2:off+4]=(v-shift/1024).astype('<f2').view('u1')
            off=m.mo+48*m.nm+144*sum(u.nw for u in m.meshes[:a.i])
            b=m.d[off:off+144*a.nw]
            key=a.vb
        assert len(b)%144==0 and len(ind)%3==0
        if prev!=key or key is None:anchor=len(vb)
        prev=key
        vi=(len(vb)-anchor)//a.stride
        n=len(verts)
        assert ind.min()>=0 and ind.max()<n and vi+n<65536
        entry=bytearray(m.d[a.off:a.off+48])
        pack_into('<H',entry,2,n)
        pack_into('<2I',entry,12,vi,anchor)
        pack_into('<3I',entry,24,len(ib)//2,len(ind),0)
        pack_into('<B3H',entry,37,len(b)//144,sequence.index(a.cid)+1,vi,vi+n-1)
        out+=entry;vb+=verts.tobytes();ib+=(ind+vi).astype('<u2').tobytes();wb+=b;count+=n
    out+=wb
    pack_into('<H',out,8,len(selected))
    pack_into('<4I',out,12,count,len(ib)//2,len(ib)//6,len(vb))
    pack_into('<3I',out,52,len(out),len(out)+len(vb),len(out)+len(vb)+len(ib)+2)
    pack_into('<I',out,128,len(wb)//144)
    out+=vb+ib+b'\0'*6
    return bytes(out)
def build(slot,tex,output=dest,animate=True):
    path=game/(slot+'.arc')
    orig=path.read_bytes()
    entries=list(arc(path))
    out=bytearray(orig[:entries[0][-1]])
    m=Model(slot)
    mod=extend_bounds(slot,rebuild(m))
    changed=[]
    for j,(name,k,c,l,o) in enumerate(entries):
        key=name.split('\\')[-1][5:]
        if k==0x58a15856 and name.endswith(slot): new=mod
        elif animate and name==gait.COMMON and k==gait.LMT:new=gait.bake(read(c),name)
        elif k==0x241f5deb and key in tex and 'pl01_' in name:new=tex[key]
        else:new=None
        if new is not None:
            changed.append(name)
            c=zlib.compress(new,9)
            l=(l&0xe0000000)|len(new)
        pack_into('<3I',out,8+j*80+68,len(c),l,len(out))
        out+=c
    assert len(changed)==13+(animate and slot=='pl01')
    output.mkdir(exist_ok=True,parents=True)
    target=output/path.name
    target.write_bytes(out)
    result=Model(slot,mod)
    print(slot, len(out),'bytes',len(changed),'changes',result.nm,'meshes',sum(a.n for a in result.meshes),'verts')
    return dict(filename=path.name,original=sha256(orig).hexdigest(),mod=sha256(out).hexdigest(),changed=changed)

def prepare_originals(folder):
    # Read a Steam install, an installer backup, or a pre-existing developer copy.
    inputs=json.loads((root/'inputs.json').read_text())
    if (folder/'nativePC'/'arc').is_dir():
        folder=folder/'nativePC'/'arc'
    plan=[]
    for fn,meta in inputs.items():
        part='wep' if fn.startswith('wep') else 'pl'
        src=folder/part/fn
        if not src.is_file() and part=='pl':
            src=folder/fn
        if not src.is_file() or gait.filehash(src)!=meta['original']:
            raise SystemExit(f'Expected an original Steam archive at {src}. Try the installer backup.')
        output=(game/'wep' if part=='wep' else game)/fn
        if output.exists() and gait.filehash(output)!=meta['original']:
            raise SystemExit(f'Unexpected file in the build directory: {output}')
        plan.append((src,output))
    for src,output in plan:
        output.parent.mkdir(exist_ok=True,parents=True)
        if not output.exists():
            with output.open('xb') as f:
                f.write(src.read_bytes())

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Build both outfit variants locally. No game files are modified.')
    parser.add_argument('originals',type=Path,help='Steam game directory or JillChristmasBackup folder')
    args=parser.parse_args()
    prepare_originals(args.originals)
    t=winter_maps(texfiles())
    report=[build(s,t) for s in ('pl01','ep01')]
    static=[build('pl01',t,gait.STATIC,False),report[1]]
    (gait.STATIC/'ep01.arc').write_bytes((dest/'ep01.arc').read_bytes())
    (gait.STATIC/'manifest.json').write_text(json.dumps(static,indent=2))
    gait.build_weapons()
    (root/'manifest.json').write_text(json.dumps(report,indent=2))
