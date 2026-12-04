"""Read-only MRS2 BRDF/alpha investigation; write separate diagnostic artifacts.

No source/production model is overwritten. Alpha-aware original reconstruction is
an explicit comparison against the malformed legacy export, not an in-reader fix.
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.warp import reproject, Resampling

from spectralbridge import corrections as c
from spectralbridge.drone_campaign_inputs import bind_campaign_cube, file_sha256
from spectralbridge.neon_cube import NeonCube
from drone_cloud_workflow import write_json


def diagnose(*, working, original, legacy, stored_model, output, scratch):
    output, scratch = Path(output), Path(scratch)
    output.mkdir(parents=True, exist_ok=True)
    scratch.mkdir(parents=True, exist_ok=True)
    cube = NeonCube(working)
    bind_campaign_cube(cube)
    base_mask = cube.mask_no_data.copy()
    old = json.loads(Path(stored_model).read_text())
    with rasterio.open(original) as src, rasterio.open(legacy) as dst:
        alpha_indices = [i for i, v in enumerate(src.colorinterp, 1) if v.name == 'alpha']
        if len(alpha_indices) != 1:
            raise ValueError('Original must explicitly declare one alpha band')
        alpha = src.read(alpha_indices[0], out_dtype='float32')
        alpha_max = float(np.max(alpha))
        warped_alpha = np.full(dst.shape, np.nan, 'float32')
        reproject(alpha, warped_alpha, src_transform=src.transform, src_crs=src.crs,
                  dst_transform=dst.transform, dst_crs=dst.crs, dst_nodata=np.nan,
                  resampling=Resampling.bilinear, num_threads=1)
        extra = dst.read(11)
        finite = np.isfinite(extra) & np.isfinite(warped_alpha)
        alpha_error = np.abs(extra[finite]-warped_alpha[finite]*(10000/alpha_max))
        opaque = np.isfinite(warped_alpha) & (warped_alpha >= alpha_max-8*np.spacing(np.float32(alpha_max)))
        transparent = np.isfinite(warped_alpha) & (warped_alpha == 0)
        original_valid = alpha > 0
        clean_file = scratch/'alpha_aware_original_fixed10k.tif'
        profile = dst.profile.copy()
        profile.update(count=10, dtype='float32', nodata=np.nan)
        with rasterio.open(clean_file, 'w', **profile) as clean:
            for band in range(1,11):
                print(f'[MRS2 diagnosis] Reconstruct original alpha-aware band {band}/10', flush=True)
                a = src.read(band, out_dtype='float32')
                a[~original_valid] = np.nan
                out = np.full(dst.shape, np.nan, 'float32')
                reproject(a, out, src_transform=src.transform, src_crs=src.crs, src_nodata=np.nan,
                          dst_transform=dst.transform, dst_crs=dst.crs, dst_nodata=np.nan,
                          resampling=Resampling.bilinear, num_threads=1)
                out *= np.float32(10000/65535)
                clean.write(out,band)
        legacy_bright = np.isfinite(cube.data).all(axis=-1) & (np.min(cube.data,axis=-1)>9000)
        for band in [0,1,5,9]:
            actual = dst.read(band+1)
            good = np.isfinite(actual) & np.isfinite(cube.data[...,band])
            np.testing.assert_array_equal(actual[good],cube.data[...,band][good])
        source = dict(original_sha256=file_sha256(original), legacy_sha256=file_sha256(legacy),
                      original_alpha_band=alpha_indices[0], original_colorinterp=[v.name for v in src.colorinterp],
                      legacy_colorinterp=[v.name for v in dst.colorinterp],
                      alpha_warp_scaled_residual_p50_p99_max=np.quantile(alpha_error,[.5,.99,1]).tolist(),
                      transparent_legacy_valid=int((transparent & base_mask).sum()),
                      bright_all_bands_pixels=int(legacy_bright.sum()),
                      bright_all_bands_with_transparent_alpha=int((legacy_bright & transparent).sum()),
                      fully_opaque_source_pixels=int((opaque & base_mask).sum()),
                      rows=dst.height,columns=dst.width,
                      clean_source_sha256=file_sha256(clean_file),
                      clean_recipe='Original declared alpha>0 before bilinear reprojection onto unchanged legacy grid; original DN*10000/65535. No brightness adjustment or dark-pixel exclusion.')
    write_json(output/'source_alpha_audit.json',source)
    old_data = cube.data
    with rasterio.open(clean_file) as src:
        clean_data = np.moveaxis(src.read(),0,-1)
    variants = [('legacy',old_data,base_mask),
                ('legacy_opaque_only',old_data,base_mask & opaque),
                ('alpha_aware_original',clean_data,base_mask & np.isfinite(clean_data).all(axis=-1))]
    config = c.BRDFKernelConfig(**old['kernel_config'])
    reference = c._reference_design(c.ReferenceGeometry(),config)
    results = {}
    maps = {}
    for label,data,mask in variants:
        print('[MRS2 diagnosis] Fit variant',label,flush=True)
        cube.data = data
        cube.mask_no_data = mask
        cube.source_valid_mask = mask
        X,valid,_ = c._brdf_design(cube,config)
        C = c.fit_scs_c_coefficients(cube)
        records = []
        for stage in ['raw','topographic']:
            # One response plane and fit matrix at a time; no pixel Parquet cache.
            for band in [1,5,9]:
                print('[MRS2 diagnosis]',label,stage,'band',band+1,flush=True)
                y = np.full(data.shape[:2],np.nan,'float32')
                for row in range(0,cube.lines,128):
                    end = min(cube.lines,row+128)
                    chunk = data[row:end]
                    corrected = (c.apply_topo_correct(cube,chunk,row,end,0,cube.columns,scs_c=C)
                                 if stage=='topographic' else chunk)
                    y[row:end] = cube.radiometry.to_physical(corrected[...,band],band_index=band)
                source_finite = mask & np.isfinite(y) & cube.radiometry.valid_stored(data[...,band],band_index=band,nodata=cube.no_data)
                eligible = valid & source_finite & (y>=0) & (y<=2)
                A = X[eligible].astype('float64')
                target = y[eligible].astype('float64')
                beta,_,rank,singular = np.linalg.lstsq(A,target,rcond=None)
                residual = target-A@beta
                sigma2 = float(residual@residual/(len(target)-3))
                R = np.linalg.qr(A,mode='r')
                inv_R = np.linalg.solve(R,np.eye(3))
                cov = sigma2*(inv_R@inv_R.T)
                domain = X[valid].astype('float64')
                pred,ref,pred_se,ref_se,resolved = c._brdf_predictions(domain,reference,beta,cov)
                mean = float(target.mean())
                total = float(np.sum((target-mean)**2))
                record = dict(band_index=band+1,wavelength_nm=float(cube.wavelengths[band]),stage=stage,
                              eligible=int(eligible.sum()),application=int(valid.sum()),rank=int(rank),
                              condition_number=float(singular[0]/singular[-1]),beta=beta.tolist(),
                              response_p0_p50_p95_p99_p100=np.quantile(target,[0,.5,.95,.99,1]).tolist(),
                              rmse=float(np.sqrt(np.mean(residual**2))),r2=1-float(residual@residual)/total,
                              predicted_p0_p01_p50_p99_p100=np.quantile(pred,[0,.01,.5,.99,1]).tolist(),
                              negative_predictions=int((pred<=0).sum()),unresolved_predictions=int((~resolved).sum()),
                              reference_prediction=ref,reference_se=ref_se,topographic_c=float(C[band]))
                if label=='legacy' and stage=='topographic':
                    saved=next(f for f in old['validation']['fits'] if f['band']==band)
                    record['saved_model_reference_difference']=ref-saved['reference_prediction']
                    record['saved_model_rmse_difference']=record['rmse']-saved['residual_rmse']
                    record['saved_model_unresolved_difference']=record['unresolved_predictions']-saved['unsupported_application_predictions']
                records.append(record)
                if band==1 and stage=='topographic':
                    pred_map=np.full(valid.shape,np.nan,'float32')
                    pred_map[valid]=pred
                    maps[label]=(y.copy(),pred_map)
                write_json(output/'independent_fits.json',dict(source_audit=source,variants=dict(results,**{label:records})))
        results[label]=records
    plot_diagnosis(maps,transparent,base_mask,output)
    cube.data=old_data
    return dict(source_audit=source,variants=results,diagnostic_only=True)


def plot_diagnosis(maps,transparent,base_mask,output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,3,figsize=(13,9),layout='constrained')
    for column,label in enumerate(['legacy','legacy_opaque_only','alpha_aware_original']):
        response,pred=maps[label]
        # Display limits only; every analytical summary uses untrimmed values.
        a=axes[0,column].imshow(response[::3,::3],vmin=0,vmax=.10,cmap='viridis')
        axes[0,column].set_title(label.replace('_',' ')+'\n475nm topographic response')
        b=axes[1,column].imshow(pred[::3,::3],vmin=-.05,vmax=.10,cmap='coolwarm')
        axes[1,column].set_title('475nm BRDF prediction\nnegative predictions remain visible')
        for row in range(2):
            axes[row,column].set_axis_off()
    fig.colorbar(a,ax=axes[0,:],label='Reflectance; display0–0.10 only')
    fig.colorbar(b,ax=axes[1,:],label='Predicted reflectance; display−0.05–0.10 only')
    fig.suptitle('MRS2 diagnostic: identical angles/kernel/estimator, different source validity',fontsize=14)
    fig.savefig(output/'brdf_source_comparison.png',dpi=160)
    fig.savefig(output/'brdf_source_comparison.svg')
    plt.close(fig)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ['working','original','legacy','stored-model','output','scratch']:
        p.add_argument('--'+arg,type=Path,required=True)
    a=p.parse_args()
    result=diagnose(working=a.working,original=a.original,legacy=a.legacy,stored_model=a.stored_model,output=a.output,scratch=a.scratch)
    write_json(a.output/'diagnosis.json',result)
