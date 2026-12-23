"""Search roll layouts with large connected panels and a sewing penalty."""
import argparse
from dataclasses import replace
import json
import math
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import Polygon,box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from . import cover as c
from . import cover_optimize as opt


def components(geometry):
    if geometry.is_empty:return []
    if geometry.geom_type=='Polygon':return [geometry]
    return [p for g in getattr(geometry,'geoms',[]) for p in components(g)]


def main_directions(vertices,limit=7):
    edges=np.roll(vertices,-1,axis=0)-vertices;groups={}
    for edge in edges:
        length=float(np.linalg.norm(edge))
        if length<1:continue
        angle=float(math.atan2(edge[1],edge[0])%math.pi);key=round(angle,3)
        weight,representative=groups.get(key,(0,angle));groups[key]=(weight+length,representative)
    return [angle for weight,angle in sorted(groups.values(),reverse=True)[:limit]]


def whole_candidate(remaining,root,free,options,kept):
    """Fit a complete remaining panel before considering any further splice.

    Convex no-fit envelopes are conservative for notched panels; every returned
    placement is checked against the actual, unfilled outlines.
    """
    from shapely.geometry import MultiPoint
    base=prepare(remaining,np.eye(2),np.zeros(2),box(-1e5,-1e5,1e5,1e5),root,remaining,options)
    if base is None:return None
    region,_,cut,vertices,cut_vertices,allowances=base
    static=[np.asarray(Polygon(p['placed_cut']).convex_hull.exterior.coords[:-1]) for p in kept]
    for angle in c._rotations(np.asarray(cut.convex_hull.exterior.coords[:-1]),options['roll_width_in']):
        co,si=math.cos(angle),math.sin(angle);matrix=np.array([[co,-si],[si,co]])
        rotated=cut_vertices@matrix.T;origin=rotated.min(axis=0);moving=rotated-origin
        span=np.ptp(moving,axis=0)
        if span[1]>options['roll_width_in'] or span[0]>options['roll_length_in']:continue
        domain=box(0,0,options['roll_length_in']-span[0],options['roll_width_in']-span[1])
        hull=np.asarray(Polygon(moving).convex_hull.exterior.coords[:-1])
        forbidden=[MultiPoint((p[:,None,:]-hull[None,:,:]).reshape(-1,2)).convex_hull.buffer(options['cut_gap_in']+1e-5,join_style='mitre') for p in static]
        feasible=domain.difference(unary_union(forbidden))
        for x,y in sorted(c._coords(feasible)):
            shift=np.array([x,y])-origin
            posed_cut=Polygon(cut_vertices@matrix.T+shift)
            if not free.buffer(1e-5).covers(posed_cut):continue
            posed_part=Polygon(vertices@matrix.T+shift)
            prepared=(region,posed_part,posed_cut,vertices,np.asarray(orient(posed_cut,sign=1).exterior.coords[:-1]),allowances)
            return (10000+region.area,prepared,matrix,shift)
    return None


def prepare(part,matrix,shift,free,root,remaining,options):
    """Keep actual edge allowances; clean numerical slivers before cutting."""
    vertices=(np.asarray(orient(part,sign=1).exterior.coords[:-1])-shift)@matrix
    canonical=Polygon(vertices).buffer(.002,join_style='mitre',mitre_limit=2).intersection(remaining,grid_size=1e-7)
    if canonical.geom_type!='Polygon' or canonical.interiors:return None
    canonical=orient(canonical,sign=1)
    vertices=np.asarray(canonical.exterior.coords[:-1])
    # Remove collinear vertices, including remnants of overlay operations.
    changed=True
    while changed and len(vertices)>3:
        changed=False
        for i in range(len(vertices)):
            u=vertices[i]-vertices[i-1];v=vertices[(i+1)%len(vertices)]-vertices[i]
            if np.linalg.norm(u)<1e-7 or abs(u[0]*v[1]-u[1]*v[0])<1e-7:
                vertices=np.delete(vertices,i,axis=0);changed=True;break
    if len(vertices)<3 or np.min(np.linalg.norm(np.roll(vertices,-1,axis=0)-vertices,axis=1))<1e-7:return None
    canonical=Polygon(vertices).buffer(0)
    if canonical.geom_type!='Polygon' or canonical.interiors:return None
    canonical=orient(canonical,sign=1);vertices=np.asarray(canonical.exterior.coords[:-1])
    part=Polygon(vertices@matrix.T+shift)
    source=np.asarray(root['finished']);allowances=[];bands=[]
    for a,b in zip(vertices,np.roll(vertices,-1,axis=0)):
        allowance=options['seam_allowance_in']
        for i,(u,v) in enumerate(zip(source,np.roll(source,-1,axis=0))):
            edge=v-u
            def distance(p):return abs(edge[0]*(p-u)[1]-edge[1]*(p-u)[0])/np.linalg.norm(edge)
            if max(distance(a),distance(b))<1e-5:allowance=root['allowances_in'][i];break
        allowances.append(allowance)
        edge=b-a;normal=np.array([edge[1],-edge[0]])/np.linalg.norm(edge)
        bands.append(Polygon(np.array([a,b,b+normal*allowance,a+normal*allowance])@matrix.T+shift))
    cut=unary_union([part.buffer(options['seam_allowance_in'],join_style='mitre',mitre_limit=2),*bands])
    if cut.geom_type!='Polygon' or cut.interiors or not free.buffer(1e-5).covers(cut):return None
    if not cut.buffer(1e-5).covers(part.buffer(options['seam_allowance_in'],quad_segs=8)):return None
    cut_vertices=np.asarray(orient(cut,sign=1).exterior.coords[:-1])
    return canonical,part,cut,vertices,cut_vertices,allowances


def panel_record(root,prepared,matrix,shift):
    canonical,part,cut,vertices,cut_vertices,allowances=prepared
    face_ids=[];face_flat=[];face_world=[]
    for fid,flat,world in zip(root['faces'],root['face_flat'],root['face_world']):
        flat=np.asarray(flat);world=np.asarray(world)
        basis=np.linalg.lstsq(np.column_stack((flat,np.ones(len(flat)))),world,rcond=None)[0]
        for region in components(canonical.intersection(Polygon(flat),grid_size=1e-7)):
            if region.area<1e-7:continue
            v=np.asarray(region.exterior.coords[:-1])
            face_ids.append(fid);face_flat.append(v.tolist());face_world.append((np.column_stack((v,np.ones(len(v))))@basis).tolist())
    record={k:v for k,v in root.items() if k not in ('bbox_length','fold','folds','placed_fold','placed_folds','fold_length_in')}
    record.update(faces=face_ids,finished=vertices.tolist(),cut=((cut_vertices-shift)@matrix).tolist(),
                  placed_cut=cut_vertices.tolist(),placed_finished=(vertices@matrix.T+shift).tolist(),
                  placed_fold=None,face_flat=face_flat,face_world=face_world,allowances_in=allowances,
                  cut_area_in2=float(cut.area),finished_area_in2=float(canonical.area),splice=True)
    return record


def candidate(remaining,root,free,options,sewing_penalty=3,limit=6,direction_limit=4,fragmentation_penalty=100):
    best=None;rv=np.asarray(remaining.exterior.coords[:-1])
    # Both seam and hem clearances supply positions that can fit a whole panel.
    for clearance in sorted({options['seam_allowance_in']+.01,options['hem_allowance_in']+.01}):
        inner=free.buffer(-clearance,join_style='mitre')
        for pocket in sorted(components(inner),key=lambda p:-p.area):
            if pocket.area<max(9,remaining.area*.12) and pocket.area<remaining.area-.01:continue
            pv=np.asarray(pocket.exterior.coords[:-1])
            # Include holes as contact positions, while keeping their cloth
            # exclusion in the actual intersection and cut verification.
            anchor_pocket=pocket.simplify(.05,preserve_topology=True)
            all_vertices=np.concatenate([np.asarray(anchor_pocket.exterior.coords[:-1]),*[np.asarray(r.coords[:-1]) for r in anchor_pocket.interiors]])
            anchor_remaining=np.asarray(remaining.simplify(.05,preserve_topology=True).exterior.coords[:-1])
            pa=main_directions(pv,direction_limit);ra=main_directions(rv,direction_limit)
            angles={0.,math.pi/2,math.pi,3*math.pi/2}
            angles.update(round(float((a-b+t)%(2*math.pi)),5) for a in pa for b in ra for t in (0,math.pi))
            for angle in sorted(angles):
                co,si=math.cos(angle),math.sin(angle);matrix=np.array([[co,-si],[si,co]])
                rotated=rv@matrix.T
                shifts=(all_vertices[:,None,:]-(anchor_remaining@matrix.T)[None,:,:]).reshape(-1,2)
                shifts=np.vstack([shifts,np.asarray(pocket.representative_point().coords)[0]-rotated.mean(axis=0)])
                trial=shapely.make_valid(shapely.polygons(rotated[None,:,:]+shifts[:,None,:]))
                intersections=shapely.intersection(pocket,trial,grid_size=1e-7)
                areas=shapely.area(intersections)
                for index in np.argsort(areas)[-limit:][::-1]:
                    if areas[index]<max(9,remaining.area*.12) and areas[index]<remaining.area-.01:continue
                    for part in components(intersections[index]):
                        if part.interiors or part.area<1:continue
                        if part.area<max(9,remaining.area*.12) and part.area<remaining.area-.01:continue
                        prepared=prepare(part,matrix,shifts[index],free,root,remaining,options)
                        if prepared is None:continue
                        region=prepared[0];left=remaining.difference(region)
                        leftovers=[g for g in components(left) if g.area>.01]
                        if any(g.interiors for g in leftovers):continue
                        # Area benefit, seam length and residual fragmentation.
                        seam=region.boundary.difference(Polygon(root['finished']).boundary.buffer(.005)).length
                        score=region.area-sewing_penalty*seam-fragmentation_penalty*max(0,len(leftovers)-1)
                        if not leftovers:score+=10000
                        if best is None or score>best[0]:best=(score,prepared,matrix,shifts[index])
                if best and best[1][0].area>=remaining.area-.01:return best
    return best


def search(options,omitted,initial,max_pieces=40,sewing_penalty=3,checkpoint=None,whole_nets=True,resume=False,fragmentation_penalty=100):
    developed=c.develop(replace(options,grouping='triangles'),omitted)
    roots={p['face']:p for p in (initial if whole_nets else developed['pieces'])}
    roll=box(0,0,options.roll_length_in,options.roll_width_in)
    kept=[p for p in initial if roll.covers(Polygon(p['placed_cut']))]
    pending=[(f,Polygon(roots[f]['finished'])) for p in initial if p not in kept for f in ([p['face']] if whole_nets else p['faces'])]
    if resume and checkpoint and checkpoint.exists():
        saved=json.loads(checkpoint.read_text())
        assert saved['options']==developed['options'] and saved['omitted']==omitted
        kept=saved['pieces'];pending=[(f,shapely.from_wkt(wkt)) for f,wkt in saved['pending']]
        if 'roots' in saved:roots={int(k):v for k,v in saved['roots'].items()}
    print('whole panels',len(kept),'pending faces',len(pending),flush=True)
    while pending and len(kept)<max_pieces:
        if sum(r.area for _,r in pending)<.05:
            try:c.verify(c.finish(developed,kept))
            except AssertionError:pass
            else:return c.finish(developed,kept)
        free=roll.difference(unary_union([Polygon(p['placed_cut']).buffer(options.cut_gap_in,join_style='mitre') for p in kept]))
        pending.sort(key=lambda p:-p[1].area)
        face,remaining=pending.pop(0);root=roots[face]
        best=whole_candidate(remaining,root,free,developed['options'],kept)
        if best is None:best=candidate(remaining,root,free,developed['options'],sewing_penalty,fragmentation_penalty=fragmentation_penalty)
        if best is None:best=candidate(remaining,root,free,developed['options'],sewing_penalty,limit=12,direction_limit=8,fragmentation_penalty=fragmentation_penalty)
        if best is None:raise RuntimeError(f'No large piece available for F{face+1}; unfinished {sum(r.area for _,r in pending)/144+remaining.area/144:.2f} sq ft')
        _,prepared,matrix,shift=best
        canonical,part,cut,vertices,cut_vertices,allowances=prepared
        kept.append(panel_record(root,prepared,matrix,shift))
        pending.extend((face,p) for p in components(remaining.difference(canonical,grid_size=1e-7).buffer(0)) if p.area>1e-4)
        if checkpoint:
            checkpoint.write_text(json.dumps({'options':developed['options'],'omitted':omitted,'pieces':kept,'roots':roots,
                                              'pending':[(f,p.wkt) for f,p in pending]}))
        print('pieces',len(kept),'new area',round(canonical.area/144,2),'remaining',round(sum(p.area for _,p in pending)/144,3),flush=True)
    if pending:raise RuntimeError('Piece-count limit reached; no fit claimed')
    result=c.finish(developed,kept);c.verify(result);return result


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--max-pieces',type=int,default=40)
    ap.add_argument('--sewing-penalty',type=float,default=3)
    ap.add_argument('--grouping',choices=('pairs','patches'),default='pairs')
    ap.add_argument('--split-facets',action='store_true')
    ap.add_argument('--resume',action='store_true')
    ap.add_argument('--fragmentation-penalty',type=float,default=100)
    ap.add_argument('--nonconvex',action='store_true')
    ap.add_argument('--seam',type=float,default=.5)
    ap.add_argument('--initial-trials',type=int,default=0)
    ap.add_argument('--minimize-panels',action='store_true')
    args=ap.parse_args()
    options=c.CoverOptions(covered_faces=34,seam_allowance_in=args.seam,hem_allowance_in=1,grouping='pairs')
    saved=json.loads((Path(__file__).parent/'cover_layouts/roll72x1080-34.json').read_text())
    developed=c.develop(options,saved['omitted'])
    if args.grouping=='patches':
        individual=c.develop(replace(options,grouping='triangles'),saved['omitted'])
        candidates=opt.patches(individual,max_faces=7 if args.nonconvex else 5,convex_only=not args.nonconvex)
        print('net candidates',len(candidates),flush=True)
        developed['pieces']=opt.choose_patches(individual,candidates,piece_penalty=600 if args.nonconvex else 0,minimize_count=args.minimize_panels)
    initial=c._pack(developed['pieces'],72,.125,exact=args.nonconvex)
    if args.initial_trials:
        rng=np.random.default_rng(20261210)
        roll=box(0,0,1080,72)
        def score(placed):
            inside=[p for p in placed if roll.buffer(1e-5).covers(Polygon(p['placed_cut']))]
            return (-sum(p['finished_area_in2'] for p in inside),len(inside),max(max(x for x,y in p['placed_cut']) for p in placed))
        best_score=score(initial)
        for trial in range(args.initial_trials):
            order=rng.permutation(len(developed['pieces'])).tolist()
            placed=c._pack(developed['pieces'],72,.125,exact=args.nonconvex,order=order)
            current=score(placed)
            if current<best_score:
                initial=placed;best_score=current
                print('better initial order',trial,'covered area',-current[0]/144,'length',current[2],flush=True)
            if current[2]<=1080+1e-5:initial=placed;break
        args.output.parent.mkdir(exist_ok=True,parents=True)
        args.output.with_suffix('.initial.json').write_text(json.dumps(initial))
    args.output.parent.mkdir(exist_ok=True,parents=True)
    result=search(options,saved['omitted'],initial,args.max_pieces,args.sewing_penalty,args.output.with_suffix('.checkpoint.json'),not args.split_facets,args.resume,args.fragmentation_penalty)
    args.output.write_text(json.dumps(result,indent=2))
    print('VERIFIED',len(result['pieces']),result['cut_area_ft2'],result['used_length_in'],flush=True)


if __name__=='__main__':main()
