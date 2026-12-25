"""Rebuild the historical gentoo validation and verify its primary and sensitivity results offline."""
import argparse
import csv
from hashlib import sha256
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import zipfile


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verified_members(contents):
    entries={}
    for line in contents.splitlines():
        hexdigest,name=line.split('  ',1)
        if name in entries or len(hexdigest)!=64 or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError(f'Invalid manifest entry: {name}')
        entries[name]=hexdigest
    return entries


def prepare(root, archive):
    if archive:
        with zipfile.ZipFile(archive) as package:
            raw=package.read('manifest.sha256')
            manifest=verified_members(raw.decode('utf8'))
            assert sorted(package.namelist())==sorted([*manifest,'manifest.sha256'])
            for name in [*manifest,'manifest.sha256']:
                dest=root/name; data=package.read(name)
                if name in manifest:
                    assert sha256(data).hexdigest()==manifest[name],name
                if dest.exists():
                    if dest.read_bytes()!=data:
                        raise ValueError(f'Conflicting file in work directory: {name}')
                else:
                    dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data)
    manifest=verified_members((root/'manifest.sha256').read_text())
    for name,expected in manifest.items():
        if digest(root/name)!=expected:
            raise ValueError(f'Input digest mismatch for {name}')
    return len(manifest)


def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def run_modules(root):
    for args in [
        ['counts/assemble.py'],
        ['climate/build_external.py','--source','.'],
        ['climate/score_tiles.py','--frame','inputs/frame.zip','--future','inputs/future.zip',
         '--hydro','bioval/climate/hydro.zip','--training','bioval/counts/training_reference_pre2015.csv',
         '--ssi','global/ssi2011_audit.csv','--external-pre2015','bioval/climate/external_pre2015.csv',
         '--modern-roster','global/roster.csv','--modern-climate','global/final_env/reference_climate.csv',
         '--output','bioval/climate'],
        ['polynya/build.py'],
        ['analysis/validate.py','--p100','bioval/polynya/p100_pre2015_tiles.csv',
         '--p100-column','p100_aug_oct_fraction'],
        ['analysis/strict.py'],['analysis/paired_contrast.py'],['audit/blind_primary.py']]:
        print('Running',args[0],flush=True)
        subprocess.run([sys.executable,'bioval/'+args[0],*args[1:]],cwd=root,check=True)


def verify(root, manifest_entries):
    import pandas as pd
    project=root/'bioval'
    spec=importlib.util.spec_from_file_location('blind_primary',project/'audit/blind_primary.py')
    independent=importlib.util.module_from_spec(spec);spec.loader.exec_module(independent)
    audit=json.loads((project/'audit/decision.json').read_text())
    a=audit['all_eligible']
    assert a=={'sites':27,'tiles':17,'blocks':5,'site_seasons':114}
    results=rows(project/'analysis/summary.csv')
    primary=[r for r in results if r['cohort']=='all_sources_theil_sen']
    tr=pd.read_csv(project/'audit/tile_trends.csv')
    poly=tr.merge(pd.read_csv(project/'polynya/p100_pre2015_tiles.csv'),on=['tile','block'],validate='one_to_one')
    poly=poly[poly.groupby('block').tile.transform('size')>=2]
    _,p100=independent.summarize(poly,'p100_aug_oct_fraction','historical_polynya')
    (project/'audit/p100_primary.json').write_text(json.dumps(p100,indent=2)+'\n')
    lookup={'SIC':'score_sic','SIC_SSS_SST':'score_joint'}
    select={}
    for r in primary:
        ref=r['reference']; metric=r['predictor']
        if ref=='historical_polynya':
            decision=p100
        elif ref in audit['references']:
            decision=audit['references'][ref][lookup[metric]]
        else:
            continue
        for field,target in [('informative_blocks','blocks'),('compared_tiles','tiles'),('compared_sites','sites'),
                             ('pairs','pairs'),('agree','win'),('disagree','lose'),('ties','tied'),
                             ('balanced_concordance','block_balanced'),('pooled_concordance','pair_pooled'),
                             ('exact_permutation_two_sided','exact_p_two_sided')]:
            assert math.isclose(float(r[field]),decision[target],abs_tol=1e-12,rel_tol=0),(ref,metric,field)
        select[ref+'/'+metric]={'concordance':decision['block_balanced'],'exact_p':decision['exact_p_two_sided'],
                               'wins':decision['win'],'pairs':decision['pairs'],'permutations':decision['exact_p_denominator']}
    expected={'pre2015_expanded/SIC':(.625,14,540452),
              'pre2015_expanded/SIC_SSS_SST':(23/60,13,573672),
              'historical_polynya/P100':(11/30,12,507606)}
    for name,(concordance,agree,pnum) in expected.items():
        s=select[name]
        assert abs(s['concordance']-concordance)<1e-12 and s['wins']==agree and s['pairs']==29
        assert s['permutations']==1036800 and abs(s['exact_p']-pnum/1036800)<1e-12
    diff=next(r for r in json.loads((project/'analysis/paired_contrast.json').read_text())
              if r['reference']=='pre2015_expanded')
    assert (diff['concordant_joint_only'],diff['concordant_sea_ice_only'])==(5,6)
    assert math.isclose(diff['equal_block_joint_minus_ice'],-29/120,abs_tol=1e-12)
    assert math.isclose(diff['exact_p_two_sided'],.5583333333333333,abs_tol=1e-12)
    strict=rows(project/'analysis/strict_2024_2025_summary.csv')
    assert len(strict)==4
    for r in strict:
        assert tuple(int(r[k]) for k in ('eligible_sites','eligible_tiles','informative_blocks','pairs','agree'))==(5,5,1,3,2)
    envqa=json.loads((project/'climate/qa.json').read_text())
    polqa=json.loads((project/'polynya/support.json').read_text())
    assert envqa['frame_tiles']==1401 and envqa['pre2015_external_rows']==69 and envqa['pre2015_external_unique_vectors']==59
    assert polqa['n_verified_monthly_tile_records']==77490 and polqa['common_1401']==1401
    outputs=['analysis/summary.csv','analysis/paired_contrast.json','analysis/strict_2024_2025_summary.csv',
             'audit/decision.json','audit/p100_primary.json','counts/training_reference_pre2015.csv',
             'climate/tile_scores.csv','polynya/p100_pre2015_tiles.csv']
    report={'status':'PASS','verified_archive_manifest_entries':manifest_entries,'primary_eligible':a,
            'compared_sites':26,'compared_tiles':16,'informative_blocks':4,'comparisons':select,
            'paired_climate_contrast':diff,'strict_2024_2025':{'sites':5,'comparable_sites':3,'blocks':1,'pairs':3,'concordant':2},
            'input_coverage':{'physical_tiles':1401,'pre2015_antarctic_reference_tiles':45,'external_breeding_records':69,
                              'external_unique_climates':59,'verified_P100_tile_months':77490},
            'reconstructed_output_sha256':{p:digest(project/p) for p in outputs}}
    (project/'replay_pass.json').write_text(json.dumps(report,indent=2)+'\n')
    print('PASS:',project/'replay_pass.json')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path,default=Path(__file__).resolve().parents[1],
                        help='Directory containing the extracted files, or a new output directory for --archive.')
    parser.add_argument('--archive',type=Path,help='Optional deterministic offline input and code archive.')
    args=parser.parse_args()
    root=args.directory.resolve();root.mkdir(parents=True,exist_ok=True)
    count=prepare(root,args.archive);run_modules(root);verify(root,count)
