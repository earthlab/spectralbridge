import json
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from spectralbridge.envi import hdr_to_dict,memmap_bsq
out=Path('provenance/drone-campaign/2026-12-04');report=json.loads((out/'local_campaign_result.json').read_text());checks=[]
for key,status in report['flights'].items():
 if status['status']!='complete':continue
 flight=Path(status['flight_dir']);result=json.loads((flight.parent/'pipeline_result.json').read_text());product=result['qa_summary']['files'][0]['translation_products'][0]
 source,target=Path(product['source_corrected_img']),Path(product['output_img']);sh,th=hdr_to_dict(source.with_suffix('.hdr')),hdr_to_dict(target.with_suffix('.hdr'));raw,translated=memmap_bsq(source,sh),memmap_bsq(target,th)
 scales=np.broadcast_to(np.asarray(product['input_radiometry']['scale']),(raw.shape[0],));offsets=np.broadcast_to(np.asarray(product['input_radiometry']['offset']),(raw.shape[0],));factor=float(th['reflectance scale factor']);nodata=float(sh['data ignore value']);bands=[]
 for index,band in enumerate(product['bands']):
  native=band['native_source_band_index']-1;gain=1+product['brightness_adjustment']['configuration']['bands'][str(band['target_band_index'])]/100;count=0;maximum=0.
  for row in range(0,raw.shape[1],128):
   values=np.asarray(raw[native,row:row+128],dtype=float);actual=np.asarray(translated[index,row:row+128],dtype=float);valid=np.isfinite(values)&(values!=nodata)
   assert np.array_equal(valid,np.isfinite(actual)&(actual!=nodata)),flight
   expected=((values[valid]*scales[native]+offsets[native])*band['slope']+band['intercept'])*gain
   assert np.allclose(actual[valid]/factor,expected,rtol=2e-6,atol=2e-7),flight
   if expected.size:maximum=max(maximum,float(np.max(np.abs(actual[valid]/factor-expected))))
   count+=int(valid.sum())
  bands.append(dict(band=band['target_band_index'],valid_pixels=count,maximum_absolute_physical_reflectance_error=maximum))
 tables=[]
 for paths,cube,ss,oo in [(result.get('outputs',[]),raw,scales,offsets),(result.get('translated_libraries',[]),translated,np.full(5,1/factor),np.zeros(5))]:
  for path in paths:
   if not str(path).endswith('_polygons.parquet'):continue
   pf=pq.ParquetFile(path);cols=[c for c in pf.schema.names if c.startswith(('micasense_b','raw_b'))];assert len(cols)==cube.shape[0];rows=0;maximum=0.
   for batch in pf.iter_batches(batch_size=65536,columns=['row','col',*cols]):
    ys,xs=batch.column(0).to_numpy().astype(int),batch.column(1).to_numpy().astype(int)
    for index in range(len(cols)):
     expected=np.asarray(cube[index,ys,xs],dtype=float)*ss[index]+oo[index];actual=batch.column(index+2).to_numpy();assert np.allclose(actual,expected,rtol=2e-6,atol=2e-7),path
     if expected.size:maximum=max(maximum,float(np.max(np.abs(actual-expected))))
    rows+=batch.num_rows
   tables.append(dict(path=str(path),rows=rows,maximum_absolute_physical_reflectance_error=maximum))
 checks.append(dict(flight_id=flight.name,bands=bands,tables=tables));print('Verified',len(checks),flight.name,flush=True)
(out/'local_value_verification.json').write_text(json.dumps(dict(status='pass',completed_flights=len(checks),campaign_signature=report['signature'],rtol=2e-6,atol=2e-7,checks=checks),indent=2)+'\n')
