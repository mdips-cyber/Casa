"""Living 7.04 x 3.14 m en Blender (bpy). Uso: python living.py [vista] [ancho] [muestras]
x: 0 = pared TV, 3.14 = pared molduras · y: 0 = pared detras de la camara, 7.04 = ventana · z: altura"""
import bpy, math, os, sys, random
from mathutils import Vector, Matrix, noise, Euler
HERE=os.path.dirname(os.path.abspath(__file__)); TEX=os.path.join(HERE,'tex')
A,LARGO,ALTO=3.14,7.04,2.57
Y_PUERTA=LARGO-3.04                  # la pared del TV mide 3.04
random.seed(3)
view=sys.argv[1] if len(sys.argv)>1 else 'foto'; WEB=view=='web'   # web: malla liviana para el visor
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; link=sc.collection.objects.link

NUEVO=os.environ.get('DISENO','nuevo')=='nuevo'     # DISENO=actual reproduce la foto
# diseño nuevo de molduras (m, desde la ventana): ver molduras/index.html
CHAISE=os.environ.get('CHAISE','comedor'); CH_SALE=1.60   # lado de la chaise (comedor/ventana) y cuanto sale de la pared
MOLD=dict(margen=.12,sep=.12,anchos=[.56,2.32,.56,2.32,.56],piso=.20,techo=.23,corte=.98)
# ---------------- materiales ----------------
def img(n,data=False):
    i=bpy.data.images.load(os.path.join(TEX,n),check_existing=True)
    if data: i.colorspace_settings.name='Non-Color'
    return i
def lin(h):
    c=[int(h[i:i+2],16)/255 for i in(0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c)+(1,)
class M:
    def __init__(s,name,color='ffffff',rough=.5,**kw):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=next(n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED')
        s.b.inputs['Base Color'].default_value=lin(color); s.b.inputs['Roughness'].default_value=rough
        for k,v in kw.items(): s.b.inputs[k.replace('_',' ')].default_value=v
    def n(s,t,**kw):
        n=s.t.nodes.new(t)
        for k,v in kw.items(): setattr(n,k,v)
        return n
    def l(s,a,b): s.t.links.new(a,b)
    def bump(s,sock,strength,dist):
        b=s.n('ShaderNodeBump'); b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=dist
        s.l(sock,b.inputs['Height']); s.l(b.outputs[0],s.b.inputs['Normal']); return b
    def box(s,file,scale,rot=(0,0,0),data=False):
        tc=s.n('ShaderNodeTexCoord'); mp=s.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3 if not isinstance(scale,tuple) else scale
        mp.inputs['Rotation'].default_value=rot
        im=s.n('ShaderNodeTexImage',image=img(file,data),projection='BOX',projection_blend=.25)
        s.l(tc.outputs['Object'],mp.inputs[0]); s.l(mp.outputs[0],im.inputs[0]); return im
    def noise(s,scale,detail=4):
        tc=s.n('ShaderNodeTexCoord'); no=s.n('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=scale; no.inputs['Detail'].default_value=detail
        s.l(tc.outputs['Object'],no.inputs['Vector']); return no
def fabric(name,color,file,scale,var=.35,bump=.5,sheen=.25):
    m=M(name,color,.92,Sheen_Weight=sheen,Sheen_Roughness=.45); m.b.inputs['Specular IOR Level'].default_value=.2
    im=m.box(file,scale); bw=m.n('ShaderNodeRGBToBW'); m.l(im.outputs[0],bw.inputs[0])
    from numpy import empty
    px=empty(len(im.image.pixels),'f4'); im.image.pixels.foreach_get(px); px=((px+.055)/1.055)**2.4; mean=float((px[0::4]*.2126+px[1::4]*.7152+px[2::4]*.0722).mean())
    # brillo relativo de la trama x color propio
    ma=m.n('ShaderNodeMapRange',clamp=False); ma.inputs['From Min'].default_value=mean*.6; ma.inputs['From Max'].default_value=mean*1.4
    ma.inputs['To Min'].default_value=1-var*2; ma.inputs['To Max'].default_value=1+var*2
    m.l(bw.outputs[0],ma.inputs[0]); mx=m.n('ShaderNodeVectorMath',operation='SCALE'); mx.inputs[0].default_value=lin(color)[:3]
    no=m.noise(5); mu=m.n('ShaderNodeMath',operation='MULTIPLY_ADD'); mu.inputs[1].default_value=.25; mu.inputs[2].default_value=.875; m.l(no.outputs[0],mu.inputs[0])
    mm=m.n('ShaderNodeMath',operation='MULTIPLY'); m.l(ma.outputs[0],mm.inputs[0]); m.l(mu.outputs[0],mm.inputs[1])
    m.l(mm.outputs[0],mx.inputs['Scale']); m.l(mx.outputs[0],m.b.inputs['Base Color']); m.bump(bw.outputs[0],bump,.002); return m.m
def wood(name,file,tint,scale,rough=.4,rot=(0,0,0)):
    m=M(name,rough=rough); im=m.box(file,scale,rot); mx=m.n('ShaderNodeMix',data_type='RGBA',blend_type='MULTIPLY'); mx.inputs[0].default_value=1
    mx.inputs[7].default_value=lin(tint); m.l(im.outputs[0],mx.inputs[6]); m.l(mx.outputs[2],m.b.inputs['Base Color']); m.bump(im.outputs[0],.15,.001); return m.m
def paint(name,color,rough=.75,b=.12):
    m=M(name,color,rough); no=m.noise(180,3); m.bump(no.outputs[0],b,.0015); return m.m
ESTILO=os.environ.get('ESTILO')   # actual = propuesta sin cambiar pintura ni sillon individual; verde / claro = otras pinturas
if ESTILO: os.environ.setdefault('ESPEJO','grande')
wall=paint('Pared gris calido','ddd3c3' if ESTILO in('verde','claro') else 'b5aba0'); acento=paint('Pared acento',{'verde':'555a4b','claro':'ddd3c3'}[ESTILO]) if ESTILO in('verde','claro') else wall; ceil=paint('Cielorraso','e6e3da',.9); trim=paint('Blanco satinado','efece6',.45,.03)
white=M('Laca blanca','eeeeec',.22).m; plastic=M('Plastico blanco','ececea',.35).m; black=M('Negro','0d0d0e',.35).m
gap=M('Sombra','151413',.8).m; metal=M('Aluminio blanco','e6e6e4',.35).m; iron=M('Hierro','1c1c1e',.5,Metallic=.3).m
table=M('Tapa mesa','efe9de',.38); table.bump(table.noise(400,2).outputs[0],.04,.0005); table=table.m
sofaM=fabric('Tela sofa','b3a997' if ESTILO else '4b4646','caban_d.jpg',2.2,.5,.6); armM=fabric('Tela sillon','7f7f81','caban_d.jpg',2.2,.45,.5) if ESTILO not in('verde','claro') else M('Cuero suela','7a4527',.42,Coat_Weight=.15,Coat_Roughness=.3).m
poufM=fabric('Tela puff','6d6864','caban_d.jpg',2.2,.45,.5); chairM=fabric('Tela sillas','a29c92','terlenka_d.jpg',3.5,.7,.6,.15)
beech=wood('Madera sillas','cherry_veneer_d.jpg','ab7a4c',2.0,.38,(0,math.pi/2,0)); dark=wood('Madera oscura','teak_veneer_d.jpg','6b4a38',2.0,.4,(0,math.pi/2,0))
screen=M('Pantalla','050506',.09).m
def uvmat(name,file,h,rough,strength,dist,**kw):
    m=M(name,rough=rough,**kw); a=m.n('ShaderNodeTexImage',image=img(file)); m.l(a.outputs[0],m.b.inputs['Base Color'])
    if h: b=m.n('ShaderNodeTexImage',image=img(h,True)); m.l(b.outputs[0],m.bump(b.outputs[0],strength,dist).inputs['Height'])
    return m
f=uvmat('Parquet','parquet.jpg','parquet_h.png',.3,.35,.0012,Coat_Weight=.35,Coat_Roughness=.16)
no=f.noise(3,6); mr=f.n('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=.2; mr.inputs['To Max'].default_value=.46; f.l(no.outputs[0],mr.inputs[0]); f.l(mr.outputs[0],f.b.inputs['Roughness']); floorM=f.m
rugM=uvmat('Alfombra','alfombra.jpg','alfombra_h.png',.95,.7,.006).m; artM=uvmat('Cuadro','cuadro.jpg',None,.6,0,0,Coat_Weight=.5,Coat_Roughness=.05).m
def emis(name,color,s):
    m=M(name); m.b.inputs['Emission Color'].default_value=lin(color); m.b.inputs['Emission Strength'].default_value=s; return m.m
bulb=emis('LED','ffd9a6',28)
def curtain(name,color,trans,transp):
    m=M(name,color,.9); out=next(n for n in m.t.nodes if n.type=='OUTPUT_MATERIAL')
    tl=m.n('ShaderNodeBsdfTranslucent'); tl.inputs[0].default_value=lin(color); a=m.n('ShaderNodeMixShader'); a.inputs[0].default_value=trans
    m.l(m.b.outputs[0],a.inputs[1]); m.l(tl.outputs[0],a.inputs[2]); tp=m.n('ShaderNodeBsdfTransparent'); b=m.n('ShaderNodeMixShader')
    b.inputs[0].default_value=transp; m.l(a.outputs[0],b.inputs[1]); m.l(tp.outputs[0],b.inputs[2]); m.l(b.outputs[0],out.inputs[0])
    im=m.box('rough_linen_d.jpg',2.); bw=m.n('ShaderNodeRGBToBW'); m.l(im.outputs[0],bw.inputs[0]); m.bump(bw.outputs[0],.4,.001); return m.m
sheer=curtain('Voile','f0eee8',.45,.62); drape=curtain('Cortina lino','d8cfbf' if ESTILO else 'b5aca0',.16,0.0)
gm=M('Vidrio'); out=next(n for n in gm.t.nodes if n.type=='OUTPUT_MATERIAL'); tp=gm.n('ShaderNodeBsdfTransparent'); gl=gm.n('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.0
fr=gm.n('ShaderNodeFresnel'); mx=gm.n('ShaderNodeMixShader'); gm.l(fr.outputs[0],mx.inputs[0]); gm.l(tp.outputs[0],mx.inputs[1]); gm.l(gl.outputs[0],mx.inputs[2]); gm.l(mx.outputs[0],out.inputs[0]); glass=gm.m

# ---------------- geometria ----------------
def obj(name,v,f,mat,smooth=False,uv=None,M4=None):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v],[],f); me.validate(); me.update()
    if smooth: me.shade_smooth()
    if uv:
        l=me.uv_layers.new()
        for p in me.loops: l.data[p.index].uv=uv(me.vertices[p.vertex_index].co)
    if mat: me.materials.append(mat)
    o=bpy.data.objects.new(name,me); link(o)
    if M4: o.matrix_world=M4
    return o
def recalc(o):
    import bmesh; b=bmesh.new(); b.from_mesh(o.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(o.data); b.free(); return o
def bevel(o,r,seg=3):
    if WEB: seg=min(seg,1 if r<.006 else 3)
    m=o.modifiers.new('b','BEVEL'); m.width=r; m.segments=seg; m.limit_method='ANGLE'; m.angle_limit=.6
    o.data.shade_smooth(); w=o.modifiers.new('w','WEIGHTED_NORMAL'); w.keep_sharp=True; return o
BF=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(name,lo,hi,mat,r=0,seg=3,M4=None):
    (a,b,c),(d,e,f)=lo,hi
    o=obj(name,[(a,b,c),(d,b,c),(d,e,c),(a,e,c),(a,b,f),(d,b,f),(d,e,f),(a,e,f)],BF,mat,M4=M4)
    return bevel(o,r,seg) if r else o
def sweep(name,pts,mat,r=.005,M4=None,up=(1,0,0)):
    """barra de seccion rectangular: pts=[(pos,ancho,prof)]"""
    v=[];f=[];P=[Vector(p[0]) for p in pts]
    for i,(p,w,d) in enumerate(pts):
        t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized(); x=Vector(up); x=(x-t*x.dot(t)).normalized(); y=t.cross(x)
        v+=[P[i]+x*w/2*a+y*d/2*b for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
    for i in range(len(P)-1):
        for k in range(4): f.append((i*4+k,i*4+(k+1)%4,i*4+4+(k+1)%4,i*4+4+k))
    f+=[(3,2,1,0),tuple(len(v)-4+k for k in range(4))]
    return bevel(recalc(obj(name,v,f,mat,M4=M4)),r)
def tube(name,p0,p1,r0,r1,mat,n=28,M4=None,b=.002):
    p0,p1=Vector(p0),Vector(p1); q=(p1-p0).to_track_quat('Z','Y'); L=(p1-p0).length
    v=[p0+q@Vector((r*math.cos(2*math.pi*k/n),r*math.sin(2*math.pi*k/n),z)) for r,z in((r0,0),(r1,L)) for k in range(n)]
    f=[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))]
    return bevel(obj(name,v,f,mat,M4=M4),b,2)
def pad(name,w,h,t,mat,n=4,k=6,m=2,fn=None,M4=None,wr=0,seed=0,NR=26,NS=112):
    """almohadon: contorno superelipse w x h, espesor t, borde redondeado"""
    if WEB: NR,NS=11,56
    v=[];f=[]; so=Vector((seed*7.3,seed*3.1,0))
    for side in(1,-1):
        for i in range(NR+1):
            r=1-(1-i/NR)**1.8
            for j in range(NS):
                a=2*math.pi*j/NS; c,s=math.cos(a),math.sin(a)
                x=w/2*r*math.copysign(abs(c)**(2/n),c); y=h/2*r*math.copysign(abs(s)**(2/n),s)
                z=side*t/2*max(0,1-r**k)**(1/m); p=Vector((x,y,z))
                if wr and z:
                    q=Vector((x*5,y*13,side*2))+so; z+=wr*(noise.noise(q)*.7+noise.noise(q*2.3)*.35+noise.noise(Vector((x*2.5,y*2.5,side))+so)*1.4)*min(1,abs(z)/(t*.25)); p.z=z
                v.append(fn(p) if fn else p)
        o=0 if side==1 else (NR+1)*NS
        for i in range(NR):
            for j in range(NS):
                q=(o+i*NS+j,o+(i+1)*NS+j,o+(i+1)*NS+(j+1)%NS,o+i*NS+(j+1)%NS); f.append(q if side==1 else q[::-1])
    ob=obj(name,v,f,mat,True,M4=M4)
    w_=ob.modifiers.new('weld','WELD'); w_.merge_threshold=.0004; return ob
def soft(name,lo,hi,mat,r,wr=.002,M4=None):
    """bloque tapizado: caja con canto redondo e irregularidad leve"""
    o=box(name,lo,hi,mat,r,5,M4); s=o.modifiers.new('s','SUBSURF'); s.subdivision_type='SIMPLE'; s.levels=s.render_levels=0 if WEB else 3
    o.modifiers.remove(o.modifiers['w'])
    t=bpy.data.textures.new('w','CLOUDS'); t.noise_scale=.16; d=o.modifiers.new('d','DISPLACE'); d.texture=t; d.strength=wr*4; d.texture_coords='LOCAL'; return o
def T(x,y,z=0,rz=0): return Matrix.Translation((x,y,z))@Matrix.Rotation(rz,4,'Z')

# ---------------- ambiente ----------------
obj('Piso',[(0,0,0),(A,0,0),(A,LARGO+.35,0),(0,LARGO+.35,0)],[(0,1,2,3)],floorM,uv=lambda c:(c.x/A,c.y/LARGO))
box('Cielorraso',(-.2,-.2,ALTO),(A+.2,LARGO+.4,ALTO+.1),ceil); box('Pared molduras',(A,-.2,0),(A+.15,LARGO+.4,ALTO),wall)
box('Pared fondo',(-.2,-.15,0),(A+.15,0,ALTO),wall)
D0,D1,DH=Y_PUERTA-.80,Y_PUERTA-.03,1.98
box('Pared TV',(-.12,D1,0),(0,LARGO+.4,ALTO),wall); box('Pared comedor',(-.12,-.2,0),(0,D0,ALTO),wall); box('Dintel puerta',(-.12,D0,DH),(0,D1,ALTO),wall)
VL,VR,VH,VY=.27,2.95,1.96,LARGO+.24
box('Viga',(0,LARGO,VH),(A,LARGO+.4,ALTO),wall,.003); box('Mocheta izq',(0,LARGO,0),(VL,LARGO+.4,VH),wall); box('Columna',(VR,LARGO-.07,0),(A,LARGO+.4,ALTO),wall,.004)
# hall y puerta
hall=paint('Hall','aaa69d')
box('Hall fondo',(-1.6,D0-.8,0),(-1.5,D1+.6,ALTO),hall); box('Hall a',(-1.6,D1+.02,0),(-.12,D1+.12,ALTO),hall); box('Hall b',(-1.6,D0-.9,0),(-.12,D0-.8,ALTO),hall)
box('Hall techo',(-1.6,D0-.9,ALTO),(-.12,D1+.7,ALTO+.05),ceil); box('Hall piso',(-1.6,D0-.9,-.05),(0,D1+.7,0),dark)
for a,b in(((-.13,D0-.045,0),(.014,D0+.01,DH+.045)),((-.13,D1-.01,0),(.014,D1+.045,DH+.045)),((-.13,D0,DH),(.0135,D1,DH+.045))): box('Marco',a,b,trim,.003)
box('Hoja',(-.85,D1-.06,.01),(-.13,D1-.022,DH-.01),trim,.003); box('Hoja vidrio',(-.76,D1-.063,1.0),(-.23,D1-.05,1.86),M('Vidrio esmerilado','8b9490',.3).m)
for a in((-.77,.12,-.22,.14),(-.77,.86,-.22,.88),(-.77,.12,-.75,.88),(-.24,.12,-.22,.88)): box('Moldura hoja',(a[0],D1-.068,a[1]),(a[2],D1-.058,a[3]),trim,.002)
# zocalos, cornisa
Z=.075
for a,b in(((0,0,0),(.014,D0-.045,Z)),((0,D1+.045,0),(.014,LARGO,Z)),((A-.014,0,0),(A,LARGO-.07,Z)),((0,0,0),(A,.014,Z))): box('Zocalo',a,b,trim,.004)
prof=[(0,.105),(.012,.105),(.014,.092),(.022,.088),(.026,.074),(.036,.056),(.052,.040),(.070,.031),(.074,.020),(.088,.017),(.090,0)]
def cornisa(c):   # c: 4 esquinas; perfil ingleteado
    v=[];f=[];n=len(prof); cx,cy=sum(p[0] for p in c)/4,sum(p[1] for p in c)/4
    for x,y in c: v+=[(x+(d if x<cx else -d),y+(d if y<cy else -d),ALTO-z) for d,z in prof]
    for i in range(4):
        for j in range(n-1): a,b=i*n+j,((i+1)%4)*n+j; f.append((a,b,b+1,a+1))
    return recalc(obj('Cornisa',v,f,trim))
cornisa([(0,0),(A,0),(A,LARGO-.07),(0,LARGO-.07)]); box('Cornisa relleno',(0,LARGO-.072,ALTO-.105),(A,LARGO,ALTO),wall)
# molduras de pared derecha
def cuadro_mold(y0,y1,z0,z1):
    c=lambda a,b,h0,h1,f,n=8:[(a+(b-a)*k/n,h0+(h1-h0)*k/n+f*math.sin(math.pi*k/n)) for k in range(n+1)]   # tramo curvo
    pr=[(0,0)]+c(0,.0085,.0070,.0082,.0024)+c(.0088,.0228,.0064,.0068,-.0012)+c(.0231,.030,.0052,.0022,.0012)+[(.030,0)]; n=len(pr); v=[];f=[]   # perfil de pino elegido: 30 x 10 mm
    for sy,sz,y,z in((1,1,y0,z0),(-1,1,y1,z0),(-1,-1,y1,z1),(1,-1,y0,z1)): v+=[(A-h,y+sy*d,z+sz*d) for d,h in pr]
    for i in range(4):
        for j in range(n-1): a,b=i*n+j,((i+1)%4)*n+j; f.append((a,b,b+1,a+1))
    recalc(obj('Moldura',v,f,wall))
if NUEVO:
    x_=MOLD['margen']
    for w_ in MOLD['anchos']:
        for z0,z1 in((MOLD['piso'],MOLD['corte']-MOLD['sep']/2),(MOLD['corte']+MOLD['sep']/2,ALTO-MOLD['techo'])): cuadro_mold(LARGO-x_-w_,LARGO-x_,z0,z1)
        x_+=w_+MOLD['sep']
else:
  for a,b in((.12,1.02),(1.17,2.26),(2.41,3.51),(3.66,4.81),(4.96,6.12),(6.27,6.86)): cuadro_mold(a,b,.20,2.27)

# ---------------- ventana, balcon, cortinas ----------------
W0,W1=VL+.03,VR-.03; mid=1.62
box('Riel',(VL,VY-.03,VH-.06),(VR,VY+.08,VH+.01),metal,.003); box('Umbral',(VL,VY-.03,0),(VR,VY+.08,.03),metal,.003)
for x0,x1,dy in((W0,mid+.03,0),(mid-.03,W1,.045)):
    for a,b in(((x0,.03),(x0+.055,VH-.06)),((x1-.055,.03),(x1,VH-.06)),((x0,.03),(x1,.11)),((x0,VH-.12),(x1,VH-.06))): box('Hoja ventana',(a[0],VY-.02+dy,a[1]),(b[0],VY+.02+dy,b[1]),metal,.003)
    box('Vidrio',(x0+.05,VY-.002+dy,.1),(x1-.05,VY+.002+dy,VH-.11),glass)
balc=paint('Balcon','a59d94'); box('Losa',(-.6,LARGO+.4,-.12),(A+.6,LARGO+1.5,-.02),balc)
for z in(.12,1.0): box('Baranda',(-.6,LARGO+1.42,z),(A+.6,LARGO+1.45,z+.03),iron,.003)
for i in range(38): box('Barrote',(-.55+i*.115,LARGO+1.428,.12),(-.538+i*.115,LARGO+1.44,1.0),iron)
def cortina(x0,x1,y,mat,pitch,amp,seed,nz=70):
    if WEB: nz=24
    nx=int((x1-x0)/(.008 if WEB else .004)); H=VH-.015; v=[];f=[]
    for j in range(nz+1):
        t=j/nz; z=.012+(H-.012)*t
        for i in range(nx+1):
            u=(x1-x0)*i/nx; n1=noise.noise(Vector((u*3.1,seed*5.,0))); dr=noise.noise(Vector((u*2.2,z*.9,seed*3.)))
            ph=2*math.pi*(u/pitch+.55*n1+.10*(1-t)*dr); s=math.sin(ph); top=t**9
            yy=amp*(.75+.45*(1-t)+.5*dr*(1-t))*(s+.18*math.sin(2*ph+seed))*(1-top)+top*amp*.8*max(0,s)**4
            yy+=.012*(1-t)**3*math.sin(ph*.5); xx=x0+u+.25*amp*math.cos(ph)*(1-t*.6)*(.6+.4*dr)
            v.append((xx,y-yy,z))
    for j in range(nz):
        for i in range(nx): a=j*(nx+1)+i; f.append((a,a+1,a+nx+2,a+nx+1))
    obj('Cortina',v,f,mat,True)
cortina(VL,.80,LARGO+.055,drape,.085,.030,1); cortina(2.46,VR-.01,LARGO+.055,drape,.085,.030,2)
cortina(.62,1.50,LARGO+.125,sheer,.075,.024,3); cortina(1.76,2.62,LARGO+.125,sheer,.075,.024,4)

# ---------------- aire, riel, focos ----------------
box('AC',(1.18,LARGO-.19,2.055),(1.98,LARGO,2.335),plastic,.028,6); box('AC ranura',(1.215,LARGO-.193,2.096),(1.945,LARGO-.1,2.099),gap)
box('AC aleta',(1.23,LARGO-.196,2.064),(1.93,LARGO-.12,2.092),M('Aleta','d5d5d2',.4).m,.006); box('AC logo',(1.55,LARGO-.1915,2.165),(1.61,LARGO-.18,2.173),M('Logo','8a8a8a',.4).m)
TX=1.59
box('Riel focos',(TX-.018,1.05,ALTO-.022),(TX+.018,6.45,ALTO),plastic,.002); box('Riel canal',(TX-.006,1.17,ALTO-.0235),(TX+.006,6.43,ALTO-.01),gap); box('Alimentacion',(TX-.02,1.03,ALTO-.03),(TX+.02,1.17,ALTO),plastic,.003)
SP=[(1.30,.30,.35),(1.95,-.40,.25),(2.45,.40,.25),(2.95,-.45,.2),(3.50,.35,.25),(4.05,.40,.3),(4.65,-.40,.2),(5.25,.35,.2),(5.85,-.15,.1)]
for i,(y,dx,dy) in enumerate(SP):
    box('Adaptador',(TX-.016,y-.05,ALTO-.045),(TX+.016,y+.05,ALTO-.02),plastic,.003); tube('Cuello',(TX,y,ALTO-.10),(TX,y,ALTO-.04),.007,.007,plastic)
    d=Vector((dx,-dy,-1)).normalized(); c=Vector((TX,y,ALTO-.135)); q=(-d).to_track_quat('Z','Y'); a,b=c-d*.05,c+d*.055
    n=40; R=.029; rings=[(R,a),(R,b),(R-.003,b),(R-.004,b-d*.014)]; v=[p+q@Vector((r*math.cos(2*math.pi*k/n),r*math.sin(2*math.pi*k/n),0)) for r,p in rings for k in range(n)]
    f=[(g*n+k,g*n+(k+1)%n,(g+1)*n+(k+1)%n,(g+1)*n+k) for g in range(3) for k in range(n)]+[tuple(range(n))]
    recalc(obj('Foco',v,f,plastic)); 
    fb=obj('Lampara',[v[3*n+k] for k in range(n)],[tuple(range(n))],bulb); fb.visible_diffuse=False
    l=bpy.data.lights.new('Spot','SPOT'); l.energy=float(os.environ.get('SPOT',40)); l.color=(1,.78,.55); l.spot_size=1.75; l.spot_blend=.9; l.shadow_soft_size=.024
    lo=bpy.data.objects.new('Spot',l); link(lo); lo.location=b+d*.004; lo.rotation_euler=(-d).to_track_quat('Z','Y').to_euler()

# ---------------- comedor ----------------
DX,DY=(.18,-.24) if NUEVO else (0,0)   # mesa centrada con el 2do modulo largo y a 80 cm de la pared
X0,X1,Y0,Y1=.62+DX,1.38+DX,1.52+DY,2.90+DY
def rrect(x0,x1,y0,y1,r,n=12): return [(cx+r*math.cos(a0+math.pi/2*k/n),cy+r*math.sin(a0+math.pi/2*k/n)) for cx,cy,a0 in((x1-r,y1-r,0),(x0+r,y1-r,math.pi/2),(x0+r,y0+r,math.pi),(x1-r,y0+r,1.5*math.pi)) for k in range(n+1)]
def slab(name,pts,z0,z1,mat,r):
    n=len(pts); return bevel(obj(name,[(x,y,z0) for x,y in pts]+[(x,y,z1) for x,y in pts],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(k,(k+1)%n,n+(k+1)%n,n+k) for k in range(n)],mat),r)
slab('Mesa tapa',rrect(X0,X1,Y0,Y1,.055),.730,.750,table,.004)
box('Mesa bastidor',(X0+.11,Y0+.13,.67),(X1-.11,Y1-.13,.729),beech,.004)
for x,y,sx,sy in((X0+.13,Y0+.13,-1,-1),(X1-.13,Y0+.13,1,-1),(X0+.13,Y1-.13,-1,1),(X1-.13,Y1-.13,1,1)): tube('Mesa pata',(x+sx*.055,y+sy*.055,0),(x,y,.728),.017,.030,beech)
def silla(x,y,rz,i):
    M4=T(x+DX,y+DY,0,rz)          # +y local = frente
    for s in(-1,1):
        sweep('Silla pata tras',[((s*.200,-.265,0),.022,.024),((s*.197,-.225,.22),.024,.032),((s*.192,-.205,.42),.026,.044),((s*.182,-.222,.58),.024,.034),((s*.172,-.256,.72),.020,.022)],beech,.005,M4)
        sweep('Silla pata del',[((s*.205,.215,0),.022,.022),((s*.195,.185,.41),.034,.034)],beech,.006,M4)
        box('Silla lateral',(s*.19-.011,-.2,.36),(s*.19+.011,.18,.415),beech,.004,M4=M4)
    for y_ in(-.205,.18): box('Silla travesaño',(-.19,y_-.011,.36),(.19,y_+.011,.415),beech,.004,M4=M4)
    def seat(p): p=p.copy(); p.x*=1+.10*(p.y/.23); p.z+=.445+.012*(p.y/.23)-.012*(1-(p.x/.23)**2); return p
    pad('Silla asiento',.45,.46,.062,chairM,3.6,9,2.2,seat,M4)
    def back(p):
        v=p.y/.13; w=.97-.20*max(0,.35-v)**1.3; x=p.x*w; c=.55*x*x
        return Vector((x,-.232-.18*p.y+c+p.z-.0,.690+p.y-.012*(x/.22)**2*(v>0)*v))
    pad('Silla respaldo',.46,.255,.044,chairM,4.6,9,2.2,back,M4)
silla(1.0,1.60,.03,0); silla(.985,2.80,math.pi+.02,1)
silla(.62,1.98,-math.pi/2+.05,2); silla(.62,2.58,-math.pi/2-.03,3); silla(1.42,1.98,math.pi/2-.04,4); silla(1.42,2.58,math.pi/2+.03,5)

# ---------------- estar ----------------
RX0,RX1,RY0,RY1=(.70,2.45,3.80,6.30) if NUEVO else (.70,2.45,3.62,6.12)
nx,ny=2,2; o=obj('Alfombra',[(RX0,RY0,.011),(RX1,RY0,.011),(RX1,RY1,.011),(RX0,RY1,.011),(RX0-.004,RY0-.004,0),(RX1+.004,RY0-.004,0),(RX1+.004,RY1+.004,0),(RX0-.004,RY1+.004,0)],[(0,1,2,3),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)],rugM,uv=lambda c:((c.x-RX0)/(RX1-RX0),(c.y-RY0)/(RY1-RY0)))
# sofa: respaldo contra pared derecha, mira a la TV (-x)
S0,S1,SX,SB=(LARGO-3.06,LARGO-.86,2.17,3.09) if NUEVO else (3.86,5.90,2.17,3.09)
soft('Sofa base',(SX+.02,S0+.18,.07),(SB,S1-.18,.30),sofaM,.02); soft('Sofa respaldo',(SB-.20,S0+.10,.10),(SB,S1-.10,.70),sofaM,.05)
for a,b in((S0,S0+.21),(S1-.21,S1)): soft('Sofa brazo',(SX,a,.065),(SB-.015,b,.615),sofaM,.05,.003)
if NUEVO:   # esquinero: 3 almohadones, el primero con chaise
    Y=(lambda t:S0+t) if CHAISE=='comedor' else (lambda t:S1-t)
    def tramo(a,b): return min(Y(a),Y(b)),max(Y(a),Y(b))
    XC=SB-CH_SALE; c0,c1=tramo(.215,.965)
    soft('Chaise base',(XC+.02,c0,.07),(SX+.06,c1,.30),sofaM,.02)
    pad('Chaise asiento',SB-.205-XC,c1-c0-.008,.175,sofaM,16,18,2.6,None,T((XC+SB-.205)/2,(c0+c1)/2,.385),.003,1)
    a_,b_=tramo(.97,S1-S0-.215); pad('Sofa asiento',.70,b_-a_,.175,sofaM,14,16,2.6,None,T(SX+.335,(a_+b_)/2,.385),.003,2)
    for i,(p_,q_) in enumerate(((.215,.965),(.965,1.475),(1.475,1.985))):
        a_,b_=tramo(p_,q_); Q=Matrix.Translation((SB-.275,(a_+b_)/2,.638))@Matrix.Rotation(-math.pi/2+.27,4,'Y')@Matrix.Rotation((.02,-.02,.01)[i],4,'X')
        pad('Sofa almohadon',.45,b_-a_+.01,.25,sofaM,6,3.4,2.0,None,Q,.006,i+5)
    for y in(c0+.06,c1-.06): box('Sofa pata',(XC+.05,y-.035,0),(XC+.14,y+.035,.072),dark,.003)
else:
    m=(S0+S1)/2
    for i,(a,b) in enumerate(((S0+.215,m-.004),(m+.004,S1-.215))):
        pad('Sofa asiento',.70,b-a,.175,sofaM,14,16,2.6,None,T(SX+.335,(a+b)/2,.385),.003,i+1)
        R=Matrix.Translation((SB-.275,(a+b)/2+(.01,-.02)[i],.665))@Matrix.Rotation(-math.pi/2+.27,4,'Y')@Matrix.Rotation((.03,-.02)[i],4,'X')
        pad('Sofa almohadon',.50,b-a+.01,.27,sofaM,6,3.2,2.0,None,R,.007,i+5)
for x in(SX+.10,SB-.13):
    for y in(S0+.07,S1-.07): box('Sofa pata',(x-.055,y-.035,0),(x+.055,y+.035,.066),dark,.003)
# puffs
for x,r in(() if NUEVO else ((1.10,.02),(1.545,-.02))):
    M4=T(x,4.30 if NUEVO else 4.06,.012,r); soft('Puff',(-.205,-.205,.012),(.205,.205,.40),poufM,.028,.004,M4); pad('Puff tapa',.40,.40,.05,poufM,10,8,2,None,M4@Matrix.Translation((0,0,.398)),.002,x)
    box('Puff base',(-.18,-.18,0),(.18,.18,.02),gap,M4=M4)
# sillon individual, mira a la camara
M4=T(.78,6.42,0,math.pi+.62) if NUEVO else T(1.50,6.18,0,math.pi-.16); K=lambda x,y,z,rx=0,ry=0: M4@Matrix.Translation((x,y,z))@Euler((rx,ry,0)).to_matrix().to_4x4()
soft('Sillon base',(-.27,-.29,.20),(.27,.30,.33),armM,.025,.002,M4)
pad('Sillon asiento',.52,.55,.125,armM,9,12,2.4,None,K(0,.035,.385),.002,3)
pad('Sillon respaldo',.60,.56,.125,armM,7,10,2.3,lambda p:Vector((p.x,p.y,p.z+.35*p.x*p.x)),K(0,-.285,.56,math.pi/2+.20-0),.002,4)
for s in(-1,1):
    def brazo(p,s=s): return Vector((p.z+s*.06*(p.y+.2)**2,p.x,p.y-.10*p.x*(p.y>-.05)*1.0))
    pad('Sillon brazo',.60,.42,.085,armM,9,14,2.6,brazo,K(s*.292,.01,.41),.002,6+s)
for x,y,sx,sy in((-.24,.25,-1,1),(.24,.25,1,1),(-.23,-.25,-1,-1),(.23,-.25,1,-1)): tube('Sillon pata',(x+sx*.045,y+sy*.05,0),(x,y,.215),.011,.021,dark,M4=M4)
if NUEVO and CHAISE=='ventana':   # sin lugar para el sillon individual
    for o in [o for o in sc.objects if o.name.startswith('Sillon')]: bpy.data.objects.remove(o)
# mueble TV
U0,U1,UD,UH=(4.14,5.94,.40,.40) if NUEVO else (4.42,6.22,.40,.40)
box('Mueble base',(.03,U0+.02,0),(UD-.03,U1-.02,.03),gap); box('Mueble abajo',(.01,U0,.03),(UD-.02,U1,.05),white,.002); box('Mueble tapa',(.01,U0,UH-.02),(UD,U1,UH),white,.002)
w=(U1-U0)/3
for i in range(4): y=U0+w*i; box('Mueble lateral',(.01,max(U0,y-.009),.05),(UD-.02,min(U1,y+.009) if i else U0+.018,UH-.02),white,.001)
box('Mueble fondo',(.01,U0,.03),(.03,U1,UH),white)
box('Frente 1',(UD-.02,U0+.001,.032),(UD,U0+w-.002,UH-.023),white,.002); box('Frente 3',(UD-.02,U0+2*w+.002,.032),(UD,U1-.001,UH-.023),white,.002)
box('Frente 2',(UD-.02,U0+w+.002,.032),(UD,U0+2*w-.002,.235),white,.002); box('Estante',(.02,U0+w,.235),(UD-.01,U0+2*w,.250),white,.001)
box('Deco',(.12,U0+.75,.251),(.33,U0+1.06,.295),black,.004)
# TV 55"
C=LARGO-1.96 if NUEVO else 5.28; box('TV',(.185,C-.615,.475),(.212,C+.615,1.185),black,.004); box('TV pantalla',(.2115,C-.609,.486),(.2128,C+.609,1.179),screen); box('TV lomo',(.14,C-.4,.52),(.186,C+.4,.90),black,.012)
for y in(C-.45,C+.45):
    for dx in(-.11,.13): sweep('TV pie',[((.198+dx,y,UH+.006),.022,.010),((.198,y,.485),.022,.012)],black,.002,up=(0,1,0))
# planta en el rincon de la ventana (Poly Haven, CC0)
if NUEVO and not WEB:
    PX,PY=2.76,LARGO-.47; antes=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=TEX+'/planta/pachira_aquatica_01.gltf')
    for o in set(bpy.data.objects)-antes:
        if o.type=='MESH' and o.name.endswith('_a'): m_=o.matrix_world.copy(); o.parent=None; o.matrix_world=Matrix.Translation((PX,PY,.30))@Matrix.Rotation(1.2,4,'Z')@Matrix.Scale(.92,4)@Matrix.Translation((1.975,-.01,0))@m_
        else: bpy.data.objects.remove(o)
    barro=paint('Maceta','c9c3b8',.7,.3); tierra=paint('Tierra','3a2a20',1,.8)
    n=64; pr=[(.0,.0),(.125,.0),(.165,.33),(.165,.345),(.150,.345),(.146,.31)]; v=[(PX+r_*math.cos(2*math.pi*k/n),PY+r_*math.sin(2*math.pi*k/n),z) for r_,z in pr for k in range(n)]
    bevel(recalc(obj('Maceta',v,[(g*n+k,g*n+(k+1)%n,(g+1)*n+(k+1)%n,(g+1)*n+k) for g in range(5) for k in range(n)],barro)),.004); obj('Tierra',v[5*n:],[tuple(range(n))],tierra)
# cuadro (o espejo con ESPEJO=mediano/grande) y electricidad
if os.environ.get('ESPEJO'):   # centrado con la mesa, 1.40 x 1.00; la tecla de luz esta a 2.74
  EY,EZ=1.97,1.45; (e0,e1,f0,f1),PN=((.27,2.67,.90,2.30),3) if os.environ['ESPEJO']=='grande' else ((EY-.70,EY+.70,EZ-.50,EZ+.50),1)   # grande: 3 panos de .80 x 1.40
  espM=bpy.data.materials.new('Espejo'); espM.use_nodes=True; _b=next(n for n in espM.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
  _b.inputs['Base Color'].default_value=(.9,.91,.9,1); _b.inputs['Metallic'].default_value=1; _b.inputs['Roughness'].default_value=.01
  for k in range(PN): box('Espejo',(0,e0+.01+k*(e1-e0-.02)/PN+(.001 if k else 0),f0+.01),(.018,e0+.01+(k+1)*(e1-e0-.02)/PN-(.001 if k<PN-1 else 0),f1-.01),espM)
  for a,b in(((e0,f0),(e1,f0+.02)),((e0,f1-.02),(e1,f1)),((e0,f0),(e0+.02,f1)),((e1-.02,f0),(e1,f1))): box('Marco espejo',(0,a[0],a[1]),(.03,b[0],b[1]),black,.0015)
else:
  P0,P1,Z0,Z1=1.62,2.68,1.20,1.92
  for a,b in(((P0,Z0),(P1,Z0+.014)),((P0,Z1-.014),(P1,Z1)),((P0,Z0),(P0+.014,Z1)),((P1-.014,Z0),(P1,Z1))): box('Marco cuadro',(0,a[0],a[1]),(.03,b[0],b[1]),black,.0015)
  obj('Lamina',[(.018,P0,Z0),(.018,P1,Z0),(.018,P1,Z1),(.018,P0,Z1)],[(0,1,2,3)],artM,uv=lambda c:((c.y-P0)/(P1-P0),(c.z-Z0)/(Z1-Z0)))
def placa(y,z,w,h,sl):
    box('Placa',(0,y-w/2,z-h/2),(.009,y+w/2,z+h/2),plastic,.003)
    for s in sl: box('Modulo',(.008,y+s[0]-s[2]/2,z+s[1]-s[3]/2),(.011,y+s[0]+s[2]/2,z+s[1]+s[3]/2),s[4],.0008)
placa(2.78,1.05,.075,.12,[(0,.022,.04,.036,plastic),(0,-.022,.04,.036,plastic)]); 
for y in(1.98,2.27): placa(y,.27,.12,.075,[(s*.028+k*.007,0,.0025,.010,gap) for s in(-1,1) for k in(-1,1)])

# ---------------- luz ----------------
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=next(n for n in nt.nodes if n.type=='BACKGROUND')
e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(TEX+'/cloudy_vondelpark.hdr'); mp=nt.nodes.new('ShaderNodeMapping'); tc=nt.nodes.new('ShaderNodeTexCoord')
mp.inputs['Rotation'].default_value=(0,math.radians(-9)*0,math.radians(float(os.environ.get('ROT',150)))); hs=nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value=.545; hs.inputs['Saturation'].default_value=.85
nt.links.new(tc.outputs['Generated'],mp.inputs[0]); nt.links.new(mp.outputs[0],e.inputs[0]); nt.links.new(e.outputs[0],hs.inputs['Color']); nt.links.new(hs.outputs[0],bg.inputs[0]); bg.inputs[1].default_value=float(os.environ.get('SKY',5))
def area(name,loc,rot,sx,sy,E,col,portal=False):
    l=bpy.data.lights.new(name,'AREA'); l.shape='RECTANGLE'; l.size,l.size_y=sx,sy; l.energy=E; l.color=col; l.cycles.is_portal=portal
    o=bpy.data.objects.new(name,l); link(o); o.location=loc; o.rotation_euler=rot; o.visible_camera=False; o.visible_glossy=False; return o
area('Portal',((VL+VR)/2,VY+.12,VH/2),(-math.pi/2,0,0),VR-VL,VH,1,(1,1,1),True)
area('Cielo ventana',((VL+VR)/2,VY+.3,VH/2+.1),(-math.pi/2,0,0),VR-VL,VH,float(os.environ.get('WIN',60)),(.90,.96,1))
area('Relleno',(A/2,2.6,.02),(math.pi,0,0),2.6,5,float(os.environ.get('FILL',5)),(1,.93,.85))   # rebote suave hacia el cielorraso
area('Luz de dia interior',((VL+VR)/2,LARGO-.08,1.05),(-math.pi/2,0,0),2.2,1.7,float(os.environ.get('DAY',45)),(.88,.95,1))
area('Hall',(-.8,D0-.2,ALTO-.03),(0,0,0),.5,.5,2,(1,.9,.8))

# ---------------- propuesta de estilo ----------------
if ESTILO:
    laton=M('Laton','b08a4a',.28,Metallic=1).m; nogal=wood('Nogal','teak_veneer_d.jpg','8a5c3e',1.5,.38); pantalla=M('Pantalla lino','f0e2c8',.9); pantalla.b.inputs['Emission Color'].default_value=lin('ffcf94'); pantalla.b.inputs['Emission Strength'].default_value=1.6; pantalla=pantalla.m
    ceram=paint('Ceramica','2b2a28',.55,.3)
    def torno(name,x,y,pr,mat,n=72):
        v=[(x+q*math.cos(2*math.pi*k/n),y+q*math.sin(2*math.pi*k/n),z) for q,z in pr for k in range(n)]
        return recalc(obj(name,v,[(g*n+k,g*n+(k+1)%n,(g+1)*n+(k+1)%n,(g+1)*n+k) for g in range(len(pr)-1) for k in range(n)],mat,True))
    def punto(x,y,z,E,rad=.05):
        l=bpy.data.lights.new('Luz calida','POINT'); l.energy=E; l.color=(1,.72,.45); l.shadow_soft_size=rad; o=bpy.data.objects.new('Luz calida',l); link(o); o.location=(x,y,z); o.visible_glossy=False
    # colgante sobre la mesa
    LX,LY,LZ=(X0+X1)/2,(Y0+Y1)/2,1.52; ar=[(.215*math.sin(t*math.pi/2/12),LZ+.20*math.cos(t*math.pi/2/12)) for t in range(1,13)]
    torno('Colgante',LX,LY,[(.012,LZ+.23)]+ar,black); torno('Colgante interior',LX,LY,[(q*.985,z-.004) for q,z in ar],laton)
    tube('Colgante cable',(LX,LY,LZ+.22),(LX,LY,ALTO),.003,.003,black); tube('Colgante base',(LX,LY,ALTO-.02),(LX,LY,ALTO),.055,.055,black)
    torno('Colgante bombilla',LX,LY,[(.001,LZ+.055)]+[(.04*math.sin(math.pi*t/10),LZ+.095-.04*math.cos(math.pi*t/10)) for t in range(1,10)]+[(.001,LZ+.135)],emis('Bombilla','ffd9a6',9)); punto(LX,LY,LZ+.03,14)
    # lampara de pie, del lado del comedor
    FX,FY=2.86,S0-.24; tube('Pie base',(FX,FY,0),(FX,FY,.02),.13,.13,black); tube('Pie cano',(FX,FY,.02),(FX,FY,1.40),.009,.009,laton)
    torno('Pie pantalla',FX,FY,[(.19,1.32),(.15,1.60)],pantalla); punto(FX,FY,1.45,9,.06)
    # mesa ratona redonda
    QX,QY=1.72,5.62; torno('Ratona tapa',QX,QY,[(.001,.335),(.33,.335),(.34,.345),(.34,.365),(.33,.375),(.001,.375)],nogal); torno('Ratona pie',QX,QY,[(.17,.012),(.17,.335)],nogal)
    box('Libro',(QX-.14,QY-.17,.376),(QX+.10,QY+.13,.400),M('Libro','d9d2c4',.7).m,.002); box('Libro 2',(QX-.11,QY-.14,.400),(QX+.09,QY+.11,.420),M('Libro 2','7a3f22',.7).m,.002)
    torno('Cuenco',QX+.17,QY+.17,[(.001,.376),(.04,.376),(.085,.425),(.080,.425),(.036,.384),(.001,.384)],ceram)
    # jarron en la mesa
    torno('Jarron',LX+.02,LY+.10,[(.001,.751),(.05,.751),(.085,.80),(.09,.85),(.06,.92),(.028,.955),(.032,.985),(.026,.985),(.022,.955)],ceram)
    # almohadones
    suela=fabric('Tela terracota','7d4630','caban_d.jpg',2.6,.4,.6); oliva=fabric('Tela oliva','4d5340','caban_d.jpg',2.6,.4,.6); crudo=fabric('Tela cruda','ddd2bf','caban_d.jpg',1.8,.5,.8)
    for i,(y,m_,w_) in enumerate(((S1-.36,suela,.44),(S1-.66,crudo,.40),(S0+.40,crudo if ESTILO=='verde' else oliva,.46))):
        pad('Almohadon',w_,w_,.14,m_,5,2.2,2.0,None,Matrix.Translation((SB-.50,y,.67-(.44-w_)/2))@Matrix.Rotation((.12,-.10,.10)[i],4,'Z')@Matrix.Rotation(-math.pi/2+.36,4,'Y'),.004,i+20)
    # el cuadro pasa sobre el sofa
    c_=(S0+S1)/2; q0,q1,h0,h1=c_-.58,c_+.58,1.30,2.09
    for a,b in(((q0,h0),(q1,h0+.016)),((q0,h1-.016),(q1,h1)),((q0,h0),(q0+.016,h1)),((q1-.016,h0),(q1,h1))): box('Marco cuadro',(A-.032,a[0],a[1]),(A,b[0],b[1]),black,.0015)
    obj('Lamina',[(A-.018,q1,h0),(A-.018,q0,h0),(A-.018,q0,h1),(A-.018,q1,h1)],[(0,1,2,3)],artM,uv=lambda c:((q1-c.y)/(q1-q0),(c.z-h0)/(h1-h0)))
    for o in sc.objects:      # pared de molduras con el color de acento
        if o.type=='MESH' and (o.name.startswith('Moldura') or o.name.startswith('Pared molduras')): o.data.materials.clear(); o.data.materials.append(acento)

# ---------------- camaras ----------------
def cam(name,loc,to,fpx,shift=(0,0),ref=1200):
    c=bpy.data.cameras.new(name); c.sensor_fit='HORIZONTAL'; c.sensor_width=36; c.lens=36*fpx/ref; c.clip_start=.02; c.shift_x,c.shift_y=shift
    o=bpy.data.objects.new(name,c); link(o); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
CAMS={'foto':(cam('foto',(1.52,.05,1.70),(1.52,7,1.70),718,(0,-27/1200)),(3,4)),
 'estar':(cam('estar',(.35,2.95,1.45),(2.0,6.0,.72),900,ref=1600),(3,2)),
 'desde_ventana':(cam('desde_ventana',(2.55,6.80,1.50),(1.05,1.6,.95),850,ref=1600),(3,2)),
 'molduras':(cam('molduras',(.22,1.05,1.50),(3.0,4.75,1.10),800,ref=1600),(3,2)),
 'detalle':(cam('detalle',(2.42,2.50,1.24),(3.10,3.50,1.03),900,ref=1600),(3,2)),
 'zoom':(cam('zoom',(2.86,2.93,1.17),(3.14,3.06,1.055),1500,ref=1600),(1,1)),
 'comedor':(cam('comedor',(2.85,.35,1.45),(.75,3.1,.80),950,ref=1600),(3,2))}
W=int(sys.argv[2]) if len(sys.argv)>2 else 600; N=int(sys.argv[3]) if len(sys.argv)>3 else 48
r=sc.render; r.engine='CYCLES'; cy=sc.cycles; cy.device='CPU'; cy.samples=N; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.015
cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.max_bounces=10; cy.diffuse_bounces=6; cy.transparent_max_bounces=16; cy.sample_clamp_indirect=6; cy.caustics_reflective=False; cy.caustics_refractive=False
sc.view_settings.view_transform='AgX'; sc.view_settings.look=os.environ.get('LOOK','AgX - High Contrast'); sc.view_settings.exposure=float(os.environ.get('EXP',.75 if ESTILO=='actual' else .5 if ESTILO else .95))
def setcam(k): o,(a,b)=CAMS[k]; sc.camera=o; r.resolution_x=W; r.resolution_y=W*b//a; r.resolution_percentage=100
if WEB: pass
elif view=='blend':
    setcam('foto'); r.resolution_x,r.resolution_y=1500,2000; bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=HERE+'/living.blend',compress=True)
else:
    setcam(view); r.filepath=os.environ.get('OUT',f'{HERE}/renders/{view}.png'); r.image_settings.file_format='PNG'; bpy.ops.render.render(write_still=True)
