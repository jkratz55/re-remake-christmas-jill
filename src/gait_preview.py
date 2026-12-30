"""Play a walk and run cycle read from the packaged character in two Blender poses."""
from pathlib import Path
import sys,bpy,math
from mathutils import Vector, Quaternion
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gait import *

def rotation(t,d,n):
    if t[0]==6:return unpack6(d,t,n)
    if t[0]==14:
        key=[int.from_bytes(d[j:j+6],'little') for j in range(t[6],t[6]+t[5],6)]
        mul,bias=np.frombuffer(d,'<f4',8,t[11]).reshape(2,4)
        q=np.array([[a&2047, (a>>11&31)*64+(a>>16&63), (a>>22&1023)*2+(a>>32&1), a>>33&2047] for a in key])/2047*mul+bias
        require(np.max(abs(q[0]-t[7:11]))<.001,'Unexpected clavicle rotation')
        q=interp(q,[a>>44 for a in key],n)
        return q/np.linalg.norm(q,axis=1,keepdims=True)
    if t[0] in (11,12,13):
        u=np.frombuffer(d,'<u4',t[5]//4,t[6])
        mul,bias=np.frombuffer(d,'<f4',8,t[11]).reshape(2,4)
        a=t[0]-11
        q=np.tile(bias,(len(u),1)).astype(float)
        q[:,a]+=(u&16383)/16383*mul[a]
        q[:,3]+=((u>>14)&16383)/16383*mul[3]
        q=interp(q,u>>28,n)
        require(np.max(abs(q[0]-t[7:11]))<.001,'Unexpected hinge')
        return q/np.linalg.norm(q,axis=1,keepdims=True)
    # IDs 25 and 26 are unused by this costume.
    require(t[0]==2 or t[3] in (25,26),'Unexpected preview rotation')
    return np.tile(t[7:11],(n,1))

scene=bpy.context.scene
d=next(read(c) for nm,k,c,l,o in arc(PACKAGE/'pl'/'pl01.arc') if k==LMT and nm==COMMON)
scene.frame_start=1;scene.frame_end=950
scene.render.fps=30
scene.render.fps_base=1
scene.frame_set(1)
for num,name,title,x,angle in [(81,'Pose','Walk',-.438,18),(82,'Back view','Run',.438,39)]:
    obj=bpy.data.objects[name]
    obj.name=title
    obj.location.x=x;obj.rotation_euler.z=math.radians(angle)
    _,off,n,loop,tracks=next(c for c in clips(d) if c[0]==num)
    for bone in obj.pose.bones:
        bone.rotation_mode='QUATERNION'
        ident=int(bone.name.split()[1])
        t=unique(tracks,ident)[1];q=rotation(t,d,n)
        # The studio rig's local X,Y,Z axes correspond to the game's rest axes.
        for i in range(n+1):
            a,b,c,w=q[i%n]
            bone.rotation_quaternion=Quaternion((w,a,b,c))
            bone.keyframe_insert(data_path='rotation_quaternion',frame=i+1,group=bone.name)
    rootbone=obj.pose.bones['Joint 000']
    p=root_loc(d,unique(tracks,0,1)[1],n)
    rest=np.array([0,109.507,0])
    for i in range(n+1):
        rootbone.location=(p[i%n]-rest)*.01
        rootbone.keyframe_insert(data_path='location',frame=i+1,group=rootbone.name)
    obj.animation_data.action.name=title+' | Joint 024 secondary motion'
    action=obj.animation_data.action
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for f in bag.fcurves:
                    for point in f.keyframe_points:point.interpolation='LINEAR'
                    f.modifiers.new('CYCLES')
    print(title,n,'frames, maximum chest pitch',round(np.rad2deg(abs(rotation(unique(tracks,24)[1],d,n)[:,0]).max()*2),2))
scene.camera.data.ortho_scale=2.25
scene.camera.location=(0,-6.2,1.38)
scene.camera.rotation_euler=(Vector((0,0,.93))-scene.camera.location).to_track_quat('-Z','Y').to_euler()
scene.frame_set(6)
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=bpy.data.objects['Run']
scene.render.resolution_x=990;scene.render.resolution_y=900
scene.cycles.samples=6
scene.render.filepath='//Details/Walk and run.png'
if 'save' in sys.argv:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Jill - Walk and Run.blend'))
if 'test' in sys.argv:
    bpy.ops.render.render(write_still=True)
