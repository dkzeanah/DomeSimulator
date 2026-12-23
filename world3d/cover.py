"""A removable cloth-cover study on the raw-wedge solver's own 40 faces.

Finished cover dimensions use a 120-inch reference radius for grow room; timber
geometry is unchanged. Nesting is a verified heuristic, never an optimality claim.
"""
from dataclasses import dataclass, asdict
from functools import lru_cache
import math
import json
from pathlib import Path
import numpy as np


@dataclass(frozen=True)
class CoverOptions:
    cover_radius_in: float = 120.0
    roll_width_in: float = 72.0
    roll_length_in: float = 1080.0
    covered_faces: int = 37
    seam_allowance_in: float = 1.0
    hem_allowance_in: float = 2.0
    cut_gap_in: float = 0.125
    shrinkage: float = 0.0
    door_azimuth_deg: float = -90.0
    grouping: str = 'pairs'


def _geometry():
    from .structures import dome_model
    return dome_model().topology


def _door(topology, azimuth):
    lower = {f.index for f in topology.faces if min(topology.vertices[list(f.vertices),2]) < 1e-7}
    candidates = []
    for vertex,p in enumerate(topology.vertices):
        faces = [f.index for f in topology.faces if vertex in f.vertices]
        bottom = [i for i in faces if i in lower]
        if len(faces) == 6 and len(bottom) == 3:
            angle = math.atan2(float(p[1]),float(p[0]))
            delta = abs(math.atan2(math.sin(angle-azimuth),math.cos(angle-azimuth)))
            candidates.append((delta,vertex,faces,bottom))
    if not candidates: raise ValueError('No six-triangle door section with three lower faces')
    _,vertex,section,bottom = min(candidates)
    return vertex,section,set(bottom),lower


def _flat(points):
    origin = points[0]
    x = points[1]-origin; x = x/np.linalg.norm(x)
    n = np.cross(points[1]-origin,points[2]-origin); n = n/np.linalg.norm(n)
    y = np.cross(n,x)
    return np.column_stack(((points-origin)@x,(points-origin)@y))


def _offset(poly, distances):
    edges = np.roll(poly,-1,axis=0)-poly
    normals = np.column_stack((edges[:,1],-edges[:,0]))/np.linalg.norm(edges,axis=1)[:,None]
    starts = poly+normals*np.asarray(distances)[:,None]
    result = []
    for i in range(len(poly)):
        prev = (i-1)%len(poly)
        t = np.linalg.solve(np.column_stack((edges[prev],-edges[i])),starts[i]-starts[prev])[0]
        result.append(starts[prev]+t*edges[prev])
    return np.asarray(result)


def _coords(geometry):
    if geometry.is_empty: return []
    if geometry.geom_type == 'Polygon': return list(geometry.exterior.coords)
    if hasattr(geometry,'geoms'): return [p for g in geometry.geoms for p in _coords(g)]
    if hasattr(geometry,'coords'): return list(geometry.coords)
    return []


def _rotations(poly, width):
    angles = {0.0,math.pi/2,math.pi,3*math.pi/2}
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        dx,dy = b-a
        theta = math.atan2(float(dy),float(dx))
        for k in range(4): angles.add((k*math.pi/2-theta)%(2*math.pi))
        length = math.hypot(dx,dy)
        if length >= width:
            phase = math.atan2(float(dy),float(dx))
            alpha = math.asin(width/length)
            for t in (alpha-phase,math.pi-alpha-phase): angles.add(t%(2*math.pi))
    return sorted({round(a,8) for a in angles})


def _pairs(pieces, topology, covered, options):
    """Two adjacent planar faces unfold exactly about their shared edge.

    There is no seam at that edge: it is a fold in one piece of cloth. Larger
    multi-face petals are not assumed developable around a curved vertex.
    """
    from shapely.geometry import Polygon
    from shapely.geometry.polygon import orient
    by_id = {p['face']:p for p in pieces}; remaining=set(by_id); result=[]
    while remaining:
        index = max(remaining,key=lambda i:(by_id[i]['cut_area_in2'],-i)); parent=by_id[index]
        a_ids=topology.faces[index].vertices
        a=np.asarray(parent['finished']); mapping=dict(zip(a_ids,a))
        choices=[]
        for child_id in remaining-{index}:
            b_ids=topology.faces[child_id].vertices
            shared=sorted(set(a_ids)&set(b_ids))
            if len(shared)!=2:continue
            i,j=shared; k=next(v for v in b_ids if v not in shared)
            ai,aj=mapping[i],mapping[j]; delta=aj-ai; length=np.linalg.norm(delta); u=delta/length; normal=np.array([-u[1],u[0]])
            bi=topology.vertices[i]; bj=topology.vertices[j]; bk=topology.vertices[k]
            factor=options.cover_radius_in/topology.sphere_radius_in/(1-options.shrinkage)
            ri=np.linalg.norm(bk-bi)*factor; rj=np.linalg.norm(bk-bj)*factor
            t=(ri*ri-rj*rj+length*length)/(2*length); height=math.sqrt(max(0,ri*ri-t*t))
            third=mapping[next(v for v in a_ids if v not in shared)]
            sign=1 if np.dot(third-ai,normal)>0 else -1
            coords={**mapping,k:ai+u*t-normal*sign*height}
            b=np.asarray([coords[v] for v in b_ids])
            union=Polygon(a).union(Polygon(b))
            if union.geom_type!='Polygon' or union.convex_hull.area-union.area>1e-5:continue
            outline=np.asarray(orient(union,sign=1).exterior.coords[:-1])
            ids=[min(coords,key=lambda v:np.linalg.norm(coords[v]-p)) for p in outline]
            distances=[]
            for va,vb in zip(ids,ids[1:]+ids[:1]):
                edge=topology.edges[tuple(sorted((va,vb)))]
                boundary=not any(n in covered-{index,child_id} for n in edge.adjacent_faces)
                distances.append(options.hem_allowance_in if boundary else options.seam_allowance_in)
            cut=_offset(outline,distances)
            min_width=min(float(np.ptp(cut@np.array([[math.cos(t),math.sin(t)],[-math.sin(t),math.cos(t)]]).T,axis=0)[1]) for t in _rotations(cut,options.roll_width_in))
            if min_width>options.roll_width_in+1e-5:continue
            candidate={**parent,'faces':[index,child_id],'finished':outline.tolist(),'cut':cut.tolist(),
                       'cut_area_in2':Polygon(cut).area,'finished_area_in2':parent['finished_area_in2']+by_id[child_id]['finished_area_in2'],
                       'face_flat':[a.tolist(),b.tolist()],'face_world':[parent['vertices_3d'],by_id[child_id]['vertices_3d']],
                       'fold':[ai.tolist(),aj.tolist()],'allowances_in':distances}
            choices.append((candidate['cut_area_in2']-parent['cut_area_in2']-by_id[child_id]['cut_area_in2'],child_id,candidate))
        remaining.remove(index)
        if choices:
            _,child,candidate=min(choices,key=lambda c:(c[0],c[1]));remaining.remove(child);result.append(candidate)
        else:result.append(parent)
    return result


def _pack(pieces, width, gap,exact=False,order=None):
    from shapely.geometry import Polygon,MultiPoint,box
    from shapely.ops import unary_union
    placed = []
    decompositions={}
    def cells(poly):
        key=tuple(map(tuple,np.asarray(poly)))
        if key not in decompositions:
            from .cover_optimize import convex_regions
            decompositions[key]=[np.asarray(p.exterior.coords[:-1]) for p in convex_regions(Polygon(poly))]
        return decompositions[key]
    sequence=sorted(pieces,key=lambda p:(-p['cut_area_in2'],p['face'])) if order is None else [pieces[i] for i in order]
    for item in sequence:
        best = None
        cut = np.asarray(item['cut'])
        for angle in _rotations(cut,width):
            c,s = math.cos(angle),math.sin(angle)
            matrix = np.array([[c,-s],[s,c]])
            vertices = cut@matrix.T
            origin = vertices.min(axis=0); vertices -= origin
            span = np.ptp(vertices,axis=0)
            if span[1] > width+1e-6: continue
            # Finite search region large enough for a conservative unbounded-roll
            # layout. Actual 1,080-inch compliance is checked separately.
            domain = box(0,-1e-7,100000,width-span[1]+1e-7)
            forbidden = []
            for other in placed:
                left=cells(other['placed_cut']) if exact else [np.asarray(other['placed_cut'])]
                right=cells(vertices) if exact else [vertices]
                for a in left:
                    for b in right:
                        sums=(a[:,None,:]-b[None,:,:]).reshape(-1,2)
                        forbidden.append(MultiPoint(sums).convex_hull.buffer(gap,join_style='mitre'))
            free = domain.difference(unary_union(forbidden)) if forbidden else domain
            for x,y in _coords(free):
                x,y = max(0,float(x)),max(0,min(float(y),width-span[1]))
                if x > 10000: continue
                trial = Polygon(vertices+[x,y])
                if any(trial.intersection(Polygon(p['placed_cut'])).area > 1e-5 for p in placed): continue
                score = (x+span[0],x,y)
                if best is None or score < best[0]: best = (score,vertices+[x,y],matrix,origin,np.array([x,y]))
        if best is None: raise ValueError(f"Face {item['face']+1} cannot fit the fabric width")
        _,vertices,matrix,origin,shift = best
        placed.append({**item,'placed_cut':vertices.tolist(),
                       'placed_finished':(np.asarray(item['finished'])@matrix.T-origin+shift).tolist(),
                       'placed_fold':(np.asarray(item['fold'])@matrix.T-origin+shift).tolist() if 'fold' in item else None})
    return placed


def develop(options=CoverOptions(), omitted_override=None):
    from shapely.geometry import Polygon
    if not 34 <= options.covered_faces <= 37: raise ValueError('Choose 34 through 37 covered faces')
    if not 0 <= options.shrinkage < .2: raise ValueError('Shrinkage must be a fraction below 0.2')
    if min(options.cover_radius_in,options.roll_width_in,options.roll_length_in) <= 0 or min(options.seam_allowance_in,options.hem_allowance_in,options.cut_gap_in) < 0: raise ValueError('Invalid fabric dimensions')
    topology = _geometry()
    vertex,section,omitted,lower = _door(topology,math.radians(options.door_azimuth_deg))
    extras = 37-options.covered_faces
    # Efficiency omissions stay in the lower tier. The upper half of the
    # six-triangle door section always remains covered.
    neighbours = {i:set() for i in range(len(topology.faces))}
    for edge in topology.edges.values():
        for a in edge.adjacent_faces:
            neighbours[a].update(set(edge.adjacent_faces)-{a})
    for _ in range(extras):
        choices = [i for i in lower-omitted if neighbours[i]&omitted]
        if not choices: choices = list(lower-omitted)
        omitted.add(min(choices,key=lambda i:(float(topology.faces[i].center[2]),i)))
    if omitted_override is not None:
        omitted=set(omitted_override)
        assert len(omitted)==40-options.covered_faces and omitted <= lower
        assert _door(topology,math.radians(options.door_azimuth_deg))[2] <= omitted
    covered = set(range(len(topology.faces)))-omitted
    scale = options.cover_radius_in/topology.sphere_radius_in
    vertices = topology.vertices*scale
    pieces=[]; area=0.0; full_area=0.0
    for face in topology.faces:
        points = vertices[list(face.vertices)]
        face_area = np.linalg.norm(np.cross(points[1]-points[0],points[2]-points[0]))/2
        full_area += face_area
        if face.index not in covered: continue
        flat = _flat(points)/(1-options.shrinkage)
        distances=[]
        for a,b in zip(face.vertices,face.vertices[1:]+face.vertices[:1]):
            edge = topology.edges[tuple(sorted((a,b)))]
            boundary = not any(i != face.index and i in covered for i in edge.adjacent_faces)
            distances.append(options.hem_allowance_in if boundary else options.seam_allowance_in)
        cut = _offset(flat,distances)
        pieces.append({'face':face.index,'faces':[face.index],'vertices_3d':points.tolist(),'finished':flat.tolist(),'cut':cut.tolist(),
                       'face_flat':[flat.tolist()],'face_world':[points.tolist()],
                       'cut_area_in2':Polygon(cut).area,'finished_area_in2':float(face_area),'allowances_in':distances,
                       'tier':'lower' if face.index in lower else 'crown' if min(points[:,2]) > .8*options.cover_radius_in else 'middle'})
        area += face_area
    if options.grouping == 'pairs': pieces=_pairs(pieces,topology,covered,options)
    elif options.grouping != 'triangles': raise ValueError('Choose triangles or pairs')
    return {'options':asdict(options),'pieces':pieces,'omitted':sorted(omitted),'door_section':section,'door_vertex':vertex,
            'actual_radius_in':float(topology.sphere_radius_in),'grow_room_in':options.cover_radius_in-float(topology.sphere_radius_in),
            'finished_area_ft2':float(area/144),'whole_dome_area_ft2':float(full_area/144),'area_coverage':float(area/full_area),
            'roll_area_ft2':options.roll_width_in*options.roll_length_in/144,
            'method':options.grouping+'; exact facet development, sewn seams, hemmed perimeter; heuristic packing',
            'assumptions':['Nominal solver faces, not a surveyed wood surface','Non-stretching cloth; rotations allowed; no grain restriction',
                           'Sewn panels; perimeter clamps/lacing are separate hardware','Grow room and shrinkage compensation are independent',
                           'No claim of wind, rain, connection or structural capacity','Not a proof of globally optimal nesting']}


def finish(result, placements):
    result={**result,'pieces':placements}
    length=max(float(np.max(np.asarray(p['placed_cut'])[:,0])) for p in placements)
    cut_area=sum(p['cut_area_in2'] for p in placements)
    opts=result['options']
    result.update(cut_area_ft2=cut_area/144,used_length_in=length,
                  nesting_efficiency=cut_area/(length*opts['roll_width_in']),
                  fits=length<=opts['roll_length_in']+1e-5)
    return result


@lru_cache(maxsize=12)
def plan(options=CoverOptions()):
    if options.grouping in ('optimized','large'):
        suffix='-large' if options.grouping=='large' else ''
        target=Path(__file__).parent/'cover_layouts'/f'roll72x1080-{options.covered_faces}{suffix}.json'
        if target.exists():
            result=json.loads(target.read_text(encoding='utf-8'))
            expected=asdict(options);stored=result['options']
            if all(stored.get(k)==v for k,v in expected.items() if k!='grouping'):
                verify(result)
                return {**result,'options':expected,'sewing':sewing_metrics(result)}
        from dataclasses import replace
        return plan(replace(options,grouping='pairs'))
    result=develop(options)
    result=finish(result,_pack(result['pieces'],options.roll_width_in,options.cut_gap_in))
    result['sewing']=sewing_metrics(result)
    return result


def verify(result):
    from shapely.geometry import Polygon,box
    from shapely.ops import unary_union
    opts = result['options']; pieces = result['pieces']
    assert len(result['omitted']) == 40-opts['covered_faces']
    covered = {f for p in pieces for f in p['faces']}
    assert len(covered) == opts['covered_faces']
    assert covered.isdisjoint(result['omitted']) and covered|set(result['omitted'])==set(range(40))
    _, section, door_bottom, lower = _door(_geometry(), math.radians(opts['door_azimuth_deg']))
    assert door_bottom <= set(result['omitted']) <= lower
    assert set(section)-door_bottom <= covered
    for i,p in enumerate(pieces):
        poly = Polygon(p['placed_cut'])
        assert poly.is_valid and poly.area > 0
        local=np.asarray(p['finished']);placed=np.asarray(p['placed_finished'])
        transform=np.linalg.lstsq(np.column_stack((local,np.ones(len(local)))),placed,rcond=None)[0]
        assert np.allclose(transform[:2].T@transform[:2],np.eye(2),atol=1e-6)
        assert np.linalg.det(transform[:2])>0
        assert np.allclose(np.column_stack((local,np.ones(len(local))))@transform,placed,atol=1e-5)
        cut=np.asarray(p['cut'])
        assert np.allclose(np.column_stack((cut,np.ones(len(cut))))@transform,np.asarray(p['placed_cut']),atol=1e-5)
        facet_regions=[Polygon(region) for region in p['face_flat']]
        developed=unary_union(facet_regions)
        assert developed.symmetric_difference(Polygon(local)).area<.01
        assert sum(region.area for region in facet_regions)-developed.area<.001
        assert poly.buffer(1e-5).covers(Polygon(p['placed_finished']))
        finished=np.asarray(p['placed_finished'])
        assert poly.buffer(1e-4).covers(Polygon(finished).buffer(min(p['allowances_in']),quad_segs=8))
        for a,b,allowance in zip(finished,np.roll(finished,-1,axis=0),p['allowances_in']):
            edge=b-a;normal=np.array([edge[1],-edge[0]])/np.linalg.norm(edge)
            band=Polygon([a,b,b+normal*allowance,a+normal*allowance])
            # At a hem/seam junction the neighbouring offset trims the very
            # corner of a full panel's allowance. Splice tabs preserve the
            # complete straight-edge band and clip only projecting tips.
            if not p.get('splice') and p.get('allowance_style')!='bands':band=band.intersection(Polygon(_offset(finished,p['allowances_in'])))
            assert poly.buffer(1e-4).covers(band)
        assert poly.bounds[0] >= -1e-5 and poly.bounds[1] >= -1e-5 and poly.bounds[3] <= opts['roll_width_in']+1e-5
        for other in pieces[:i]:
            other_poly=Polygon(other['placed_cut'])
            assert poly.intersection(other_poly).area < 1e-5
            assert poly.distance(other_poly)>=opts['cut_gap_in']-1e-4
        # Flattening preserves every actual triangle edge (before shrinkage).
        for flat,world in zip(p['face_flat'],p['face_world']):
            flat=np.asarray(flat)*(1-opts['shrinkage']);world=np.asarray(world)
            assert np.allclose(np.linalg.norm(np.roll(flat,-1,axis=0)-flat,axis=1),np.linalg.norm(np.roll(world,-1,axis=0)-world,axis=1))
        assert len(p['faces'])==len(p['face_world'])
    # Every piece must reconstruct its assigned real facet, with no holes or
    # double-counted patches. An equal total area alone is insufficient.
    topology=_geometry();scale=opts['cover_radius_in']/topology.sphere_radius_in
    for face in covered:
        actual=topology.vertices[list(topology.faces[face].vertices)]*scale
        original=Polygon(_flat(actual));regions=[]
        normal=np.cross(actual[1]-actual[0],actual[2]-actual[0]);normal/=np.linalg.norm(normal)
        for p in pieces:
            for fid,world in zip(p['faces'],p['face_world']):
                if fid!=face:continue
                world=np.asarray(world)
                assert np.max(np.abs((world-actual[0])@normal))<1e-5
                region=Polygon(face_coordinates(world,face,opts))
                assert original.buffer(1e-5).covers(region)
                assert all(region.intersection(other).area<1e-3 for other in regions)
                regions.append(region)
        reconstructed=unary_union(regions)
        assert reconstructed.symmetric_difference(original).area<.01
        assert reconstructed.buffer(.005).covers(original)
    if result['fits']:
        roll=box(0,0,opts['roll_length_in'],opts['roll_width_in'])
        assert all(roll.buffer(1e-5).covers(Polygon(p['placed_cut'])) for p in pieces)
    return True


def face_coordinates(world,face,options):
    topology=_geometry()
    actual=topology.vertices[list(topology.faces[face].vertices)]*options['cover_radius_in']/topology.sphere_radius_in
    x=actual[1]-actual[0];x/=np.linalg.norm(x)
    n=np.cross(actual[1]-actual[0],actual[2]-actual[0]);n/=np.linalg.norm(n)
    y=np.cross(n,x)
    return np.column_stack(((np.asarray(world)-actual[0])@x,(np.asarray(world)-actual[0])@y))


def sewing_metrics(result):
    """Geometric join length; excludes hems and multiple stitch passes."""
    from shapely.geometry import Polygon
    topology=_geometry();opts=result['options'];scale=opts['cover_radius_in']/topology.sphere_radius_in
    covered=set(range(40))-set(result['omitted'])
    within=0.;across=0.;folds=0.;hem=0.
    for face in covered:
        full=Polygon(_flat(topology.vertices[list(topology.faces[face].vertices)]*scale))
        perimeter=sum(Polygon(face_coordinates(w,face,opts)).length for p in result['pieces'] for fid,w in zip(p['faces'],p['face_world']) if fid==face)
        within+=max(0.,(perimeter-full.length)/2)
    for (a,b),edge in topology.edges.items():
        count=len(set(edge.adjacent_faces)&covered)
        length=float(np.linalg.norm(topology.vertices[a]-topology.vertices[b])*scale)
        if count==1:hem+=length
        if count==2:
            across+=length
    folds=sum(sum(float(np.linalg.norm(np.diff(line,axis=0),axis=1).sum()) for line in fold_segments(p)) for p in result['pieces'])
    return {'cut_pieces':len(result['pieces']),'join_length_in':within+across-folds,
            'sewing_edge_length_in':within+across-folds+hem,
            'within_face_join_length_in':within,'between_face_join_length_in':across-folds,
            'fold_length_in':folds,'hem_length_in':hem,
            'smallest_finished_piece_ft2':min(p['finished_area_in2'] for p in result['pieces'])/144}


def fold_segments(piece,placed=False):
    """Actual common facet boundaries retained inside one physical panel."""
    from shapely.geometry import Polygon,LineString
    topology=_geometry();lines=[]
    for i,(fid,a) in enumerate(zip(piece['faces'],piece['face_flat'])):
        for j,(other,b) in enumerate(zip(piece['faces'][:i],piece['face_flat'][:i])):
            common=sorted(set(topology.faces[fid].vertices)&set(topology.faces[other].vertices))
            if len(common)!=2:continue
            # Map the known structural edge into the panel's own flat space.
            # Buffered boundary intersections avoid losing an entire fold to
            # microscopic overlay noise on coincident triangle boundaries.
            world_a=np.asarray(piece['face_world'][i]);world_b=np.asarray(piece['face_world'][j])
            basis_a=np.linalg.lstsq(np.column_stack((world_a,np.ones(len(world_a)))),np.asarray(a),rcond=None)[0]
            basis_b=np.linalg.lstsq(np.column_stack((world_b,np.ones(len(world_b)))),np.asarray(b),rcond=None)[0]
            # A facet plane's distance from the origin scales with the cover.
            original=topology.vertices[list(topology.faces[fid].vertices)]
            normal=np.cross(original[1]-original[0],original[2]-original[0])
            radius_scale=float(world_a[0]@normal)/float(original[0]@normal)
            edge=np.column_stack((topology.vertices[common]*radius_scale,np.ones(2)))
            edge_a=edge@basis_a;edge_b=edge@basis_b
            if not np.allclose(edge_a,edge_b,atol=1e-4):continue
            shared=LineString(edge_a).intersection(Polygon(a).buffer(1e-6)).intersection(Polygon(b).buffer(1e-6))
            pending=[shared]
            while pending:
                g=pending.pop()
                if g.geom_type=='LineString' and g.length>1e-5:lines.append(np.asarray(g.coords))
                elif hasattr(g,'geoms'):pending.extend(g.geoms)
    if placed and lines:
        local=np.asarray(piece['finished']);world=np.asarray(piece['placed_finished'])
        basis=np.linalg.lstsq(np.column_stack((local,np.ones(len(local)))),world,rcond=None)[0]
        lines=[np.column_stack((line,np.ones(len(line))))@basis for line in lines]
    return lines


LAYOUT_AT = np.array([-820.0,540.0,0.0])


def world_pieces(result, lift):
    from .pieces import Piece,from_rings
    from infill import solids as so
    topology = _geometry(); scale=result['options']['cover_radius_in']/topology.sphere_radius_in
    shell=[]; flat=[]; width=result['options']['roll_width_in']; length=result['options']['roll_length_in']
    for index,p in enumerate(result['pieces']):
        for region_index,(face,world) in enumerate(zip(p['faces'],p['face_world'])):
            tri=np.asarray(world)+np.array([0,0,lift])
            from shapely.geometry import Polygon
            import shapely
            local=face_coordinates(world,face,result['options']);shape=Polygon(local)
            signed=np.sum(local[:,0]*np.roll(local[:,1],-1)-local[:,1]*np.roll(local[:,0],-1))
            if signed<0:tri=tri[::-1];local=local[::-1]
            faces=[(tri,'cloth')]
            if shape.convex_hull.area-shape.area>1e-5:
                basis=np.linalg.lstsq(np.column_stack((local,np.ones(len(local)))),tri,rcond=None)[0]
                faces=[]
                for t in shapely.constrained_delaunay_triangles(shape).geoms:
                    if t.area<1e-8:continue
                    from shapely.geometry.polygon import orient
                    v=np.asarray(orient(t,sign=1).exterior.coords[:-1]);faces.append((np.column_stack((v,np.ones(len(v))))@basis,'cloth'))
            shade=(index%3)*.025
            shell.append(Piece(f'DCP{index+1:02d}-F{face+1:02d}-R{region_index}','dome_cover',f'Cloth P{index+1:02d} -> F{face+1:02d}',
                               so.Solid(faces),(.83+shade,.76+shade,.55+shade,1),'cloth',
                               {'face':face+1,'piece':index+1,'cloth_area_in2':float(np.linalg.norm(np.sum(np.cross(tri,np.roll(tri,-1,axis=0)),axis=0))/2)}))
    def ground(poly,z):
        import shapely
        from shapely.geometry import Polygon
        from shapely.geometry.polygon import orient
        p=np.asarray(poly)
        # A single display surface avoids depth-fighting between the two sides
        # of sub-millimetre cloth at the world's long camera distances.
        shape=Polygon(p)
        polygons=[np.asarray(orient(shape,sign=1).exterior.coords[:-1])] if shape.convex_hull.area-shape.area<1e-5 else [np.array(orient(t,sign=1).exterior.coords[:-1]) for t in shapely.constrained_delaunay_triangles(shape).geoms if t.area>=1e-8]
        return so.Solid([(np.column_stack((LAYOUT_AT[0]+v[:,1],LAYOUT_AT[1]-v[:,0],np.full(len(v),z))),'cloth-guide') for v in polygons])
    flat.append(Piece('CR-ROLL','cloth_pattern','Available roll: bounds, not extra material',
                      ground([[0,0],[length,0],[length,width],[0,width]],.5),(.36,.43,.39,1),'guide'))
    if result['used_length_in']>length:
        flat.append(Piece('CR-SHORT','cloth_pattern','Missing fabric: template overflow, NOT a feasible roll layout',
                          ground([[length,0],[result['used_length_in'],0],[result['used_length_in'],width],[length,width]],.5),(.44,.14,.13,1),'guide'))
    for tick in np.arange(0,length+.001,36):
        flat.append(Piece(f'CR-YARD-{int(tick)}','cloth_pattern',f'Roll station {tick:g} in',
                          ground([[tick,0],[tick+.18,0],[tick+.18,width],[tick,width]],.8),(.55,.62,.57,1),'guide'))
    for i,p in enumerate(result['pieces']):
        ids='/'.join(f'F{f+1:02d}' for f in sorted(set(p['faces'])))
        overflow=max(v[0] for v in p['placed_cut'])>length+1e-5
        colour=(.88,.28,.20,1) if overflow else (.70,.57,.34,1)
        flat.append(Piece(f'CT{i+1:02d}','cloth_pattern',f'Cut P{i+1:02d} -> {ids}'+(' (outside roll)' if overflow else ''),
                          ground(p['placed_cut'],1.1),colour,'cloth',{'cloth_area_in2':p['cut_area_in2'],'faces':ids,'fabrication_fit':result['fits']}))
        flat.append(Piece(f'CF{i+1:02d}','cloth_pattern',f'Finished P{i+1:02d}: {ids}',
                          ground(p['placed_finished'],1.5),(.94,.86,.64,1),'guide'))
    return shell,flat


def export(result):
    import csv
    import html
    import medialib
    verify(result)
    result={**result,'sewing':sewing_metrics(result)}
    target=medialib.new_path('duck-cloth-cover-layout.svg')
    target.parent.mkdir(parents=True,exist_ok=True)
    width=result['options']['roll_width_in']; length=result['options']['roll_length_in']; end=max(length,result['used_length_in'])
    points=lambda poly:' '.join(f'{x:.6f},{y:.6f}' for x,y in poly)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="300" viewBox="-12 -28 {end+24:.6f} {width+65:.6f}">',
         '<rect x="-12" y="-28" width="100%" height="100%" fill="white"/>',
         f'<text x="0" y="-14" font-size="8">{result["options"]["covered_faces"]}/40 faces; cover R={result["options"]["cover_radius_in"]:g} in; 1 drawing unit = 1 inch</text>',
         f'<rect x="0" y="0" width="{length}" height="{width}" fill="#edf4ec" stroke="black" stroke-width=".5"/>']
    for i,p in enumerate(result['pieces']):
        fill='#efb1a6' if max(x for x,y in p['placed_cut'])>length+1e-5 else '#f3dc9e'
        svg += [f'<polygon points="{points(p["placed_cut"])}" fill="{fill}" stroke="#222" stroke-width=".25"/>',
                f'<polygon points="{points(p["placed_finished"])}" fill="none" stroke="#a56a18" stroke-dasharray="1 1" stroke-width=".2"/>']
        from shapely.geometry import Polygon
        center=np.asarray(Polygon(p['placed_finished']).representative_point().coords)[0]
        ids='+'.join(f'F{f+1:02d}' for f in sorted(set(p['faces'])))
        svg.append(f'<text x="{center[0]:.5f}" y="{center[1]:.5f}" text-anchor="middle" font-size="3">P{i+1:02d} {ids}</text>')
        for line in fold_segments(p,placed=True):
            svg.append(f'<polyline points="{points(line)}" fill="none" stroke="#227789" stroke-dasharray="2 1" stroke-width=".3"/>')
    status='VERIFIED FIT' if result['fits'] else 'NOT A FABRICATION FIT: red pieces need fabric beyond the roll'
    svg.append(f'<text x="0" y="{width+13}" font-size="7" fill="{ "#166c30" if result["fits"] else "#ac2119" }">{html.escape(status)}</text></svg>')
    target.write_text('\n'.join(svg),encoding='utf-8')
    (target.parent/'cover-data.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    with (target.parent/'cut-coordinates.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.writer(stream);writer.writerow(['piece','faces','vertex','roll_length_in','roll_width_in'])
        for i,p in enumerate(result['pieces']):
            for j,(x,y) in enumerate(p['placed_cut']):writer.writerow([f'P{i+1:02d}','+'.join(str(f+1) for f in p['faces']),j+1,f'{x:.6f}',f'{y:.6f}'])
    metrics=result['sewing']
    text=[status,result['method'],f"Actual reference radius: {result['actual_radius_in']/12:.5f} ft; cover: {result['options']['cover_radius_in']/12:g} ft.",
          f"{len(result['pieces'])} cut pieces, including {sum(bool(p.get('splice')) for p in result['pieces'])} offcut pieces; see assembly-map.svg for additional sewn joins.",
          f"Computed joining seams: {metrics['join_length_in']/12:.2f} ft; perimeter hem: {metrics['hem_length_in']/12:.2f} ft. Lengths exclude extra stitching passes.",
          f"Finished area {result['finished_area_ft2']:.3f} sq ft; cutting area {result['cut_area_ft2']:.3f} sq ft; available {result['roll_area_ft2']:.3f} sq ft.",
          f"Verified non-overlapping template length: {result['used_length_in']:.3f} in; roll limit {length:g} in.",
          f"Door omits bottom three faces of its six-face section; {len(result['omitted'])-3} additional lower faces omitted for material economy. Timber is unchanged.",
          'Coverage verification: under 0.01 square inch missing per facet and within 0.005 inch of the original facet. Numerical slivers below these tolerances are not separate sewing patches.',
          'Shrinkage is zero; this fit uses the full nominal usable width and length. Measure usable cloth and shrinkage before fabrication.',
          'Black: cut. Brown dashes: finished/sewing boundary. Blue dashes: internal fold, NOT a seam.',
          'No stretch was assumed. No global optimum is claimed. A failed layout does not rule out all other architectures.',
          *result['assumptions']]
    (target.parent/'README.txt').write_text('\n'.join(text)+'\n',encoding='utf-8')
    export_assembly(result,target.parent)
    return target


def export_assembly(result,folder):
    """Show every splice on its real facet and preserve sewing coordinates."""
    import csv
    import colorsys
    from shapely.geometry import Polygon
    covered=sorted(set(range(40))-set(result['omitted']))
    columns=5;rows=math.ceil(len(covered)/columns)
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{rows*220+70}" viewBox="0 0 500 {rows*90+30}">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<text x="5" y="10" font-size="6">Assembly map: P = cut piece; F = dome face. Lines within a face are additional sewn joins.</text>']
    with (folder/'sewing-coordinates.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.writer(stream);writer.writerow(['piece','face','vertex','face_x_in','face_y_in'])
        for cell,face in enumerate(covered):
            x=(cell%columns)*100+8;y=(cell//columns)*90+25
            svg.append(f'<g transform="translate({x},{y})"><text x="0" y="-4" font-size="5">F{face+1:02d}</text>')
            for index,p in enumerate(result['pieces']):
                for fid,world in zip(p['faces'],p['face_world']):
                    if fid!=face:continue
                    flat=face_coordinates(world,face,result['options']);center=Polygon(flat).representative_point()
                    points=' '.join(f'{a:.6f},{b:.6f}' for a,b in flat)
                    rgb=colorsys.hls_to_rgb(((index*47)%360)/360,.85,.45)
                    color='#'+''.join(f'{round(v*255):02x}' for v in rgb)
                    svg.append(f'<polygon points="{points}" fill="{color}" stroke="#333" stroke-width=".2"/>')
                    svg.append(f'<text x="{center.x:.6f}" y="{center.y:.6f}" font-size="2.7" text-anchor="middle">P{index+1:02d}</text>')
                    for j,(a,b) in enumerate(flat):writer.writerow([f'P{index+1:02d}',f'F{face+1:02d}',j+1,f'{a:.6f}',f'{b:.6f}'])
            svg.append('</g>')
    svg.append('</svg>');(folder/'assembly-map.svg').write_text('\n'.join(svg),encoding='utf-8')
