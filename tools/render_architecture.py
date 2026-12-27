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
p.add_argument("--mode", choices=['stills','sequence','details','licensed-exterior'], default='stills')
p.add_argument("--assets-dir", default="tools/real-assets")
p.add_argument("--shard", type=int, default=0)
p.add_argument("--shards", type=int, default=1)
args = p.parse_args(argv)
real_exterior = args.mode == 'licensed-exterior'
asset_dir = os.path.abspath(args.assets_dir)
out = os.path.abspath(args.output)
os.makedirs(out, exist_ok=True)
random.seed(428)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for mat in list(bpy.data.materials):
    bpy.data.materials.remove(mat)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
# Ubuntu's Blender build has no OpenImageDenoiser. Avoid a hard failure.
scene.cycles.use_denoising = False
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = .045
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
if real_exterior:
    # Import the licensed architectural mesh instead of drawing a primitive tower.
    from mathutils import Matrix
    before=set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(asset_dir,"building.glb"))
    imported=list(set(scene.objects)-before)
    meshes=[o for o in imported if o.type=="MESH"]
    if not meshes: raise RuntimeError("GLB contains no mesh")
    bpy.context.view_layer.update()
    points=[o.matrix_world @ Vector(corner) for o in meshes for corner in o.bound_box]
    lo=Vector(tuple(min(v[i] for v in points) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in points) for i in range(3)))
    dims=hi-lo
    if not (dims.z>0 and dims.x>0 and dims.y>0): raise RuntimeError("Invalid GLB bounds")
    # Keep the same site and camera coordinate system used by the 12-storey demo.
    factor=13.8/dims.z
    center=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    parent=bpy.data.objects.new("Licensed 12-storey residence",None)
    scene.collection.objects.link(parent)
    roots=[o for o in imported if o.parent not in imported]
    for obj in roots:
        world_matrix=obj.matrix_world.copy()
        obj.parent=parent
        obj.matrix_world=world_matrix
    parent.matrix_world=Matrix.Scale(factor,4) @ Matrix.Translation(-center)
    bpy.context.view_layer.update()
    print("IMPORTED LICENSED GLB",len(meshes),"mesh objects;",sum(len(x.data.polygons) for x in meshes),"polygons; original dimensions:",tuple(dims),flush=True)
    # Preserve authored base colour and textures. Refine identifiable glazing.
    imported_materials=set(m for o in meshes for m in o.data.materials if m)
    luminous=[]
    for m in imported_materials:
        m.use_nodes=True
        bs=next((n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
        if not bs: continue
        label=m.name.lower()
        if any(x in label for x in ("glass","glaz","window")):
            if not bs.inputs["Roughness"].is_linked:
                bs.inputs["Roughness"].default_value=.18
            if not bs.inputs["Metallic"].is_linked:
                bs.inputs["Metallic"].default_value=.38
            if "Emission Color" in bs.inputs and not bs.inputs["Emission Color"].is_linked:
                bs.inputs["Emission Color"].default_value=(.48,.29,.13,1)
                luminous.append(bs)
        elif not bs.inputs["Roughness"].is_linked:
            bs.inputs["Roughness"].default_value=max(.33,bs.inputs["Roughness"].default_value)
    # Actual photographed pavement maps from Poly Haven, in world-space scale.
    nodes=paving.node_tree.nodes;links=paving.node_tree.links
    bs=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
    coord=nodes.new("ShaderNodeTexCoord")
    anchor=bpy.data.objects.new("PBR world coordinate reference",None);scene.collection.objects.link(anchor)
    coord.object=anchor
    mapping=nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value=(1.65,1.65,1.65)
    links.new(coord.outputs["Object"],mapping.inputs["Vector"])
    for fname,slot,space in [("pavement-color.jpg","Base Color","sRGB"),("pavement-rough.jpg","Roughness","Non-Color"),("pavement-normal.jpg","Normal","Non-Color")]:
        tex=nodes.new("ShaderNodeTexImage")
        tex.image=bpy.data.images.load(os.path.join(asset_dir,fname),check_existing=True)
        tex.image.colorspace_settings.name=space
        tex.projection="BOX";tex.projection_blend=.12
        links.new(mapping.outputs["Vector"],tex.inputs["Vector"])
        if slot=="Normal":
            normal=nodes.new("ShaderNodeNormalMap")
            normal.inputs["Strength"].default_value=.27
            links.new(tex.outputs["Color"],normal.inputs["Color"])
            links.new(normal.outputs["Normal"],bs.inputs["Normal"])
        else: links.new(tex.outputs["Color"],bs.inputs[slot])
else:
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
if real_exterior:
    env=nodes.new("ShaderNodeTexEnvironment")
    env.image=bpy.data.images.load(os.path.join(asset_dir,"sunset.hdr"),check_existing=True)
    world.node_tree.links.new(env.outputs["Color"],bg.inputs["Color"])
    scene.cycles.max_bounces=8
    scene.cycles.glossy_bounces=4
    scene.cycles.transparent_max_bounces=8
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

def illumination(night=False):
    sky.sun_elevation=math.radians(2 if night else 7)
    bg.inputs["Strength"].default_value=.13 if night else .45
    sun.energy=.20 if night else 2.3
    fill.energy=420 if night else 1050
    warm.node_tree.nodes.get("Principled BSDF").inputs["Emission Strength"].default_value=1.55 if night else .36
    if real_exterior:
        bg.inputs["Strength"].default_value=.12 if night else .65
        sun.energy=.08 if night else 1.3
        for bs in luminous: bs.inputs["Emission Strength"].default_value=.65 if night else .035

def arc(i,n,r,center=(0,0),height=7.8,offset=.38):
    a=offset+math.tau*i/n
    return (center[0]+r*math.sin(a),center[1]-r*math.cos(a),height)

# A separate original cutaway scene for each apartment; dimensions are conceptual.
exterior=set(scene.objects)
interior=[]
def apartment(kind):
    for o in interior: bpy.data.objects.remove(o,do_unlink=True)
    interior.clear()
    for o in exterior:
        if o.type=="MESH" or (o.type=="LIGHT" and o not in [sunobj,fillobj]):
            o.hide_render=True
    before=set(scene.objects)
    w,d=[(7.2,6.3),(9.0,7.4),(11.2,8.5)][kind-1]
    n=kind
    oak=material("Oak "+str(kind),(.36,.21,.115),0,.58,texture=True)
    cream=material("Ivory "+str(kind),(.66,.56,.42),0,.72,texture=True)
    walnut=material("Walnut "+str(kind),(.17,.085,.036),0,.47,texture=True)
    textile=material("Linen "+str(kind),(.48,.47,.37),0,.86,texture=True)
    green=material("Olive upholstery "+str(kind),(.24,.28,.17),0,.8,texture=True)
    marble=material("Light stone "+str(kind),(.58,.52,.43),0,.26,texture=True)
    box("Apartment floor",(0,0,-.13),(w,d,.25),oak,.05)
    def wall(name,x,y,ww,dd):
        box(name,(x,y,.74),(ww,dd,1.48),cream,.025)
    wall("Back wall",0,d/2,w,.14);wall("Left wall",-w/2,0,.14,d);wall("Right wall",w/2,0,.14,d)
    roomw=(w-1.65)/n
    for j in range(n):
        x=-w/2+roomw*(j+.5)
        y=d/2-1.18
        bw=min(1.48,roomw-.35)
        box("Bed frame",(x,y,.18),(bw,1.94,.35),walnut,.06)
        box("Mattress",(x,y,.42),(bw-.05,1.86,.18),cream,.08)
        box("Duvet",(x,y-.25,.54),(bw-.10,1.20,.085),textile,.05)
        for dx in [-.23,.23]:box("Pillow",(x+dx*bw,y+.63,.56),(bw*.39,.43,.12),cream,.09)
        box("Headboard",(x,y+.94,.49),(bw,.12,.77),walnut,.04)
        if j>0:wall("Room divider",-w/2+j*roomw,d/2-d*.23,.12,d*.46)
        wall("Room front",x-roomw*.16,d/2-d*.47,roomw*.64,.12)
    bx=w/2-.81
    wall("Bath divider",bx-.81,d/2-d*.23,.12,d*.46)
    box("Bath tile",(bx,d/2-d*.23,.013),(1.45,d*.44,.035),marble)
    box("Bathtub",(bx+.25,d/2-1.05,.28),(.73,1.56,.54),cream,.16)
    box("Bath inner",(bx+.25,d/2-1.05,.54),(.52,1.30,.04),glass2,.10)
    lx=-w*.21;ly=-d*.28
    cylinder("Round living rug",(lx,ly,.025),1.27,.025,marble)
    for j in range(10):
        a=math.pi*.15+j*math.pi*1.45/9
        x=lx+math.cos(a)*1.22;y=ly+math.sin(a)*1.22
        seat=box("Curved lounge seat",(x,y,.22),(.53,.64,.36),green,.13);seat.rotation_euler.z=a+math.pi/2
        back=box("Curved lounge back",(lx+math.cos(a)*1.49,ly+math.sin(a)*1.49,.47),(.57,.20,.42),green,.09);back.rotation_euler.z=a+math.pi/2
    cylinder("Round coffee table",(lx,ly,.36),.45,.10,walnut)
    cylinder("Coffee table leg",(lx,ly,.18),.12,.30,bronze)
    kx=w/2-.53
    box("Kitchen cabinet",(kx,-d*.25,.44),(.85,2.6,.88),walnut,.04)
    box("Stone kitchen counter",(kx,-d*.25,.93),(.93,2.64,.10),marble,.03)
    box("Cooktop",(kx,-d*.25-.48,1.0),(.59,.50,.028),glass2,.03)
    tx=w*.16;ty=-d*.28
    box("Dining table",(tx,ty,.75),(1.1,.84,.09),walnut,.07)
    for dy in [-.65,.65]:box("Dining chair",(tx,ty+dy,.43),(.44,.43,.16),textile,.08)
    for x in [-w/2+.5,w/2-.5]:
        cylinder("Terrace planter",(x,-d/2+.3,.16),.25,.30,stone)
        crown((x,-d/2+.3,.46),(.27,.27,.39),leaf_b)
    for i in range(math.ceil(w)):
        box("Glass railing post",(-w/2+.3+i,-d/2,.24),(.045,.05,.45),bronze)
    box("Terrace top rail",(0,-d/2,.48),(w,.045,.05),bright)
    if kind==3:
        cylinder("Spa bath",(w*.24,d*.12,.30),.56,.51,cream)
        cylinder("Spa water",(w*.24,d*.12,.57),.44,.025,water)
    # Neutral studio base under the open-top home.
    box("Studio floor",(0,0,-.38),(75,75,.2),dark)
    interior.extend(set(scene.objects)-before)

def restore_exterior():
    for o in interior: bpy.data.objects.remove(o,do_unlink=True)
    interior.clear()
    for o in exterior: o.hide_render=False

if args.mode=="stills":
    illumination(False)
    render("hero",(15,-27,8.6),(0,-.8,6.3),(1600,1000),-.16,38)
    render("architecture",(13,-19,9.5),(0,0,7.3),(1000,1250),0,48)
    render("garden",(4,22,3.6),(0,1.5,5.3),(1000,1250),0,35)
    illumination(True)
    render("night",(15,-27,8.6),(0,-.8,6.3),(1600,1000),-.16,38)
    render("hall",(1,16,2.1),(0,1,2.8),(1400,900),0,32)
    for k in range(1,4):
        apartment(k)
        illumination(False)
        render("plan-"+str(k),(0,-.01,15),(0,0,0),(1000,1000),0,43)
    restore_exterior()
elif args.mode=="licensed-exterior":
    # Publish only after all exterior images share the same licensed mesh.
    tasks=[]
    for i in range(36):
        for night in [False,True]: tasks.append(("tower-"+("night" if night else "gold")+"-"+f"{i:02d}",arc(i,36,27,height=8.3),(0,0,6.2),(1280,800),0,38,night))
    for i in range(24):
        a=-.65+1.3*i/23
        for night in [False,True]: tasks.append(("garden-"+("night" if night else "gold")+"-"+f"{i:02d}",(math.sin(a)*20,math.cos(a)*20,4.6),(0,7,4.3),(1280,800),0,37,night))
    for i in range(14):
        for night in [False,True]: tasks.append(("walk-"+("night" if night else "gold")+"-"+f"{i:02d}",(1.1,22-15*i/13,1.95),(0,0,2.3),(1280,800),0,32,night))
    tasks += [("hero",(15,-27,8.6),(0,-.8,6.3),(1920,1200),-.16,38,False),("night",(15,-27,8.6),(0,-.8,6.3),(1920,1200),-.16,38,True),("architecture",(13,-19,9.5),(0,0,7.3),(1200,1500),0,48,False),("garden",(4,22,3.6),(0,1.5,5.3),(1200,1500),0,35,False),("hall",(1,16,2.1),(0,1,2.8),(1600,1000),0,32,True)]
    assert len(tasks)==153
    for i,(name,loc,target,dims,shift,lens,night) in enumerate(tasks):
        if i%args.shards!=args.shard: continue
        scene.cycles.samples=64 if name in ["hero","night","architecture","garden","hall"] else 32
        scene.cycles.adaptive_threshold=.045 if scene.cycles.samples==64 else .06
        illumination(night)
        render(name,loc,target,dims,shift,lens)
elif args.mode=="sequence":
    # 110 distinct camera positions, each in golden hour and night.
    # 36 tower + 24 garden + 36 home + 14 walk = 110 positions.
    tasks=[]
    for i in range(36):
        tasks.append(("tower",i,arc(i,36,27,height=8.3),(0,0,6.2),0,38))
    for i in range(24):
        a=-.65+1.3*i/23
        tasks.append(("garden",i,(math.sin(a)*20,math.cos(a)*20,4.6),(0,7.0,4.3),0,37))
    for k in range(1,4):
        for i in range(12):
            tasks.append(("home-"+str(k),i,arc(i,12,11.5,height=10.0),(0,0,.1),k,42))
    for i in range(14):
        tasks.append(("walk",i,(1.1,22-15*i/13,1.95),(0,0,2.3),0,32))
    assert len(tasks)==110
    scene.cycles.samples=24
    scene.cycles.adaptive_threshold=.065
    current=0
    for index,(group,i,loc,look,kind,lens) in enumerate(tasks):
        if index % args.shards != args.shard: continue
        if kind!=current:
            if kind: apartment(kind)
            else: restore_exterior()
            current=kind
        for night in [False,True]:
            illumination(night)
            render(group+"-"+("night" if night else "gold")+"-"+f"{i:02d}",loc,look,(960,600),0,lens)
    restore_exterior()
else:
    # Detailed original room views. Each camera has a second position and two
    # lighting states. Material images are original close-up renders.
    scene.cycles.samples=40
    scene.cycles.adaptive_threshold=.045
    jobs=[]
    for kind in [1,2,3]:
        keys=["living","kitchen","primary"]+(["second"] if kind>=2 else [])+(["third"] if kind==3 else [])+["terrace","bath"]+(["spa"] if kind==3 else [])
        for key in keys:
            for angle in [0,1]:
                for night in [False,True]:
                    jobs.append((kind,key,angle,night))
    assert len(jobs)==76
    current=0
    for ix,(kind,key,angle,night) in enumerate(jobs):
        if ix % args.shards != args.shard: continue
        if current!=kind:
            apartment(kind)
            current=kind
        w,d=[(7.2,6.3),(9.0,7.4),(11.2,8.5)][kind-1]
        if key=="living":
            target=(-w*.21,-d*.28,.35)
        elif key=="kitchen":
            target=(w/2-.53,-d*.25,.72)
        elif key in ["primary","second","third"]:
            j=["primary","second","third"].index(key)
            target=(-w/2+(w-1.65)/kind*(j+.5),d/2-1.18,.45)
        elif key=="terrace":
            target=(-w/2+.5,-d/2+.35,.42)
        elif key=="bath":
            target=(w/2-.56,d/2-1.05,.45)
        else:
            target=(w*.24,d*.12,.42)
        tx,ty,tz=target
        # Elevated architectural detail cameras stay clear of cutaway walls.
        dx,dy=(2.8,-3.6) if angle==0 else (-2.8,-3.2)
        if key in ["kitchen","bath"]: dx=-2.9 if angle==0 else -1.4
        if key=="terrace": dx=2.8 if angle==0 else 3.1;dy=-2.8 if angle==0 else 1.2
        loc=(tx+dx,ty+dy,3.8 if key!="living" else 3.35)
        illumination(night)
        render("room-"+str(kind)+"-"+key+"-"+("night" if night else "gold")+"-"+str(angle),loc,target,(1280,800),0,49)
    if args.shard==0:
        restore_exterior()
        illumination(False)
        render("material-bronze",(10,-12,4.5),(4.9,-3.4,4.6),(900,1200),0,82)
        render("material-marble",(5,-7,2.1),(1.95,-4.1,1.0),(900,1200),0,70)
        apartment(3)
        render("material-limestone",(-.5,-6,2.8),(-2.35,-2.4,.22),(900,1200),0,65)
        render("material-wood",(-4.8,1.0,3.1),(-4.0,3.3,.55),(900,1200),0,70)
    restore_exterior()
print("Generated original KHAN architecture renders:", out, flush=True)
