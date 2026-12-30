# SPDX-License-Identifier: GPL-3.0-or-later
from math import sin,cos,tau,copysign
from mathutils import Matrix,Vector
from carbon_bmesh_kit import LoftedGridModel,build_tube_loop,build_swept_woven_strap

def build_open(q,sections,w,h,d,mats,coll):
    fam='civil_backpack'
    objs=[]
    opened=q['state']=='open'
    flags=q['features']
    if opened:
        dx,dz=[a-b for a,b in zip(q['lid']['center'],q['body']['center'])]
        top=-dz>abs(dx)
        if not top and dx<=0:raise ValueError('Need a clear upward or right-hand cover')
        ow,oh=q['opening']
        lw,lh=q['cover']
        W=.154 if top else .16
        H=W*max(.78,min(1.45,oh/ow if top else lh/lw))
        D=.118 if top else .098
        tilt=-.68 if top else -.35
        yaw=-.52 if top else .045
    else:
        top=False
        H=.223
        W=H*max(.59,min(.84,q['aspect']*.95))
        D=.091
        yaw=-.45 if 'pair' in flags else 0
        tilt=0
    rot=Matrix.Rotation(yaw,3,'Z')@Matrix.Rotation(tilt,3,'X')
    roll=0 if not opened else (.13 if top else .31)
    rot=Matrix.Rotation(roll,3,'Y')@rot
    def transform(p):return rot@Vector(p)
    def tint(key,name,rgb,k):
        mat=mats[key]
        mat.name=name
        mat.diffuse_color=(*(max(.004,c*k) for c in rgb),1.)
        mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=mat.diffuse_color
        return mat
    shell=tint('fabric_primary','Outer_Twill',q['shell_rgb'],.43 if top else .21 if opened else .39)
    lining=tint('velcro_loop','Pack_Lining',q.get('lining_rgb',q['shell_rgb']),.9)
    cover=tint('fabric_secondary','Panel_Nylon',q.get('lid_rgb',q['shell_rgb']),.20 if opened else .39)
    web=tint('webbing_stitched','Woven',[.045,.041,.04],.34)
    def loft(name,rows,material,inside=None):
        model=LoftedGridModel('fabric_primary')
        model.add_grid([[transform(p) for p in row] for row in rows],cycle=True,cap_ends=True)
        ob=model.to_object(name,material,coll,asset_family=fam,piece_group='shell')
        if inside:
            ob.data.materials.append(lining)
            for f in ob.data.polygons:
                if min(f.vertices)>=inside*len(rows[0]):f.material_index=1
        objs.append(ob)
    def edge(name,path,r=.0025,loop=True,key='piping_seam'):
        objs.append(build_tube_loop(name,[transform(p) for p in path],r,mats[key],coll,band=key,sides=6,closed=loop,piece_group='binding',asset_family=fam))
    def belt(name,path,width,axis=(1,0,0)):
        objs.append(build_swept_woven_strap(name,[transform(p) for p in path],width=width,thickness=.006,mat=web,coll=coll,width_axis_fn=lambda t:transform(axis),asset_family=fam))
    def sp(v,e=.55):return copysign(abs(v)**e,v)
    N=48
    angles=[tau*i/N for i in range(N)]
    def ring(y,r,lip=0):
        row=[]
        for t in angles:
            x,z=sp(cos(t)),sp(sin(t))
            fold=.0024*sin(9*t+12*y)+.0018*sin(16*t-33*y)
            u=(W*r+fold*r)*x*(1-.045*z)
            v=(H*r+fold*r)*z
            sag=(.034*max(0,-z)**4*(1-x*x)+.008*sin(3*t)) if top else .004*sin(5*t)
            if opened:
                # Bounded variation from the observed opening profile.
                profile=q['body']['inner']
                idx=round(-t*len(profile)/tau)%len(profile)
                delta=max(-.12,min(.12,profile[idx]*len(profile)/sum(profile)-1))
                u*=1+lip*.56*delta
                v*=1+lip*.62*delta
                if top:
                    v+=lip*.022*max(0,-z)**3*(sin(x*4.4)-.35)
                    sag+=.024*sin(4*x+.5)*max(0,-z)**3
            u+=r*.004*x*sin(9*z+22*y)*abs(x)**3
            row.append((u,y+lip*sag,v))
        return row
    rows=[ring(D*f,r,l) for f,r,l in [(1.06,.5,0),(1,.86,0),(.85,.96,0),(.64,1,0),(.26,1.014,0),(-.18,1.02,0),(-.59,1,.18),(-.84,.97,.54),(-.98,.945,1)]]
    if opened:
        rows.extend(ring(D*f,r,l) for f,r,l in [(-1,.92,1),(-.99,.886,1),(-.85,.88,.56),(-.48,.90,.2),(.12,.915,0),(.59,.907,0),(.73,.86,0),(.81,.72,0),(.85,.34,0)])
    else:
        rows.extend([ring(-1.04*D,.86),ring(-1.08*D,.52)])
    loft('OpenPack_Shell' if opened else 'Travel_Body',rows,shell,10 if opened else None)
    for j in [3,7,8,9]:
        edge('Mouth_Welt' if j==9 and opened else 'Gusset_'+str(j),rows[j][::2],.0035 if j==9 else .0029,True,'zipper_coil' if j==8 else 'piping_seam')
    for side in (-1,1):
        at=0 if side>0 else N//2
        path=[rows[k][at] for k in range(2,9)]
        edge('Side_join'+str(side),path,.0027,False)
    if opened or 'pair' in flags:
        idx=N-4 if not top else N-8
        x,y,z=rows[8][idx]
        belt('Zip_Tab',[(x,y,z),(x+.009,y-.015,z-.017),(x+.012,y-.018,z-.052)],.011)
    def face(name,fn,material):
        layers=[]
        for r,b in [(.44,.008),(.91,.007),(.986,.004),(1,0),(.986,-.006),(.925,-.012),(.73,-.014),(.61,-.016),(.49,-.017),(.36,-.018),(.21,-.018)]:
            layers.append([fn(sp(cos(t)) *r,sp(sin(t))*r,b) for t in angles])
        loft(name,layers,material)
        edge(name+'_Roll',layers[4][::2],.0036)
        edge(name+'_Seam',layers[5][::2],.0017,True,'zipper_coil')
    if opened:
        L=2*W*max(.81,min(1.23,lh/lw)) if top else W*1.82
        def lid(x,z,b):
            if top:
                s=(z+1)/2
                return (x*W*(.946-.09*s+.022*sin(7*z)),-D+.018+-L*.35*s+b-.043*x*x+.009*sin(6*z+x),H*.88+L*.93*s-.009*x*x)
            s=(1-x)/2
            return (W*.91-L*.78*s+b*.68,-D+.008-L*.63*s+b*.72-.012*z*z,H*.95*z+.025*s)
        face('OpenPack_Flap',lid,cover)
        if top:
            edge('Lid_Lining_Seam',[lid(x,-.48+.11*x*x,-.018) for x in (-.83,-.57,-.3,0,.3,.57,.83)],.003,False)
            belt('Fold_Bridge',[(0,-D+.022,H*.91),(0,-D,H*.94),lid(0,-.94,0),lid(0,-.82,0)],W*1.26)
            if 'tab' in flags:
                belt('Lid_Retainer',[lid(.18,z,-.024) for z in (.7,.42,.18,-.26)],.027)
        else:
            belt('Fold_Bridge',[(W*.91,-D+.023,0),(W*.93,-D,0),lid(.88,0,0)],H*1.35,(0,0,1))
            for j,z in enumerate([-.2,.1]):
                belt('Facing_'+str(j),[lid(x,z,-.02) for x in (-.85,-.46,0,.46,.85)],.018,(0,0,1))
    else:
        l,t,r,b=q['pocket']
        if 'front' in q:
            a,c,e,f=q['front']
            l,t,r,b=(l-a)/(e-a),(t-c)/(f-c),(r-a)/(e-a),(b-c)/(f-c)
            if not (0<=l<r<=1 and 0<=t<b<=1):raise ValueError('Pocket must be on the front face')
        def pocket(x,z,k):
            return (W*.94*(l+r-1+(r-l)*x),-D*1.05-.017*(1-x*x)+.014*(x*x+z*z)+k+.004*sin(24*z+x)*max(0,1-x*x),H*.958*(1-t-b+(b-t)*z))
        if 'pair' in flags:
            for side in (-1,1):
                for j in (-1,1):
                    edge('Gusset_contour'+str(side)+str(j),[(side*(W*(1.018-.06*t*t)),D*t,H*(j*.2+.035*t)) for t in (-.69,-.31,.05,.32,.57)],.003,False)
        face('Travel_Pocket',pocket,cover)
        edge('Pocket_Zip',[pocket(x,.56-.18*x*x,-.019) for x in (-.89,-.6,-.3,0,.3,.6,.89)],.003,False,'zipper_coil')
        if 'tab' in flags:
            face('Pocket_Facing',lambda x,z,k:pocket(.91*x,.68+.27*z,k-.024),shell)
            for i in (-1,1):edge('Dart'+str(i),[pocket(i*(.54+.22*z*z),z,-.017) for z in (-.9,-.61,-.3,0,.37,.76)],.0019,False)
    if 'pair' in flags:
        for i in (-1,1):
            belt('Harness_'+str(i),[(W*x*i,D*y,H*z) for x,y,z in [(.45,.73,.86),(.53,1.39,.93),(.62,1.86,.67),(.78,1.88,.03),(.86,1.44,-.58),(.82,.71,-.76)]],.043)
    if 'handle' in flags:
        belt('Carry',[(W*x,.025,H*z) for x,z in [(-.38,.95),(-.27,1.07),(0,1.11),(.27,1.07),(.38,.95)]],.026,(0,1,0))
    if 'drop' in flags:
        belt('Webbing_End',[(W*.96,0,0),(W*1.09,.024,-.032),(W*1.15,.108,-.105),(W*1.19,.19,-.19)],.021)
    return dict(objects=objs,family=fam,params_used=dict(estimated_half_extents=[W,D,H],estimated_rotation=[tilt,yaw],estimated_roll=roll,opening='top' if top else 'side' if opened else 'closed'))
