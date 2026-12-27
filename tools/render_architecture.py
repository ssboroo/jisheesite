"""Original KHAN Residence architectural renders. No third-party media.
Run: blender -b -t 4 -P tools/render_architecture.py -- --output dist/assets/renders
Blender 4.x, Cycles CPU. The output is a set of photographic-style stills, not a complete turntable.
"""
import argparse, math, os, random, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--output", default="dist/assets/renders")
args = p.parse_args(argv)
out = os.path.abspath(args.output)
os.makedirs(out, exist_ok=True)
random.seed(428)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for mat in list(bpy.data.materials):
    bpy.data.materials.remove(mat)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 28
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6
scene.cycles.transparent_max_bounces = 4
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 91
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"

def material(name, color, metal=0, rough=.5, emission=0, texture=False):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    bs = nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Metallic"].default_value = metal
    bs.inputs["Roughness"].default_value = rough
    if "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = (*color, 1)
        bs.inputs["Emission Strength"].default_value = emission
    if texture:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 45
        noise.inputs["Detail"].default_value = 3
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .18
        bump.inputs["Distance"].default_value = .035
        m.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        m.node_tree.links.new(bump.outputs["Normal"], bs.inputs["Normal"])
    return m

bronze = material("Brushed warm bronze", (.43,.23,.095), .78, .28, texture=True)
bright = material("Polished bronze edge", (.62,.36,.15), .88, .21)
dark = material("Dark architectural core", (.065,.047,.038), .1,.5)
stone = material("Warm limestone", (.52,.42,.30), .04,.59,texture=True)
paving = material("Paving", (.31,.27,.22), .0,.66,texture=True)
grass = material("Garden ground", (.055,.088,.044), 0,.92,texture=True)
glass = material("Blue-green reflective glazing", (.15,.22,.24), .77,.15)
glass2 = material("Smoke glass", (.071,.107,.13), .72,.22)
warm = material("Occupied apartment glow", (.69,.40,.16), .25,.27,.36)
goldlight = material("Garden lantern", (1.0,.56,.17), .1,.28,4)
water = material("Reflecting water", (.045,.079,.081), .32,.085)
leaf_a = material("Leaves dark", (.08,.145,.045), .0,.83,texture=True)
leaf_b = material("Leaves light", (.13,.22,.065), .0,.78,texture=True)
bark = material("Bark", (.12,.063,.027), 0,.86,texture=True)
roofmat = material("Roof stone", (.19,.18,.14), 0,.66)

def mesh_obj(name, vertices, faces, mat):
    m = bpy.data.meshes.new(name)
    m.from_pydata(vertices, [], faces)
    m.update()
    obj = bpy.data.objects.new(name, m)
    scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    return obj

def box(name, loc, dims, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Soft edge","BEVEL")
        mod.width=bevel;mod.segments=2
        o.modifiers.new("Weighted normal","WEIGHTED_NORMAL")
    return o

def outline(w,d,r,steps=10):
    pts=[]
    for cx,cy,a in [(w/2-r,d/2-r,0),(-w/2+r,d/2-r,math.pi/2),(-w/2+r,-d/2+r,math.pi),(w/2-r,-d/2+r,1.5*math.pi)]:
        for j in range(steps+1):
            t=a+j*math.pi/(2*steps)
            pts.append((cx+r*math.cos(t),cy+r*math.sin(t)))
    return pts

def slab(name,w,d,r,z,h,mat):
    pts=outline(w,d,r)
    n=len(pts)
    v=[(x,y,z-h/2) for x,y in pts]+[(x,y,z+h/2) for x,y in pts]
    f=[tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    return mesh_obj(name,v,f,mat)

def split_edges(pts, step=.73):
    out=[]
    for i,a in enumerate(pts):
        b=pts[(i+1)%len(pts)]
        n=max(1,math.ceil(math.dist(a,b)/step))
        out.extend((a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n) for j in range(n))
    return out

# Build glazing and mullions as merged meshes, not thousands of operators.
def panel_batch(name,segments,z,mat,frame=False):
    vertices=[];faces=[]
    for a,b in segments:
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=math.hypot(dx,dy)
        if length<.001: continue
        tx,ty=dx/length,dy/length
        nx,ny=-ty,tx
        center=((a[0]+b[0])/2,(a[1]+b[1])/2)
        w=.042 if frame else length+.009
        thick=.055
        height=.87 if frame else .80
        offset=len(vertices)
        for zz in [-height/2,height/2]:
            for u,v in [(-w/2,-thick/2),(w/2,-thick/2),(w/2,thick/2),(-w/2,thick/2)]:
                vertices.append((center[0]+tx*u+nx*v,center[1]+ty*u+ny*v,z+zz))
        faces.extend(tuple(offset+j for j in face) for face in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    if vertices: return mesh_obj(name,vertices,faces,mat)

box("Ground", (0,0,-.25),(180,180,.35), grass)
box("Paved courtyard", (0,0,.05),(29,32,.14),paving, .05)
box("Garden green", (0,13.5,.12),(21,13,.1),grass)
box("Approach green", (0,-13.7,.12),(28,8,.1),grass)
slab("Tower podium",12.2,8.4,1.85,.34,.4,stone)
slab("Podium bronze band",11.9,8,1.7,.59,.14,bright)
for f in range(1,13):
    z=.58+(f-.5)*1.02
    w=9.35 if f>=11 else 10.35 if f>=9 else 11.25
    d=6.30 if f>=11 else 7.05 if f>=9 else 7.55
    slab(f"Bronze band {f}",w+.35,d+.35,1.78,z-.45,.13,bronze)
    slab(f"Edge {f}",w+.43,d+.43,1.82,z-.37,.04,bright)
    slab(f"Core {f}",w-.28,d-.28,1.48,z+.015,.76,dark)
    pts=split_edges(outline(w,d,1.6))
    batches=[[],[],[]]; frames=[]
    for k,a in enumerate(pts):
        b=pts[(k+1)%len(pts)]
        v=2 if (k*13+f*7)%17<4 else 1 if (k+f)%6==0 else 0
        batches[v].append((a,b))
        frames.append(((a[0]-.008,a[1]),(a[0]+.008,a[1])))
    for j,mat in enumerate([glass,glass2,warm]):
        panel_batch(f"Glazing {f}-{j}",batches[j],z,mat)
    panel_batch(f"Mullions {f}",frames,z,bronze,True)
    if f in [5,9,11]:
        slab(f"Terrace {f}",w+.65,d+.65,1.8,z+.51,.08,bronze)
slab("Roof cap",9.8,6.7,1.65,12.96,.22,bronze)
slab("Roof stone",8.85,5.9,1.4,13.12,.18,roofmat)
slab("Penthouse",4.4,2.65,.62,13.45,.72,stone)
slab("Penthouse cap",4.65,2.9,.73,13.87,.12,bronze)
slab("Canopy",5.6,2.9,.72,1.63,.12,bright).location.y=-4.1
for x in [-2.3,2.3]:
    box("Entrance pillar",(x,-5,1.0),(.15,.15,1.24),bronze,.02)
box("Entrance glazing",(0,-3.83,1.0),(3.1,.08,1.45),glass)
for i in range(4):
    box("Entrance frame",(-1.5+i, -3.89,1.0),(.04,.06,1.45),bright)

def cylinder(name,loc,r,depth,mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=depth,location=loc)
    o=bpy.context.object;o.name=name;o.data.materials.append(mat);return o

cylinder("Forecourt foundation",(0,-12,.19),4.0,.18,stone)
cylinder("Forecourt brass basin",(0,-12,.33),3.35,.25,bronze)
cylinder("Round water mirror",(0,-12,.47),3.15,.04,water)
box("Rear pool stone",(0,11.0,.18),(4.3,12.1,.24),stone,.04)
box("Rear reflecting water",(0,11.0,.33),(3.86,11.7,.04),water)
for i in range(9):
    a=2*math.pi*i/9
    x,y=2.0*math.cos(a),-12+2.0*math.sin(a)
    cylinder("Fountain spout",(x,y,.53),.055,.13,bright)
for side in [-1,1]:
    for i in range(9):
        x,y=side*2.8,5.6+i*1.34
        box("Garden lantern post",(x,y,.57),(.10,.10,.88),dark)
        box("Lantern",(x,y,1.04),(.20,.20,.13),goldlight,.02)
        if i%2==0:
            l=bpy.data.lights.new("Garden glow","POINT");l.energy=14;l.color=(1,.65,.30);l.shadow_soft_size=.25
            o=bpy.data.objects.new("Garden light",l);scene.collection.objects.link(o);o.location=(x,y,1.16)
for i in range(10):
    for side in [-1,1]:
        x=side*(5.8+random.random()*1.1);y=-9+i*2.1
        box("Planter",(x,y,.25),(1.10,.85,.38),stone,.06)

# Instanced foliage clusters use shared low-poly geometry.
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1)
proto=bpy.context.object;leaf_mesh=proto.data;leaf_mesh.materials.append(leaf_a)
bpy.data.objects.remove(proto,do_unlink=True)
def crown(loc,scale,mat=None):
    o=bpy.data.objects.new("Foliage",leaf_mesh);scene.collection.objects.link(o);o.location=loc;o.scale=scale
    o.rotation_euler=(random.random(),random.random(),random.random())
    if mat:
        o.material_slots[0].link="OBJECT";o.material_slots[0].material=mat
    return o
def tree(x,y,s=1):
    cylinder("Tree trunk",(x,y,.66*s),.075*s,1.32*s,bark)
    for j in range(11):
        a=random.uniform(0,math.tau);rr=random.uniform(.05,.64)*s
        crown((x+math.cos(a)*rr,y+math.sin(a)*rr,(1.6+random.uniform(-.3,.75))*s),(.52*s,.48*s,.70*s),leaf_a if j%3 else leaf_b)
for side in [-1,1]:
    for i in range(10):
        tree(side*(11.8+random.uniform(-.4,.4)),-12+i*2.75,random.uniform(.85,1.3))
    for i in range(6):
        tree(side*(5.9+random.uniform(-.4,.4)),6+i*1.9,random.uniform(.63,.95))
for i in range(7):
    tree(-9+i*3,16.4,random.uniform(.9,1.3))
for f in [5,9,11]:
    z=.58+(f-.5)*1.02+.80
    for j in range(5): crown((-3.0+j*1.45,-2.9,z),(.26,.26,.28),leaf_b)
for j in range(6): crown((-3.5+j*1.4,-2.3,13.52),(.30,.28,.35),leaf_b)
# Original distant mountain silhouettes, broad ridges behind the site.
for ring,r in enumerate([42,63]):
    v=[];faces=[];N=100
    for i in range(N+1):
        a=math.tau*i/N;h=3.4+2.5*(math.sin(a*3+.7)+1)+1.1*(math.sin(a*8+ring)+1)
        v += [(math.cos(a)*(r-9),math.sin(a)*(r-9),0),(math.cos(a)*r,math.sin(a)*r,h+ring*2),(math.cos(a)*(r+14),math.sin(a)*(r+14),0)]
        if i<N:
            k=i*3;faces.extend([(k,k+1,k+4,k+3),(k+1,k+2,k+5,k+4)])
    mesh_obj("Distant mountain ridge",v,faces,material("Mountain "+str(ring),(.115+.04*ring,.14+.035*ring,.115+.04*ring),0,.95))

world=bpy.data.worlds.new("Golden-hour world")
scene.world=world;world.use_nodes=True
nodes=world.node_tree.nodes;nodes.clear()
outnode=nodes.new("ShaderNodeOutputWorld");bg=nodes.new("ShaderNodeBackground");sky=nodes.new("ShaderNodeTexSky")
sky.sky_type="NISHITA";sky.sun_elevation=math.radians(7);sky.sun_rotation=math.radians(218);sky.sun_disc=True
sky.air_density=1.0;sky.dust_density=1.6;sky.ozone_density=1.0
bg.inputs["Strength"].default_value=.45
world.node_tree.links.new(sky.outputs["Color"],bg.inputs["Color"]);world.node_tree.links.new(bg.outputs[0],outnode.inputs[0])
sun=bpy.data.lights.new("Low warm sun","SUN");sun.energy=2.3;sun.angle=math.radians(4);sun.color=(1,.68,.40)
sunobj=bpy.data.objects.new("Golden sun",sun);scene.collection.objects.link(sunobj);sunobj.rotation_euler=(math.radians(75),math.radians(-20),math.radians(-55))
fill=bpy.data.lights.new("Soft skylight","AREA");fill.energy=1050;fill.shape="DISK";fill.size=18;fill.color=(.66,.77,1)
fillobj=bpy.data.objects.new("Soft fill",fill);scene.collection.objects.link(fillobj);fillobj.location=(9,-10,19);fillobj.rotation_euler=(Vector((0,0,5))-fillobj.location).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.cameras.new("Architectural camera");obj=bpy.data.objects.new("Camera",cam);scene.collection.objects.link(obj);scene.camera=obj
cam.clip_end=220;cam.lens=38

def render(name,location,target,dimensions,shift=0,lens=38):
    obj.location=location
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
    cam.lens=lens;cam.shift_x=shift
    scene.render.resolution_x,scene.render.resolution_y=dimensions
    scene.render.filepath=os.path.join(out,name+".jpg")
    print("Rendering",name,flush=True)
    bpy.ops.render.render(write_still=True)

render("hero",(15,-27,8.6),(0,-.8,6.3),(1600,1000),-.16,38)
render("architecture",(13,-19,9.5),(0,0,7.3),(1000,1250),0,48)
sky.sun_elevation=math.radians(2);bg.inputs["Strength"].default_value=.20
sun.energy=.9
warm.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value=1.35
render("garden",(4,22,3.6),(0,1.5,5.3),(1000,1250),0,35)
print("Generated original KHAN architecture renders:", out, flush=True)
