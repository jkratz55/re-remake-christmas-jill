"""Validate the generated outfit, archive layout, meshes and movement data."""
from build import *

def verify(slot):
    fn=slot+'.arc'
    before=game/fn
    after=dest/fn
    HASHES={item['filename']:item for item in json.loads((root/'manifest.json').read_text())}
    assert gait.filehash(before)==HASHES[fn]['original']
    assert gait.filehash(after)==HASHES[fn]['mod']
    items=list(arc(before));changed=[]
    packed=list(arc(after))
    assert len(items)==len(packed)
    cursor=items[0][-1]
    for old,new in zip(items,packed):
        n,k,c,l,o=new
        assert new[:2]==old[:2] and o==cursor and l>>29==old[3]>>29
        v=zlib.decompress(c)
        assert len(v)==(l&0x1fffffff)
        cursor+=len(c)
        if c==old[2]:continue
        changed.append(n)
        src=read(old[2])
        if k==gait.LMT:
            assert n==gait.COMMON and slot=='pl01'
        elif k==0x241f5deb:
            n_mips=src[8]&63
            end=16+n_mips*4
            assert v[:end]==src[:end] and len(v)==len(src)
            assert unpack_tex(v).size>0
        else:
            assert k==0x58a15856 and n.endswith(slot)
            m=Model(slot,v); base=Model(slot,src)
    assert cursor==after.stat().st_size
    assert changed==HASHES[fn]['changed'] and len(changed)==13+(slot=='pl01')
    assert np.all(unpack_tex(texfiles(fp=after)['cap_BM'])[:,:,3]==255)
    def invmat(model):
        inv=np.frombuffer(model.d,'<f4',model.nb*16,model.bo+model.nb*88).reshape(-1,4,4).astype(float)
        inv[:,:3,:3]/=model.hi.max()-model.lo.min()
        return inv
    assert np.allclose(invmat(m),invmat(base),atol=1e-6)
    assert np.array_equal(m.lo,base.lo) and np.array_equal(m.hi[[0,2]],base.hi[[0,2]])
    assert 182<m.hi[1]<190 and m.d[m.go:m.mo]==base.d[base.go:base.mo]
    assert m.d[m.bo:m.bo+100]==base.d[base.bo:base.bo+100]
    assert m.d[m.bo+104:m.bo+m.nb*88]==base.d[base.bo+104:base.bo+base.nb*88]
    sphere=np.array(unpack_from('<4f',m.d,64))
    assert all(np.linalg.norm(a.v-sphere[:3],axis=1).max()<sphere[3] for a in m.meshes)
    assert m.nb==base.nb and m.nt==base.nt and m.mats==base.mats
    assert sorted(a.cid for a in m.meshes)==list(range(1,m.nm+1))
    assert sum(a.nw for a in m.meshes)==unpack_from('<I',m.d,128)[0]
    assert m.vo==m.mo+m.nm*48+sum(a.nw for a in m.meshes)*144
    assert m.io-m.vo==sum(a.stride*a.n for a in m.meshes)
    assert unpack_from('<I',m.d,60)[0]==len(m.d)-4
    assert len(m.d)==m.io+2*sum(a.count for a in m.meshes)+6
    assert unpack_from('<IIII',m.d,12)==(sum(a.n for a in m.meshes),sum(a.count for a in m.meshes),sum(a.count for a in m.meshes)//3,m.io-m.vo)
    vo=io=0;wo=m.mo+48*m.nm;newfaces=0
    keep=[a for a in base.meshes if a.mi<=6 or a.mi>=17]
    for a in m.meshes:
        assert a.vi==a.first and a.last==a.vi+a.n-1
        assert a.vi*a.stride+a.vb==vo and a.start==io
        assert a.ind.min()>=a.first and a.ind.max()<=a.last and a.count%3==0
        assert np.all(a.v>=m.lo-.012) and np.all(a.v<=m.hi+.012)
        assert a.g==0 or a.mi>=17
        vo+=a.n*a.stride;io+=a.count
        ids=[unpack_from('<I',m.d,wo+144*i)[0] for i in range(a.nw)]
        wo+=144*a.nw
        if a.mi<=6 or a.mi>=17:
            b=keep.pop(0)
            assert a.g==b.g and a.mat==b.mat and np.array_equal(a.ind-a.vi,b.ind-b.vi)
            if a.mat.endswith('__face') and a.n>1500:
                ix=np.where((a.vert[:,6:]!=b.vert[:,6:]).any(axis=1))[0]
                assert len(ix)<=10 and np.max(a.v[ix,1])<144
            else:assert np.array_equal(a.vert[:,6:],b.vert[:,6:])
            continue
        newfaces+=a.count//3
        if a.mi==8:
            assert a.mat.endswith('__cap') and a.vf==0xa8fab018 and a.stride==20
            bones=a.vert[:,6:8].copy().view('<u2')
            assert ids==[4] and np.all(bones==4) and a.v[:,1].max()>182
            joint=m.lo-invmat(m)[4,3,:3]
            assert np.linalg.norm(a.v-joint,axis=1).max()<unpack_from('<f',m.d,m.bo+100)[0]
            # Weld by position for validation. All three hat parts are closed.
            points,index=np.unique(a.v,axis=0,return_inverse=True)
            tri=index[a.ind.astype(int).reshape(-1,3)-a.vi]
            edges=np.vstack((tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]))
            ue,counts=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
            assert np.all(counts==2) and len(np.unique(edges,axis=0))==len(edges)
            assert len(points)-len(ue)+len(tri)==4
        else:
            assert a.mat.split('__')[-1] in ['leg','arm','body'] and a.vf==0xc31f201c
            bones=a.vert[:,20:24].copy().view('<f2')
        assert np.isfinite(bones).all() and np.array_equal(np.unique(bones),ids)
        assert min(ids)>=0 and max(ids)<m.nb and len(ids)<=32
        weights=a.vert[:,6:8].copy().view('<i2')
        assert np.min(weights)>=0
        uv=a.vert[:,16:20].copy().view('<f2')
        assert np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1
        f=a.ind.astype(int).reshape(-1,3)-a.vi
        p=a.v[f];directions=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        n=(a.vert[:,8:11]/127-1)
        assert np.linalg.norm(directions,axis=1).min()>1e-5
        assert np.all((n[f].mean(1)*directions).sum(1)>0)
        if a.mat.endswith('__body'):
            assert all(np.min(np.linalg.norm(a.v-seam,axis=1))<.0001 for seam in neckline(m))
    assert not keep and wo==m.vo
    print(slot,'OK',len(items),'archive entries,',m.nb,'bones,',newfaces,'new triangles,',len(changed),'replaced resources')
if __name__=='__main__':
    for s in ('pl01','ep01'):verify(s)
    gait.verify_gaits()
