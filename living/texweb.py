"""Texturas livianas para el visor"""
import os,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
H=os.path.dirname(os.path.abspath(__file__)); T,O=H+'/tex/',H+'/visor/'
Image.open(T+'parquet.jpg').resize((1536,3444),3).save(O+'parquet.jpg',quality=86)
Image.open(T+'alfombra.jpg').resize((1024,1463),3).save(O+'alfombra.jpg',quality=88); Image.open(T+'cuadro.jpg').resize((1024,717),3).save(O+'cuadro.jpg',quality=88)
for n,o in(('caban','tela'),('terlenka','tela2'),('rough_linen','lino')):
    a=np.asarray(Image.open(T+n+'_d.jpg').convert('L').resize((512,512),3),'f4'); a=(a/a.mean()-1)*1.6+.86
    Image.fromarray((a.clip(0,1)*255).astype('u1')).save(O+o+'.jpg',quality=85)
Image.open(T+'cherry_veneer_d.jpg').rotate(90).resize((512,512),3).save(O+'madera.jpg',quality=85)
