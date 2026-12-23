"""Polygon nesting and remnant piecing for the solver's real cover panels.

Separating axes include every edge of both convex polygons. Optimization moves
and rotates panels, including their allowances; Shapely verifies the result.
"""
import argparse
from dataclasses import replace
import json
import math
from pathlib import Path
import time

import numpy as np
from scipy.optimize import minimize

from . import cover as c


def convex_regions(geometry):
    """Convex partition, merging triangulation edges whenever possible."""
    import shapely
    if geometry.is_empty:return []
    polygons=[geometry] if geometry.geom_type=='Polygon' else list(geometry.geoms)
    result=[]
    for polygon in polygons:
        if polygon.area<1e-6:continue
        if polygon.convex_hull.area-polygon.area<1e-6:
            result.append(polygon);continue
        tris=list(shapely.constrained_delaunay_triangles(polygon).geoms)
        changed=True
        while changed:
            changed=False
            for i in range(len(tris)):
                for j in range(i):
                    if not tris[i].intersects(tris[j]):continue
                    union=tris[i].union(tris[j])
                    if union.geom_type=='Polygon' and union.convex_hull.area-union.area<1e-5:
                        tris[j]=union;tris.pop(i);changed=True;break
                if changed:break
        result.extend(tris)
    return result


def remnant_cut(part,matrix,shift,pocket,root,opts):
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    canonical=(np.array(orient(part,sign=1).exterior.coords[:-1])-shift)@matrix
    if part.area<1e-7 or np.min(np.linalg.norm(np.roll(canonical,-1,axis=0)-canonical,axis=1))<1e-7:return None
    changed=True
    while changed and len(canonical)>3:
        changed=False
        for i in range(len(canonical)):
            u=canonical[i]-canonical[i-1];v=canonical[(i+1)%len(canonical)]-canonical[i]
            if abs(u[0]*v[1]-u[1]*v[0])<1e-5:
                canonical=np.delete(canonical,i,axis=0);changed=True;break
    source=np.asarray(root['finished']);allowances=[]
    for a,b in zip(canonical,np.roll(canonical,-1,axis=0)):
        allowance=opts['seam_allowance_in']
        for i,(u,v) in enumerate(zip(source,np.roll(source,-1,axis=0))):
            edge=v-u
            cross=lambda p:abs(edge[0]*(p-u)[1]-edge[1]*(p-u)[0])/np.linalg.norm(edge)
            if max(cross(a),cross(b))<1e-5:allowance=root['allowances_in'][i];break
        allowances.append(allowance)
    from shapely.ops import unary_union
    bands=[]
    for a,b,allowance in zip(canonical,np.roll(canonical,-1,axis=0),allowances):
        edge=b-a;normal=np.array([edge[1],-edge[0]])/np.linalg.norm(edge)
        bands.append(Polygon(np.array([a,b,b+normal*allowance,a+normal*allowance])@matrix.T+shift))
    # Avoid enormous wasted tips at acute splice corners, while retaining the
    # full seam-width buffer and each declared straight-edge allowance.
    cut_poly=unary_union([part.buffer(opts['seam_allowance_in'],join_style='mitre',mitre_limit=2),*bands]).convex_hull.intersection(pocket)
    if cut_poly.geom_type!='Polygon' or cut_poly.interiors or not cut_poly.buffer(1e-5).covers(part.buffer(opts['seam_allowance_in'],quad_segs=8)):return None
    # Each edge keeps its entire declared allowance, including a full one-inch
    # strip at a true hem. Only protruding corner tips may be clipped.
    for band in bands:
        if not cut_poly.buffer(1e-5).covers(band):return None
    placed_cut=np.array(orient(cut_poly,sign=1).exterior.coords[:-1])
    return canonical,allowances,cut_poly,placed_cut,(placed_cut-shift)@matrix


def splice_remnants(developed, placed, max_parts=180,checkpoint=None,resume=False):
    """Retain full panels and cut the remaining facets from verified offcuts.

    Every extra cut gets its own sewing allowance. Coverage is checked as a
    polygon union on each original solver facet, not merely an area total.
    """
    from shapely.geometry import Polygon,box
    from shapely.geometry.polygon import orient
    from shapely.ops import unary_union
    opts=developed['options'];width=opts['roll_width_in'];length=opts['roll_length_in'];gap=opts['cut_gap_in']
    roll=box(0,0,length,width);reserved=box(length-24,0,length,width);released=False
    initial=box(0,0,length-24,width);kept=[];pending=[]
    for p in placed:
        if initial.covers(Polygon(p['placed_cut'])):kept.append(p)
        else:pending.append(p)
    free=initial.difference(unary_union([Polygon(p['placed_cut']).buffer(gap,join_style='mitre') for p in kept]))
    roots={p['face']:p for p in developed['pieces']}
    todo=[(f,Polygon(roots[f]['finished'])) for p in pending for f in p['faces']]
    if resume and checkpoint and checkpoint.exists():
        import shapely
        saved=json.loads(checkpoint.read_text(encoding='utf-8'))
        assert saved['options']==opts and saved['omitted']==developed['omitted']
        kept=saved['pieces'];todo=[(f,shapely.from_wkt(wkt)) for f,wkt in saved['todo']]
        released=saved.get('released',False)
        free=(roll if released else initial).difference(unary_union([Polygon(p['placed_cut']).buffer(gap,join_style='mitre') for p in kept]))
    print('remnant piecing: whole',len(kept),'unfinished faces',len(todo),'free area',free.area/144,flush=True)
    while todo and len(kept)<max_parts:
        if sum(p.area for _,p in todo)<.05:
            try:c.verify(c.finish(developed,kept))
            except AssertionError:pass
            else:return kept
        if not released and sum(p.area for _,p in todo)<6*144:
            released=True
            free=roll.difference(unary_union([Polygon(p['placed_cut']).buffer(gap,join_style='mitre') for p in kept]))
            print('released reserved finishing cloth',flush=True)
        # Large pieces first; all remnants remain in the ledger.
        todo.sort(key=lambda item:-item[1].area)
        face,remainder=todo.pop(0);root=roots[face];source=np.asarray(root['finished'])
        # Erode real cloth boundaries only. Eroding every triangulation cell
        # would waste seam-width strips along imaginary partition lines.
        pockets=sorted(convex_regions(free.buffer(-opts['seam_allowance_in']-1e-5,join_style='mitre')),key=lambda p:-p.area)
        pockets+=convex_regions(free.buffer(-opts['hem_allowance_in']-1e-5,join_style='mitre'))
        best=None
        for pocket in pockets:
            inner=pocket
            if inner.is_empty or inner.area<1e-5:continue
            if best and inner.area<=best[0]+1e-5:continue
            inner=inner.simplify(1e-6,preserve_topology=True)
            pv=np.array(inner.exterior.coords[:-1]);rv=np.array(remainder.exterior.coords[:-1])
            pa=np.arctan2(*(np.roll(pv,-1,axis=0)-pv)[:,::-1].T)
            ra=np.arctan2(*(np.roll(rv,-1,axis=0)-rv)[:,::-1].T)
            angles={0.,math.pi/2,math.pi,3*math.pi/2}
            angles.update(round(float((a-b+turn)%(2*math.pi)),5) for a in pa for b in ra for turn in (0,math.pi))
            for angle in angles:
                co,si=math.cos(angle),math.sin(angle);matrix=np.array([[co,-si],[si,co]])
                rotated=rv@matrix.T
                shifts=[a-b for a in pv for b in rotated]
                shifts.append(pv.mean(axis=0)-rotated.mean(axis=0))
                for shift in shifts:
                    intersection=inner.intersection(Polygon(rotated+shift))
                    if intersection.is_empty or intersection.geom_type!='Polygon':continue
                    if best is None or intersection.area>best[0]+1e-5:
                        prepared=remnant_cut(intersection,matrix,shift,free,root,opts)
                        if prepared is not None:best=(intersection.area,intersection,matrix,shift,pocket,prepared)
            if best and best[0]>=remainder.area-1e-5:break
        if best is None or best[0]<1e-5:
            raise RuntimeError(f'No useful remnant for F{face+1}: {remainder.area/144:.3f} sq ft; free {free.area/144:.3f}')
        _,part,matrix,shift,pocket,prepared=best
        canonical,allowances,cut_poly,placed_cut,cut=prepared
        if not free.buffer(1e-5).covers(cut_poly):raise RuntimeError('Remnant allowance extends beyond available cloth')
        world=np.asarray(root['face_world'][0]);flat=np.asarray(root['face_flat'][0])
        basis=np.linalg.lstsq(np.column_stack((flat,np.ones(len(flat)))),world,rcond=None)[0]
        part_world=np.column_stack((canonical,np.ones(len(canonical))))@basis
        p={**root,'finished':canonical.tolist(),'cut':cut.tolist(),'placed_cut':placed_cut.tolist(),
           'placed_finished':(canonical@matrix.T+shift).tolist(),'placed_fold':None,
           'face_flat':[canonical.tolist()],'face_world':[part_world.tolist()],
           'allowances_in':allowances,'cut_area_in2':float(cut_poly.area),'finished_area_in2':float(Polygon(canonical).area),
           'splice':True}
        kept.append(p)
        free=free.difference(cut_poly.buffer(gap,join_style='mitre'))
        difference=remainder.difference(Polygon(canonical).buffer(1e-7))
        todo.extend((face,region) for region in convex_regions(difference) if region.area>1e-4)
        if checkpoint:
            checkpoint.write_text(json.dumps({'options':opts,'omitted':developed['omitted'],'pieces':kept,'released':released,
                                             'todo':[(f,p.wkt) for f,p in todo]}),encoding='utf-8')
        print('remnant piece',len(kept),f'F{face+1}',round(part.area/144,3),'remaining',round(sum(p.area for _,p in todo)/144,3),'free',round(free.area/144,3),flush=True)
    if todo:raise RuntimeError('Remnant piece limit reached; no fit claimed')
    return kept


def patches(developed, max_faces=5,convex_only=True):
    """Enumerate exact convex facet nets, with no closed curved vertex."""
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    t=c._geometry();opts=developed['options'];covered={f for p in developed['pieces'] for f in p['faces']}
    scale=opts['cover_radius_in']/t.sphere_radius_in/(1-opts['shrinkage'])
    neighbours={i:set() for i in covered}
    for edge in t.edges.values():
        for f in set(edge.adjacent_faces)&covered:
            neighbours[f].update(set(edge.adjacent_faces)&covered-{f})
    records={};queue=[]
    for f in covered:
        face=t.faces[f];flat=c._flat(t.vertices[list(face.vertices)]*scale)
        mapping=dict(zip(face.vertices,flat));queue.append((frozenset([f]),mapping,{f:flat}))
    seen=set()
    while queue:
        faces,mapping,flats=queue.pop()
        if faces in seen:continue
        seen.add(faces)
        union=Polygon(next(iter(flats.values())))
        for flat in list(flats.values())[1:]:union=union.union(Polygon(flat))
        if union.geom_type!='Polygon' or union.interiors or (convex_only and union.convex_hull.area-union.area>1e-5):continue
        outline=np.asarray(orient(union,sign=1).exterior.coords[:-1])
        ids=[min(mapping,key=lambda v:np.linalg.norm(mapping[v]-p)) for p in outline]
        allowances=[]
        for a,b in zip(ids,ids[1:]+ids[:1]):
            edge=t.edges[tuple(sorted((a,b)))]
            boundary=not any(f in covered-faces for f in edge.adjacent_faces)
            allowances.append(opts['hem_allowance_in'] if boundary else opts['seam_allowance_in'])
        if convex_only:cut=c._offset(outline,allowances)
        else:
            from shapely.ops import unary_union
            bands=[]
            for a,b,d in zip(outline,np.roll(outline,-1,axis=0),allowances):
                edge=b-a;n=np.array([edge[1],-edge[0]])/np.linalg.norm(edge)
                bands.append(Polygon([a,b,b+n*d,a+n*d]))
            cut_shape=unary_union([union.buffer(opts['seam_allowance_in'],join_style='mitre',mitre_limit=2),*bands]).buffer(0)
            if cut_shape.geom_type!='Polygon' or cut_shape.interiors:continue
            cut=np.asarray(orient(cut_shape,sign=1).exterior.coords[:-1])
        rots=c._rotations(cut,opts['roll_width_in'])
        bounds=[]
        for angle in rots:
            co,si=math.cos(angle),math.sin(angle);matrix=np.array([[co,-si],[si,co]])
            span=np.ptp(cut@matrix.T,axis=0)
            if span[1]<=opts['roll_width_in']+1e-5:bounds.append(span)
        if not bounds:continue
        ordered=sorted(faces);folds=[]
        for edge in t.edges.values():
            if len(set(edge.adjacent_faces)&faces)==2:
                a,b=edge.vertices if hasattr(edge,'vertices') else (None,None)
                if a in mapping and b in mapping:folds.append([mapping[a].tolist(),mapping[b].tolist()])
        records[faces]={'face':ordered[0],'faces':ordered,'finished':outline.tolist(),'cut':cut.tolist(),
                        'face_flat':[flats[f].tolist() for f in ordered],
                        'face_world':[(t.vertices[list(t.faces[f].vertices)]*scale*(1-opts['shrinkage'])).tolist() for f in ordered],
                        'cut_area_in2':float(Polygon(cut).area),'finished_area_in2':float(union.area*(1-opts['shrinkage'])**2),
                        'folds':folds,'bbox_length':float(min(b[0] for b in bounds)),
                        'allowances_in':allowances,'allowance_style':'offset' if convex_only else 'bands'}
        if len(faces)>=max_faces:continue
        for child in set.union(*(neighbours[f] for f in faces))-faces:
            face=t.faces[child]
            attached=[f for f in faces if len(set(t.faces[f].vertices)&set(face.vertices))==2]
            if not attached:continue
            parent=t.faces[attached[0]];shared=sorted(set(parent.vertices)&set(face.vertices))
            i,j=shared;k=next(v for v in face.vertices if v not in shared)
            ai,aj=mapping[i],mapping[j];u=(aj-ai)/np.linalg.norm(aj-ai);normal=np.array([-u[1],u[0]])
            L=np.linalg.norm(aj-ai);ri=np.linalg.norm(t.vertices[k]-t.vertices[i])*scale;rj=np.linalg.norm(t.vertices[k]-t.vertices[j])*scale
            x=(ri*ri-rj*rj+L*L)/(2*L);h=math.sqrt(max(0,ri*ri-x*x))
            other=mapping[next(v for v in parent.vertices if v not in shared)]
            point=ai+u*x-normal*(1 if np.dot(other-ai,normal)>0 else -1)*h
            if k in mapping and np.linalg.norm(mapping[k]-point)>1e-5:continue
            mapping2={**mapping,k:point};flat=np.array([mapping2[v] for v in face.vertices])
            if union.intersection(Polygon(flat)).area>1e-5:continue
            queue.append((faces|{child},mapping2,{**flats,child:flat}))
    return list(records.values())


def choose_patches(developed, candidates, seed=0,piece_penalty=0,minimize_count=False):
    from scipy.optimize import milp, Bounds, LinearConstraint
    covered=sorted({f for p in developed['pieces'] for f in p['faces']})
    A=np.array([[int(f in p['faces']) for p in candidates] for f in covered])
    rng=np.random.default_rng(seed)
    # Low seam area and long panels that use the actual width efficiently.
    costs=np.array([p['bbox_length']*72*.65+p['cut_area_in2']*.35+piece_penalty for p in candidates])
    costs*=rng.uniform(.97,1.03,len(costs)) if seed else 1
    constraints=[LinearConstraint(A,1,1)]
    if minimize_count:
        first=milp(np.ones(len(costs)),integrality=np.ones(len(costs)),bounds=Bounds(0,1),constraints=constraints,options={'time_limit':20})
        if first.x is None:raise RuntimeError('No complete panel partition')
        count=round(float(first.x.sum()))
        print('fewest panels in the enumerated candidate set',count,'solver gap',getattr(first,'mip_gap',None),flush=True)
        constraints.append(LinearConstraint(np.ones((1,len(costs))),count,count))
    solved=milp(costs,integrality=np.ones(len(costs)),bounds=Bounds(0,1),
                constraints=constraints,options={'time_limit':10})
    if solved.x is None:raise RuntimeError('No complete panel partition')
    chosen=[p for p,x in zip(candidates,solved.x) if x>.5]
    print('patch partition', [len(p['faces']) for p in chosen], 'area',sum(p['cut_area_in2'] for p in chosen)/144,flush=True)
    return chosen


def compact(pieces, width, length, gap, seconds=120, seed=1):
    """Return the best placement, with a real cutting gap, or an honest failure."""
    rng=np.random.default_rng(seed)
    n=len(pieces); k=max(len(p['placed_cut']) for p in pieces)
    points=np.zeros((n,k,2)); mask=np.zeros((n,k),bool); centers=[]
    for i,p in enumerate(pieces):
        poly=np.asarray(p['placed_cut'])/width
        center=poly.mean(axis=0);centers.append(center)
        points[i,:len(poly)]=poly-center
        points[i,len(poly):]=poly[-1]-center
        mask[i,:len(poly)]=True
    centers=np.asarray(centers)
    # Unit outward edge normals in each panel's starting orientation.
    normals=np.zeros_like(points)
    for i,p in enumerate(pieces):
        v=points[i,:len(p['placed_cut'])];edges=np.roll(v,-1,axis=0)-v
        normals[i,:len(v)]=np.column_stack((edges[:,1],-edges[:,0]))/np.linalg.norm(edges,axis=1)[:,None]
    ii,jj=np.triu_indices(n,1)
    axis_valid=np.concatenate((mask[ii],mask[jj]),axis=1)
    row=np.arange(len(ii)); target=length/width; clearance=(gap+0.0001)/width

    def objective(q):
        q=q.reshape(n,3); a=q[:,2];co=np.cos(a);si=np.sin(a)
        rot=np.stack((np.stack((co,-si),axis=1),np.stack((si,co),axis=1)),axis=1)
        v=np.einsum('nkl,nml->nkm',points,rot)
        axes=np.einsum('nkl,nml->nkm',normals,rot)
        ax=np.concatenate((axes[ii],axes[jj]),axis=1)
        vi=v[ii];vj=v[jj];d=q[jj,:2]-q[ii,:2]
        pi=np.einsum('pvd,pad->pav',vi,ax)
        pj=np.einsum('pvd,pad->pav',vj,ax)
        pi_max=np.where(mask[ii,None,:],pi,-1e20);pi_min=np.where(mask[ii,None,:],pi,1e20)
        pj_max=np.where(mask[jj,None,:],pj,-1e20);pj_min=np.where(mask[jj,None,:],pj,1e20)
        delta=np.einsum('pd,pad->pa',d,ax)
        plus=delta+pj_min.min(axis=2)-pi_max.max(axis=2)
        minus=-delta+pi_min.min(axis=2)-pj_max.max(axis=2)
        sep=np.where(axis_valid,np.maximum(plus,minus)-clearance,-1e20)
        chosen=sep.argmax(axis=1);depth=np.maximum(0,-sep[row,chosen])
        sign=np.where(plus[row,chosen]>=minus[row,chosen],1.,-1.)
        normal=ax[row,chosen]*sign[:,None]
        iidx=np.where(sign>0,pi_max[row,chosen].argmax(axis=1),pi_min[row,chosen].argmin(axis=1))
        jidx=np.where(sign>0,pj_min[row,chosen].argmin(axis=1),pj_max[row,chosen].argmax(axis=1))
        ip=vi[row,iidx];jp=vj[row,jidx]
        perp=lambda z:np.stack((-z[...,1],z[...,0]),axis=-1)
        dot=lambda x,y:np.einsum('pd,pd->p',x,y)
        turn=dot(perp(normal),d+jp-ip)
        gi=-dot(normal,perp(ip))+np.where(chosen<k,turn,0)
        gj=dot(normal,perp(jp))+np.where(chosen>=k,turn,0)
        grad=np.zeros_like(q);weight=-2*depth
        np.add.at(grad[:,:2],ii,-weight[:,None]*normal)
        np.add.at(grad[:,:2],jj,weight[:,None]*normal)
        np.add.at(grad[:,2],ii,weight*gi);np.add.at(grad[:,2],jj,weight*gj)
        energy=float(depth@depth)
        # Four exact support distances to the actual rectangle.
        for dim,bound in ((0,target),(1,1.0)):
            coord=v[:,:,dim]+q[:,None,dim]
            for upper in (False,True):
                idx=np.where(mask,coord,-1e20 if upper else 1e20).argmax(axis=1) if upper else np.where(mask,coord,1e20).argmin(axis=1)
                chosen_coord=coord[np.arange(n),idx]
                pen=np.maximum(0,chosen_coord-bound if upper else -chosen_coord)
                w=2*pen*(1 if upper else -1)
                energy+=float(pen@pen)*4
                grad[:,dim]+=w*4
                grad[:,2]+=w*perp(v[np.arange(n),idx])[:,dim]*4
        return energy,grad.ravel()

    start=np.column_stack((centers,np.zeros(n)))
    if __import__('os').environ.get('COVER_CHECK_GRADIENT'):
        from scipy.optimize import check_grad
        q=start.ravel()+rng.normal(0,.02,n*3)
        print('gradient error',check_grad(lambda q:objective(q)[0],lambda q:objective(q)[1],q),flush=True)
    extent=max(max(x for x,y in p['placed_cut']) for p in pieces)/width
    start[:,0]*=min(1,target/extent)
    best=start.copy();best_value=math.inf;deadline=time.monotonic()+seconds;attempt=0
    while time.monotonic()<deadline:
        trial=start.copy() if attempt==0 else best.copy()
        if attempt:
            selected=rng.choice(n,size=max(2,n//4),replace=False)
            trial[selected,:2]+=rng.normal(0,.10 if attempt%5 else .5,(len(selected),2))
            trial[selected,2]+=rng.normal(0,.18 if attempt%5 else 1.5,len(selected))
        solved=minimize(objective,trial.ravel(),jac=True,method='L-BFGS-B',
                        options={'maxiter':1200,'ftol':1e-15,'gtol':1e-10,'maxls':40,'maxcor':15})
        attempt+=1
        if solved.fun<best_value:
            best_value=float(solved.fun);best=solved.x.reshape(n,3).copy()
            print(f'compact {attempt}: overlap energy {best_value:.9g}',flush=True)
        if best_value<1e-15:break
    placed=[]
    for i,p in enumerate(pieces):
        a=best[i,2];matrix=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
        def transform(poly):return ((np.asarray(poly)/width-centers[i])@matrix.T+best[i,:2]).__mul__(width).tolist()
        placed.append({**p,'placed_cut':transform(p['placed_cut']),
                       'placed_finished':transform(p['placed_finished']),
                       'placed_fold':transform(p['placed_fold']) if p.get('placed_fold') else None})
    return placed,best_value


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--faces',type=int,default=34)
    ap.add_argument('--seconds',type=int,default=120)
    ap.add_argument('--grouping',choices=('triangles','pairs','patches'),default='pairs')
    ap.add_argument('--seed',type=int,default=1)
    ap.add_argument('--splice',action='store_true')
    ap.add_argument('--resume',action='store_true')
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    opts=c.CoverOptions(covered_faces=args.faces,seam_allowance_in=.5,hem_allowance_in=1,grouping='triangles' if args.grouping=='patches' else args.grouping)
    topology=c._geometry();_,section,bottom,lower=c._door(topology,math.radians(opts.door_azimuth_deg))
    # Prefer larger lower-tier facets when extra omissions are needed. The
    # complete crown, middle tier and upper door half always remain covered.
    def facet_area(face):
        a,b,d=topology.vertices[list(topology.faces[face].vertices)]
        return np.linalg.norm(np.cross(b-a,d-a))/2
    extra=sorted(lower-bottom,key=lambda f:(-facet_area(f),f))
    omitted=bottom|set(extra[:37-args.faces])
    developed=c.develop(opts,omitted)
    if args.grouping=='patches':
        candidates=patches(developed)
        print('patch candidates',len(candidates),'max faces',max(len(p['faces']) for p in candidates),flush=True)
        developed['pieces']=choose_patches(developed,candidates,args.seed)
    print('omitted',sorted(omitted),'cut area',sum(p['cut_area_in2'] for p in developed['pieces'])/144,flush=True)
    placed=c._pack(developed['pieces'],opts.roll_width_in,opts.cut_gap_in)
    result=c.finish(developed,placed)
    print('initial length',result['used_length_in'],flush=True)
    if args.splice:
        individual=c.develop(replace(opts,grouping='triangles'),omitted)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        placed=splice_remnants(individual,placed,checkpoint=args.output.with_suffix('.checkpoint.json'),resume=args.resume)
        result=c.finish(individual,placed)
        c.verify(result)
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
        print('VERIFIED PIECED FIT',result['used_length_in'],result['cut_area_ft2'],flush=True)
        return
    placed,energy=compact(placed,opts.roll_width_in,opts.roll_length_in-.01,opts.cut_gap_in,args.seconds,args.seed)
    result=c.finish(developed,placed);result['optimization_energy']=energy
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    if energy<1e-12:
        c.verify(result)
        print('VERIFIED',result['used_length_in'],flush=True)
    else:print('NO VERIFIED FIT',energy,flush=True)


if __name__=='__main__':main()
