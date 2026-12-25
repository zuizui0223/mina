"""Stage and audit the existing vertical extractor for the complete common grid.

Run from a trusted checkout of zuizui0223/mina at b10c7ee6a95c83966fb00319d2992180270f8d50.
No network by default. A new per-model output directory is required.
"""
import argparse, csv, hashlib, io, json, subprocess, sys, zipfile
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
SOURCE=Path('research/macro_marine_land_footprint_v1/gentoo_external_reference_20261129/predator_exposure_20261208/vertical_cmip6/extract_stage1.py')
SOURCE_SHA='1cf0cc5d272b8fb71e61d5685ed2ed92ac8ecb246a6c48e1220b666ed032e87f'
FRAME='13bfe5866a27f6fbfad681ed4a44d834f6019c663f94193e1039e96b81c22060'
INV='7cde44d958bf402e0abd06b23e6a7b817d717330e145a83020536fbd0084a3d1'
MASK_SHA='9f6c0b291ad4bfa823e172a940c9b3cf8b431ecc8a3b8c322935cd31d7087d13'
H=lambda b:hashlib.sha256(b).hexdigest()

def modified(source):
    data=source.read_bytes()
    if H(data)!=SOURCE_SHA:raise ValueError('Unexpected source digest')
    script=data.decode()
    a=script.index('    tiles=f[f.tile.isin(TILES)]')
    b=script.index('    common=np.unpackbits(',a)
    c=script.index('    needed=np.zeros(',b)
    d=script.index('    # Inspect all vertical stores',c)
    script=script[:a]+script[b:c]+'    use=np.flatnonzero(common)\n'+script[d:]
    # The new copy runs in a model-specific directory, not underneath the source tree.
    old='str(Path(__file__).resolve().parents[2]/"ecological_connection")'
    assert script.count(old)==1
    script=script.replace(old,'str(Path(sys.argv[3]).resolve().parents[2]/"ecological_connection")')
    compile(script,'full_common_grid.py','exec')
    return script

def archive(z,name,sha,target=None):
    b=z.read(name)
    if H(b)!=sha:raise ValueError('Wrong hash for '+name)
    with zipfile.ZipFile(io.BytesIO(b)) as nested:
        if nested.testzip() is not None:raise ValueError('CRC failure for '+name)
        if 'SHA256SUMS' in nested.namelist():
            for line in nested.read('SHA256SUMS').decode().splitlines():
                digest,member=line.split(maxsplit=1)
                if H(nested.read(member.removeprefix('./')))!=digest:raise ValueError(member)
    if target:target.write_bytes(b)
    return zipfile.ZipFile(io.BytesIO(b))

def audit_result(out,row,prior):
    result=out/'vertical_pilot'
    report=json.loads((result/'receipt.json').read_text())
    assert report['status']=='EXTRACTED' and report['selected_centers']==33711
    assert report['model']==row['model'] and report['original_native_replay']
    assert report['decoded_bytes']==int(row['decoded_bytes'])
    with np.load(result/'vertical_fields.npz',allow_pickle=False) as a:
        idx=a['raw_index'];assert idx.shape==(33711,) and (np.diff(idx)>0).all()
        common=np.zeros(34135,bool);common[idx]=True;assert H(common.tobytes())==MASK_SHA
        raw=prior['raw_index'];p=np.searchsorted(idx,raw)
        np.testing.assert_array_equal(idx[p],raw)
        np.testing.assert_array_equal(a['depth_m'],prior['depth_m'])
        for k in ('sample_id','lat','lon','native_index'):np.testing.assert_array_equal(a[k][p],prior[k])
        for key in ('historical','ssp245','ssp585'):
            np.testing.assert_array_equal(a[key][:,p],prior[key])
    print('Exact regional overlap verified',row['model'],len(raw))

def main():
    if not __debug__:raise RuntimeError('Run without -O')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle',type=Path)
    parser.add_argument('--source',type=Path,default=SOURCE)
    parser.add_argument('--model')
    parser.add_argument('--out',type=Path)
    parser.add_argument('--extract',action='store_true',help='Explicitly retrieve native climate fields for one model and verify regional overlap.')
    parser.add_argument('--check-existing',action='store_true',help='Validate an already retrieved output without a network request.')
    args=parser.parse_args()
    if args.extract and args.check_existing:parser.error('Choose one operation')
    if (args.extract or args.check_existing) and not (args.model and args.out):
        parser.error('--model and --out are required for retrieval or replay')
    with (ROOT/'input_plan.csv').open() as f:rows=list(csv.DictReader(f))
    assert len(rows)==len(set(x['model'] for x in rows))==13
    selected=[r for r in rows if not args.model or r['model']==args.model]
    if not selected:parser.error('Unknown model')
    script=modified(args.source)
    output=args.out if args.extract else None
    if output:
        assert (args.source.resolve().parents[2]/'ecological_connection'/'cmip6_offshore_accessibility.py').is_file()
        output.mkdir(parents=True,exist_ok=False)
        (output/'full_common_grid.py').write_text(script)
    with zipfile.ZipFile(args.bundle) as z:
        with archive(z,'vertical_inventory_original.zip',INV,output/'inventory.zip' if output else None) as f:inv=json.loads(f.read('inventory.json'))
        archive(z,'regional_frame.zip',FRAME,output/'frame.zip' if output else None).close()
        for row in selected:
            name=row['model']
            stores=[r for r in inv['stores'] if r['source_id']==name]
            assert len(stores)==6 and all(r['shape'][1:]==r['chunks'][1:] for r in stores)
            assert max(int(np.prod(r['chunks']))*np.dtype(r['dtype']).itemsize for r in stores)==int(row['max_chunk_bytes'])<=10**9
            with archive(z,row['surface_member'],row['surface_sha256'],output/'surface.zip' if output else None) as surface:
                assert json.loads(surface.read('receipt.json'))['model']==name
            prior_name='vertical-regional-' + name+'.zip' if name in ['CIESM','MPI-ESM1-2-LR','FGOALS-g3'] else 'vertical-local-'+name+'.zip'
            with archive(z,prior_name,row['vertical_sha256']) as previous:
                report=json.loads(previous.read('receipt.json'))
                assert report['model']==name and report['selected_centers']==5453
                assert report['decoded_bytes']==int(row['decoded_bytes'])<=36*10**9
                if args.extract:
                    subprocess.run([sys.executable,'full_common_grid.py',name,row['surface_sha256'],str(args.source.resolve())],cwd=output,check=True)
                if args.extract or args.check_existing:
                    with np.load(io.BytesIO(previous.read('vertical_fields.npz')),allow_pickle=False) as prior:audit_result(args.out,row,prior)
            print(name,report['decoded_bytes'],'decoded bytes for vertical fields')
    print('INPUTS VERIFIED',len(selected),'models',sum(int(x['decoded_bytes']) for x in selected),'decoded bytes')
    if not args.extract and not args.check_existing:print('Offline input check only. No expanded climate fields read.')
if __name__=='__main__':main()
