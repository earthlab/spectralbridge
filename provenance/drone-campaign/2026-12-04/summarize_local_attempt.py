import json,sys
from pathlib import Path
import numpy as np
import rasterio
from scipy.spatial import cKDTree
from pyproj import Transformer
sys.path.insert(0,str(Path('scripts').resolve()))
sys.path.insert(0,str(Path('provenance/drone-campaign/2026-12-04').resolve()))
from refresh_from_staged import staged_backend
from spectralbridge.drone_view_geometry import read_metashape_camera_locations
from spectralbridge.drone_campaign_inputs import file_sha256
import pyarrow.parquet as pq
out=Path('provenance/drone-campaign/2026-12-04')
report=json.loads((out/'local_campaign_result.json').read_text());root=Path(report['run_root'])
work=Path('/private/tmp/spectralbridge-drone-campaign-20261204/execution')
contracts=json.loads((work/'flight_contracts.prepared.json').read_text())
catalog=json.loads(Path('provenance/drone-datastore-locations/2026-11-30/notebook_paths.json').read_text());backend=staged_backend(catalog,work)
summary=dict(status='incomplete',expected_flights=43,attempted_flights=len(report['flights']),completed_flights=0,failed_flights=[],run_root=str(root),campaign_signature=report['signature'],bulk_run=False,products_uploaded=False,native_polygon_rows=0,oli_polygon_rows=0,no_crown_overlap=[])
for key,status in report['flights'].items():
 year=2023 if '/summer-2023-' in key else 2024
 package=key.rsplit('/',1)[-1];folder=root/'flight_products'/f'{year}_{package}'
 result=json.loads((folder/'pipeline_result.json').read_text());audit=result['qa_summary']['files'][0]
 if status['status']=='complete':
  summary['completed_flights']+=1
  if audit['status']=='success_qa_only_no_polygon_overlap':summary['no_crown_overlap'].append(audit['flight_stem'])
  summary['native_polygon_rows']+=sum(pq.ParquetFile(p).metadata.num_rows for p in result.get('outputs',[]) if str(p).endswith('_polygons.parquet'))
  summary['oli_polygon_rows']+=sum(pq.ParquetFile(p).metadata.num_rows for p in result.get('translated_libraries',[]) if str(p).endswith('__polygons.parquet'))
  continue
 failure=dict(package=package,flight_id=audit['flight_stem'],status=audit['status'],reason=audit.get('error') or audit.get('correction_failure_reason'),pipeline_result=str(folder/'pipeline_result.json'))
 if audit.get('brdf_model_path'):
  model=Path(audit['brdf_model_path']);validation=json.loads(model.read_text())['validation'];fits=validation.get('fits',[])
  failure['brdf_model_sha256']=file_sha256(model);failure['brdf_validation_status']=validation['status']
  failure['brdf_fits']=[{k:f.get(k) for k in ['band','bin','status','reason','condition_number','rank','stable_rank','stable_rank_tolerance','singular_values']} for f in fits]
 if 'no eligible pixels' in str(failure['reason']):
  c=contracts[key];photos,meta=read_metashape_camera_locations(c['source_metadata']['camera']['path'])
  with rasterio.open(c['processing_mask']['path']) as mask,rasterio.open(backend.local[c['auxiliary_sources']['surface']]) as surface:
   tx=Transformer.from_crs(meta['adopted_crs'],mask.crs,always_xy=True);cx,cy=tx.transform(photos.X.to_numpy(),photos.Y.to_numpy());positions=np.c_[cx,cy,photos.Z.to_numpy()];tree=cKDTree(positions[:,:2]);counts=dict(processing_mask_kept=0,surface_valid_and_mask_kept=0,positive_camera_height_and_mask_kept=0,view_angle_accepted_and_mask_kept=0);limits={k:[float('inf'),float('-inf')] for k in ['horizontal_distance_m','camera_minus_surface_height_m','zenith_deg']}
   for start in range(0,mask.height,128):
    height=min(128,mask.height-start);window=rasterio.windows.Window(0,start,mask.width,height)
    m=mask.read(1,window=window,masked=True);s=surface.read(1,window=window,masked=True);keep=~np.ma.getmaskarray(m)&(m.data==c['processing_mask']['keep_value']);valid=keep&~np.ma.getmaskarray(s)
    rr,cc=np.mgrid[start:start+height,:mask.width];x,y=mask.transform*(cc+.5,rr+.5);distance,index=tree.query(np.c_[x.ravel(),y.ravel()]);distance=distance.reshape(x.shape);dz=positions[index,2].reshape(x.shape)-s.data;zenith=np.rad2deg(np.arctan2(distance,dz));above=valid&np.isfinite(dz)&(dz>0);accepted=above&np.isfinite(zenith)&(zenith<=c['camera_geometry']['max_view_zenith_deg'])
    for k,a in zip(counts,[keep,valid,above,accepted]):counts[k]+=int(a.sum())
    for k,a in [('horizontal_distance_m',distance),('camera_minus_surface_height_m',dz),('zenith_deg',zenith)]:
     vals=a[valid&np.isfinite(a)]
     if vals.size:limits[k][0]=min(limits[k][0],float(vals.min()));limits[k][1]=max(limits[k][1],float(vals.max()))
   failure['geometry_diagnostic']=dict(counts=counts,ranges=limits,camera_crs=meta['adopted_crs'],raster_crs=str(mask.crs),camera_sha256=c['source_metadata']['camera']['source_sha256'],surface_sha256=c['source_metadata']['surface_sha256'],interpretation='Diagnostic replay of configured nearest-camera scenario; no coordinate shifts or height changes')
 summary['failed_flights'].append(failure)
(out/'local_execution_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
