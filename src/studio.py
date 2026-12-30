"""Blender background renderer and rigged preview, reading the packed files."""
import bpy,sys,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import *
(root/'Details').mkdir(exist_ok=True)
opt=sys.argv[sys.argv.index('--')+1:]
slot=opt[0] if opt else 'pl01'
fp=dest/(slot+'.arc')
m=Model(slot,next(read(c) for n,k,c,l,o in arc(fp) if k==0x58a15856 and n.endswith(slot)))
tex=texfiles(fp=fp)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=7 if 'draft' in opt else 28
sc.cycles.max_bounces=4
sc.cycles.use_denoising=True
sc.cycles.transparent_max_bounces=12
sc.render.resolution_x=900 if 'draft' in opt else 1650
sc.render.resolution_y=840 if 'draft' in opt else 1500
sc.render.resolution_percentage=100
sc.view_settings.view_transform='Khronos PBR Neutral'
sc.view_settings.look='None'
sc.view_settings.exposure=-.93
sc.render.image_settings.file_format='PNG'
sc.render.filepath=str(root/('Winter '+slot+(' test.png' if 'draft' in opt else '.png')))
sc.world=bpy.data.worlds.new('Daylight')
sc.world.use_nodes=True
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.47,.60,.75,1)
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.67
def conv(t):
    x,y,z=t;return Vector((x,-z,y))*.01
def look(ob,tar):ob.rotation_euler=(Vector(tar)-ob.location).to_track_quat('-Z','Y').to_euler()
def light(name,pos,power,size,color):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
    ob=bpy.data.objects.new(name,data);sc.collection.objects.link(ob);ob.location=pos;look(ob,(0,0,1))
light('Key',(-2.5,-3.4,3.8),530,3,(1,.91,.8))
light('Edge',(1.4,1.3,3.1),560,2,(.75,.91,1))
light('Fill',(2.2,-3.6,2.4),265,2,(.83,.94,1))
cache={}
def mat(nm):
    if nm in cache:return cache[nm]
    data=unpack_tex(tex[nm+'_BM'])[::-1]
    h,w=data.shape[:2]
    im=bpy.data.images.new(nm,width=w,height=h,alpha=True)
    im.colorspace_settings.name='sRGB'
    if nm not in ('hairall','matuge'):data[:,:,3]=255
    im.pixels.foreach_set(np.ascontiguousarray(data,dtype='f').ravel()/255)
    im.update();im.pack()
    material=bpy.data.materials.new(nm)
    material.use_nodes=True
    tree=material.node_tree
    ps=tree.nodes.get('Principled BSDF')
    ps.inputs['Roughness'].default_value=.9 if nm=='cap' else .64 if nm!='eye' else .21
    if nm in ('body','leg','cap'):ps.inputs['Specular IOR Level'].default_value=.19
    tx=tree.nodes.new('ShaderNodeTexImage');tx.image=im;tx.location=(-390,300)
    tree.links.new(tx.outputs['Color'],ps.inputs['Base Color'])
    if nm in ('hairall','matuge'):tree.links.new(tx.outputs['Alpha'],ps.inputs['Alpha'])
    cache[nm]=material;return material
rig=bpy.data.armatures.new('Jill | original joint centres')
arm=bpy.data.objects.new('Pose',rig);sc.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm
bpy.ops.object.mode_set(mode='EDIT')
bone_names=[]
for i in range(m.nb):
    bnum,parent=unpack_from('<BB',m.d,m.bo+i*24)
    bn='Joint %03d'%bnum
    bone_names.append(bn)
    inv=np.frombuffer(m.d,'<f4',16,m.bo+m.nb*24+(m.nb+i)*64).reshape(4,4)
    world=m.lo-inv[3,:3]
    b=rig.edit_bones.new(bn);b.head=conv(world);b.tail=b.head+Vector((0,0,.035))
    if parent!=255:b.parent=rig.edit_bones[bone_names[parent]]
bpy.ops.object.mode_set(mode='OBJECT')
arm.show_in_front=False
preview={}
if 'export' in opt:
    list(generate(Model(slot),preview))
for a in m.meshes:
    if a.g not in [0,10,30] or a.top&128 or a.mi==1 or a.mi==5:continue
    name={0:'hairall',2:'face',3:'face',4:'eye',6:'matuge',7:'leg',8:'cap',17:'hand',18:'hand'}.get(a.mi)
    if name is None:name=a.mat.split('__')[-1]
    start={20:16,24:16,64:20,28:20,36:24}[a.stride]
    uv=a.vert[:,start:start+4].copy().view('<f2').astype(float)
    faces=a.ind.astype(int).reshape(-1,3)-a.vi
    match='__'+name
    if match in preview:
        tags,ref=preview[match]
        assert np.array_equal(ref,faces)
    else:tags=np.full(len(faces),a.mat,dtype='U56')
    fulluv=uv
    allfaces=faces
    for label in np.unique(tags):
        idsrc,faces=np.unique(allfaces[tags==label].ravel(),return_inverse=True)
        faces=faces.reshape(-1,3)
        objmesh=bpy.data.meshes.new(str(label))
        objmesh.from_pydata([conv(p) for p in a.v[idsrc]],[],faces.tolist())
        objmesh.update()
        ob=bpy.data.objects.new('%02d  '%a.i+str(label), objmesh)
        sc.collection.objects.link(ob);ob.parent=arm
        ob.data.materials.append(mat(name))
        l=objmesh.uv_layers.new(name='UVMap')
        uv=fulluv[idsrc].copy()
        uv[:,1]=1-uv[:,1]
        l.data.foreach_set('uv',uv[faces.ravel()].astype('f').ravel())
        objmesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
        norm=unit(a.vert[idsrc,8:11]/127.-1)
        objmesh.normals_split_custom_set_from_vertices(np.column_stack([norm[:,0],-norm[:,2],norm[:,1]]).tolist())
        if a.stride==24:
            ids=a.vert[idsrc,20:24].copy().view('<f2').astype(int)
            w=a.vert[idsrc,6:8].copy().view('<i2').ravel()/32767.
            vals=np.column_stack([w,1-w])
        elif a.stride==20:
            ids=a.vert[idsrc,6:8].copy().view('<u2').astype(int)
            vals=np.ones_like(ids)
        else:
            ids=np.full((len(idsrc),1),4);vals=np.ones_like(ids)
        groups={i:ob.vertex_groups.new(name=bone_names[i]) for i in np.unique(ids) if i<m.nb}
        for i,(indices,weights) in enumerate(zip(ids,vals)):
            for j,w in zip(indices,weights):
                if w>0 and j in groups: groups[j].add([i],float(w),'ADD')
        md=ob.modifiers.new('Pose','ARMATURE');md.object=arm
def drop(arm,ang):
    for num in [6,7,11,12]:
        b=arm.pose.bones['Joint %03d'%num];b.rotation_mode='XYZ'
        b.rotation_euler[2]=math.radians((1 if num<10 else -1)*ang*(.55 if num in [6,11] else 1))
drop(arm,70)
arm.location=(-.435,0,0);arm.rotation_euler.z=math.radians(18)
rear=arm.copy();rear.data=rig.copy();sc.collection.objects.link(rear);rear.name='Back view'
for o in list(arm.children):
    dup=o.copy();dup.parent=rear;sc.collection.objects.link(dup);dup.modifiers[0].object=rear
rear.location=(.435,0,0);rear.rotation_euler.z=math.radians(104 if 'side' in opt else 156)
if 'stride' in opt:
    from mathutils import Matrix
    for obj,t in ((arm,1.),(rear,-1.)):
        for num,deg in [(23,-29*t),(19,29*t),(24,17 if t==1 else 35),(20,17 if t==-1 else 35),(7,-44*t),(13,32*t)]:
            bone=obj.pose.bones[bone_names[num]]
            bone.rotation_mode='QUATERNION'
            bone.rotation_quaternion=(Matrix.Rotation(math.radians(deg),3,'X')@bone.rotation_quaternion.to_matrix()).to_quaternion()
    rear.rotation_euler.z=math.radians(108)
    arm.rotation_euler.z=math.radians(-20)
    sc.render.filepath=str(root/'Details'/'Stride test.png')
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0))
floor=bpy.context.object;floor.name='Studio floor'
ma=bpy.data.materials.new('Pale grey');ma.diffuse_color=(.40,.51,.57,1);floor.data.materials.append(ma)
bpy.ops.object.camera_add(location=(0,-6.2,1.89))
cam=sc.camera=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=2.22
look(cam,(0,0,.929))
if 'close' in opt:
    sc.render.filepath=str(root/'Details'/'Hoodie.png')
    cam.location=(0,-6.2,1.36);cam.data.ortho_scale=1.04;look(cam,(0,0,1.23))
    arm.location.x=-.256; rear.location.x=.256
    arm.rotation_euler.z=math.radians(9);rear.rotation_euler.z=math.radians(166)
if 'hat' in opt:
    cam.location=(0,-6.2,1.83);cam.data.ortho_scale=1.05
    look(cam,(0,0,1.555))
    arm.location.x=-.245;rear.location.x=.245
    arm.rotation_euler.z=math.radians(12)
    rear.rotation_euler.z=math.radians(154)
    sc.render.filepath=str(root/'Details'/'Hoodie and hat.png')
if 'fit' in opt:
    cam.location=(-.435,-5,1.17);cam.data.ortho_scale=.52;look(cam,(-.435,0,1.15))
    arm.rotation_euler.z=math.radians(3)
    sc.render.filepath=str(root/'Details'/'Navel ring.png')
if 'feet' in opt:
    cam.location=(1,-4,1.8);cam.data.ortho_scale=.65;look(cam,(-.42,0,.21))
    sc.render.filepath=str(root/'Details'/'Boots.png')
if 'export' in opt:
    for screen in bpy.data.screens:
        if screen.name!='Layout':continue
        for area in screen.areas:
            if area.type!='VIEW_3D':continue
            view=area.spaces.active
            view.shading.type='MATERIAL'
            view.overlay.show_overlays=False
            view.region_3d.view_perspective='CAMERA'
            view.region_3d.view_camera_zoom=3
            view.region_3d.view_location=(0,0,.93)
            view.region_3d.view_distance=2.6
    bpy.ops.object.select_all(action='DESELECT')
    active=next(o for o in arm.children if o.name.endswith('Tartan skirt and belt'))
    active.select_set(True);bpy.context.view_layer.objects.active=active

    sc.render.filepath='//'+'Winter '+slot+'.png'
    sc.render.use_file_extension=True
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Jill - Christmas Hoodie.blend'))
bpy.ops.render.render(write_still=True)
