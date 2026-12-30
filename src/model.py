from pathlib import Path
from struct import unpack_from,pack
import zlib
def arc(path):
    b=Path(path).read_bytes()
    sign,v,n=unpack_from('<4sHH',b)
    assert sign==b'ARC\0' and v==7
    for i in range(n):
        name,k,L,l,o=unpack_from('<64sIIII',b,8+80*i)
        name=name.rstrip(b'\0').decode('ascii')
        yield name,k,b[o:o+L],l,o
def read(c):
    return zlib.decompress(c) if c[:1]==b'x' else c

import numpy as np
import struct,sys
root=Path(__file__).resolve().parent
game=root/'Originals'
def resource(slot,typ=0x58a15856):
    return next(read(c) for n,k,c,l,o in arc(game/(slot+'.arc')) if k==typ and n.endswith(slot))
class Model:
    def __init__(self,slot,data=None):
        self.slot=slot
        self.d=r=resource(slot) if data is None else data
        self.nb,self.nm,self.nt=unpack_from('<3H',r,6)
        self.bo,self.go,self.to,self.mo,self.vo,self.io=unpack_from('<6I',r,36)
        self.lo=np.array(unpack_from('<3f',r,80))
        self.hi=np.array(unpack_from('<3f',r,96))
        self.mats=[r[self.to+i*128:self.to+(i+1)*128].split(b'\0')[0].decode() for i in range(self.nt)]
        self.meshes=[Mesh(self,i) for i in range(self.nm)]
    def dump(self,all=False):
        print(self.slot,self.lo,self.hi,self.nb, self.mats)
        for m in self.meshes:
            if m.lod in (1,255) or all: print(m)
class Mesh:
    def __init__(self,model,i):
        self.model=model
        self.i=i
        self.off=model.mo+48*i
        self.draw,self.n,grp,b,self.prio,self.stride,self.top,self.vi,self.vb,self.vf,self.start,self.count,self.base,self.bid,self.nw,self.cid,self.first,self.last,self.bnd=unpack_from('<HHIBBBB6IBBHHHI',model.d,self.off)
        self.g=grp&4095
        self.mi=(grp>>12)&4095
        self.mat=model.mats[self.mi]
        self.lod=grp>>24
        self.inf=b>>3
        self.ind=np.frombuffer(model.d,'<u2',self.count,model.io+2*self.start)
        self.vert=np.frombuffer(model.d,'u1',self.n*self.stride,model.vo+self.vb+self.vi*self.stride).reshape(self.n,self.stride)
        self.v=self.vert[:,:6].copy().view('<i2')/32767.*(model.hi.max()-model.lo.min())+model.lo
    def __repr__(self):
        v=self.v; a=self.ind[self.ind!=65535]
        return f'{self.i:3} {self.mat:23} {self.g:2} {self.lod:3} {self.n:4} {self.stride:2} {self.vf:08x} {self.inf} {self.top:2} {self.vi:5} {self.vb:6} {self.start:5} {self.count:4} {self.base:4} {self.bid:2} {self.nw:2} {self.first:5} {self.last:5} {self.bnd} {a.min()}-{a.max()} {v.min(0).round(1)} {v.max(0).round(1)}'
if __name__=='__main__':
    for slot in sys.argv[1:]:
        Model(slot).dump(True)
