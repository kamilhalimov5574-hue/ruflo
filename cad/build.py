# pip install cadquery ezdxf
from pathlib import Path
import cadquery as cq
import ezdxf
from ezdxf.enums import TextEntityAlignment

out = Path(__file__).resolve().parent
# Axis X; flange front at X=0, port along +Z. Dimensions in mm.
def cyl(r, length, origin, direction=(1,0,0)):
    return cq.Solid.makeCylinder(r,length,cq.Vector(*origin),cq.Vector(*direction))

# Convex hull of the round center and the two mounting ears, made of tangent arcs.
from math import sqrt
u, v = 10/26, sqrt(1-(10/26)**2)
a,b,c,d = 20*u,20*v,26+10*u,10*v
flange = (cq.Workplane('YZ').moveTo(a,b).threePointArc((0,20),(-a,b))
          .lineTo(-c,d).threePointArc((-36,0),(-c,-d)).lineTo(-a,-b)
          .threePointArc((0,-20),(a,-b)).lineTo(c,-d)
          .threePointArc((36,0),(c,d)).close().extrude(10).val())
part = flange.fuse(cyl(14,94,(-6,0,0)),cyl(16,6,(88,0,0)),cyl(16,16,(46,0,12),(0,0,1)))
part = part.cut(cyl(11,102,(-7,0,0)),cyl(12.5,4,(-7,0,0)),cyl(12.5,4,(91,0,0)),
                cyl(11,10,(46,0,19),(0,0,1)),
                *(cyl(r,16,(x,0,4),(0,0,1)) for x,r in [(42,1.25),(50,2)]),
                *(cyl(3.5,12,(-1,y,0)) for y in [-26,26])).clean()
assert part.isValid() and len(part.Solids()) == 1
cq.exporters.export(part,str(out/'housing.step'))

# Reference sketch: longitudinal view and flange end view, 1 drawing unit = 1 mm.
doc = ezdxf.new(); doc.units = 4
m = doc.modelspace()
for name,color,kind in [('OUTLINE',7,'CONTINUOUS'),('CENTER',4,'CENTER'),('HIDDEN',8,'DASHED'),('NOTES',2,'CONTINUOUS')]:
    if kind not in doc.linetypes:
        doc.linetypes.new(kind,dxfattribs={'pattern': [6,4,-2] if kind=='DASHED' else [12,7,-2,1,-2]})
    doc.layers.new(name,dxfattribs={'color':color,'linetype':kind})
def line(p,q,layer='OUTLINE'): m.add_line(p,q,dxfattribs={'layer':layer})
def txt(s,x,y): m.add_text(s,dxfattribs={'height':2.8,'layer':'NOTES'}).set_placement((x,y),align=TextEntityAlignment.LEFT)
m.add_lwpolyline([(-6,-14),(0,-14),(0,-20),(10,-20),(10,-14),(88,-14),(88,-16),(94,-16),(94,16),(88,16),(88,14),(62,14),(62,28),(30,28),(30,14),(10,14),(10,20),(0,20),(0,14),(-6,14)],close=True,dxfattribs={'layer':'OUTLINE'})
for z in [-11,11]: line((-6,z),(94,z),'HIDDEN')
for x in [35,57]: line((x,28),(x,19),'HIDDEN')
line((35,19),(57,19),'HIDDEN')
line((-12,0),(100,0),'CENTER'); line((46,11),(46,33),'CENTER')
# End profile: straight tangents alternating with circular arcs (semicircle bulge formula).
from math import atan2,tan,pi
angle=atan2(b,a); ear=atan2(d,c-26)
m.add_lwpolyline([(150+a,b,tan((pi-2*angle)/4)),(150-a,b,0),(150-c,d,tan(ear/2)),(150-c,-d,0),(150-a,-b,tan((pi-2*angle)/4)),(150+a,-b,0),(150+c,-d,tan(ear/2)),(150+c,d,0)],format='xyb',close=True,dxfattribs={'layer':'OUTLINE'})
for x,r in [(150,14),(150,12.5),(124,3.5),(176,3.5)]: m.add_circle((x,0),r)
m.add_circle((150,0),11,dxfattribs={'layer':'HIDDEN'})
line((109,0),(191,0),'CENTER'); line((150,-24),(150,24),'CENTER')
txt('LONGITUDINAL VIEW',-6,37); txt('FLANGE END VIEW',114,37)
txt('L=100; BODY DIA 28; BORE DIA 22',-6,-29)
txt('PORT DIA 32; RECESS DIA 22 x 9',-6,-35)
txt('2 x DIA 7; CENTERS 52',114,-29)
txt('FLANGE 72 x 40 x 10',114,-35)
txt('REFERENCE ONLY - ESTIMATED FROM PHOTOS - mm',-6,-47)
doc.set_modelspace_vport(105,center=(89,-4)); doc.saveas(out/'housing.dxf')
