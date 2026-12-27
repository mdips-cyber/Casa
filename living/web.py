"""Exporta el living para el visor: hornea la luz de Cycles en lightmaps y guarda visor/living.glb"""
import sys,os,time,math
t0=time.time(); HERE=os.path.dirname(os.path.abspath(__file__)); OUT=HERE+'/visor'
SAMP=int(sys.argv[1]) if len(sys.argv)>1 else 32; RES=int(sys.argv[2]) if len(sys.argv)>2 else 2048
sys.argv=['living.py','web']; exec(open(HERE+'/living.py').read())
import numpy as np, bmesh
dg=bpy.context.evaluated_depsgraph_get(); G={'casa':[],'muebles':[],'claro':[]}
CASA=('Pared','Moldura','Cornisa','Zocalo','Piso','Cielorraso','Viga','Mocheta','Columna','Dintel','Hall','Marco','Hoja','Losa','Umbral','Riel')
for o in [o for o in sc.objects if o.type=='MESH']:
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); m=me.materials[0].name
    if not me.uv_layers or m not in('Parquet','Alfombra','Cuadro'):       # uv en metros, proyeccion cubica
        u=me.uv_layers[0] if me.uv_layers else me.uv_layers.new(); 
        for p in me.polygons:
            a=max(range(3),key=lambda i:abs(p.normal[i])); i,j=[(1,2),(0,2),(0,1)][a]
            for l in p.loop_indices: c=me.vertices[me.loops[l].vertex_index].co; u.data[l].uv=(c[i],c[j])
    me.uv_layers[0].name='UVMap'
    k='claro' if m in('Voile','Vidrio') else 'casa' if o.name.startswith(CASA) and o.name[:9]!='Riel foco' and o.name[:10]!='Riel canal' and not o.name.startswith('Marco cuadro') else 'muebles'
    n=bpy.data.objects.new('w_'+o.name,me); G[k].append(n); bpy.data.objects.remove(o)
B={}
for k,L in G.items():
    for o in L: link(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]; bpy.ops.object.join(); o=bpy.context.object; o.name=k; B[k]=o
    b=bmesh.new(); b.from_mesh(o.data)
    if k=='casa': # caras exteriores que no se ven
        def fuera(f):
            c=f.calc_center_median(); return c.z>ALTO+.001 or c.x>A+.002 and c.y<7.5 or c.y<-.002 or c.x<-1.505 or (c.z<-.001 and c.y<7.4) or (c.y>LARGO+.39 and c.y<LARGO+.45 and abs(f.normal.y)>.9)
        bmesh.ops.delete(b,geom=[f for f in b.faces if fuera(f)],context='FACES')
    b.to_mesh(o.data); b.free()
    # unir materiales repetidos por join ya esta hecho; contar
    print(k,len(o.data.polygons),len(o.data.materials),round(time.time()-t0))
cy=sc.cycles; cy.samples=SAMP; cy.use_adaptive_sampling=False; cy.use_denoising=True; cy.max_bounces=8; cy.diffuse_bounces=6
sc.render.bake.use_pass_direct=sc.render.bake.use_pass_indirect=True; sc.render.bake.use_pass_color=False; sc.render.bake.margin=6
info={}
from PIL import Image,ImageFilter
for k in('casa','muebles'):
    o=B[k]; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o
    o.data.uv_layers.new(name='Luz'); o.data.uv_layers['Luz'].active=True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.0015,area_weight=0,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    im=bpy.data.images.new('L_'+k,RES,RES,float_buffer=True,alpha=False); im.colorspace_settings.name='Non-Color'
    for m in o.data.materials:
        n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=im; uv=m.node_tree.nodes.new('ShaderNodeUVMap'); uv.uv_map='Luz'; m.node_tree.links.new(uv.outputs[0],n.inputs[0]); m.node_tree.nodes.active=n
    print('unwrap',k,round(time.time()-t0)); bpy.ops.object.bake(type='DIFFUSE',uv_layer='Luz')
    px=np.empty(RES*RES*4,'f4'); im.pixels.foreach_get(px); px=px.reshape(RES,RES,4)[::-1,:,:3]; mx=float(np.percentile(px[px.max(2)>0],99.7)); mx=min(mx,5.); info[k]=mx
    v=(px/mx).clip(0,1); v=np.where(v<=.0031308,v*12.92,1.055*v**(1/2.4)-.055); v+=(np.random.rand(*v.shape)-.5)/255
    Image.fromarray((v.clip(0,1)*255+.5).astype('u1')).save(f'{OUT}/luz_{k}.jpg',quality=93,subsampling=0); print('bake',k,mx,round(time.time()-t0))
    for m in o.data.materials: 
        for n in [n for n in m.node_tree.nodes if n.type in('TEX_IMAGE','UVMAP') and (n.type=='UVMAP' or n.image==im)]: m.node_tree.nodes.remove(n)
import json; json.dump(info,open(OUT+'/luz.json','w'))
# materiales vacios: el visor los arma por nombre
for m in bpy.data.materials: 
    c=next((n.inputs['Base Color'].default_value[:] for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),(1,1,1,1)); r=next((n.inputs['Roughness'].default_value for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),.5)
    m.node_tree.nodes.clear(); b=m.node_tree.nodes.new('ShaderNodeBsdfPrincipled'); q=m.node_tree.nodes.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(b.outputs[0],q.inputs[0]); b.inputs['Base Color'].default_value=c; b.inputs['Roughness'].default_value=r
bpy.ops.object.select_all(action='DESELECT')
for o in B.values(): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT+'/living.glb',use_selection=True,export_format='GLB',export_yup=True,export_cameras=False,export_lights=False)
print('listo',round(time.time()-t0))
