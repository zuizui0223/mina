"""Aggregate the frozen adjacent-density diagnostic; no outcome-selected filters."""
from pathlib import Path
import argparse, hashlib, json
import numpy as np
import pandas as pd

P = Path(__file__).resolve().parent
ID = ['model','region','tile','block','scenario','sampling','thermo']
SUPPORT = ['q_raw','candidate_raw','q_native','candidate_native','ref_depth','offset_up','offset_down']
EPS = 1e-8

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def conditional(frame):
    z=frame.copy()
    for c in list(z):
        if c.endswith('_mass') and c not in ['lower_mass','upper_mass','both_mass','neither_mass']:
            z[c.removesuffix('_mass')+'_conditional']=z[c].div(z.lower_mass.where(z.lower_mass>0))
    return z

def panels(z,metrics):
    yield 'model_equal',z
    yield 'institution_equal',z.groupby('institution',as_index=False)[metrics].mean()
    yield 'omit_MRI',z.loc[z.model!='MRI-ESM2-0']
    yield 'exact_equal_offsets',z.loc[np.isclose(z.offset_up,z.offset_down,atol=1e-9,rtol=0)]

def summarize(m,keys,metrics,selected=False):
    out=[]
    for val,z in m.groupby(keys,sort=True,dropna=False):
        if not isinstance(val,tuple):val=(val,)
        for weight,g in panels(z,metrics):
            r=dict(zip(keys,val));r.update(weight=weight,n=len(g))
            r.update(g[metrics].mean().to_dict())
            if selected:
                flags=g.lower_mass>0
                r['supported_units']=int(flags.sum())
                signmetrics=['density_per10m_mass','thermal_per10m_mass','haline_per10m_mass','directional']
            else:
                flags=np.ones(len(g),dtype=bool)
                signmetrics=['density_per10m','thermal_per10m','haline_per10m','T_offset','S_offset']
            for k in signmetrics:
                if k not in g:continue
                use=np.ones(len(g),dtype=bool) if k=='directional' else flags
                a=g.loc[use,k]
                if selected and k.endswith('_mass'):
                    a=a/g.loc[use,'lower_mass']
                r[k+'_positive']=int((a>EPS).sum())
                r[k+'_negative']=int((a< -EPS).sum())
                r[k+'_tied']=int((abs(a)<=EPS).sum())
                r[k+'_undefined']=len(g)-len(a)
            out.append(r)
    e=pd.DataFrame(out)
    return conditional(e) if selected else e

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--roster',type=Path,default=P/'TableS6_CMIP6_model_roster.csv')
    args=parser.parse_args()
    qpaths=sorted((P/'checkpoints').glob('*_qa.json'))
    qa=[json.loads(p.read_text()) for p in qpaths]
    assert len(qa)==13,len(qa)
    roster=pd.read_csv(args.roster).rename(columns={'source_id':'model','institution_id':'institution'})
    paths={kind:sorted((P/'checkpoints').glob('*_'+kind+'.csv')) for kind in ['background','selected','support']}
    for v in paths.values():assert len(v)==13
    B=pd.concat([pd.read_csv(p) for p in paths['background']],ignore_index=True)
    S=pd.concat([pd.read_csv(p) for p in paths['selected']],ignore_index=True)
    U=pd.concat([pd.read_csv(p) for p in paths['support']],ignore_index=True)
    assert len(B)==6240 and len(S)==16640 and len(U)==520,(len(B),len(S),len(U))
    assert not B.duplicated(ID).any()
    assert not S.duplicated(ID+['method','scale']).any()
    cats=[c for c in B if c.startswith('sign_')]
    assert len(cats)==9,cats
    np.testing.assert_allclose(B[cats].sum(axis=1),1,atol=1e-12)
    np.testing.assert_allclose(S[[c+'_mass' for c in cats]].sum(axis=1),S.lower_mass,atol=1e-12)
    np.testing.assert_allclose(B.density_positive+B.density_tied+B.density_negative,1,atol=1e-12)
    np.testing.assert_allclose(S.density_positive_mass+S.density_tied_mass+S.density_negative_mass,S.lower_mass,atol=1e-12)
    for suffix in ['delta','per_m','per10m']:
        np.testing.assert_allclose(B['thermal_'+suffix]+B['haline_'+suffix],B['density_'+suffix],atol=1e-11)
        np.testing.assert_allclose(S['thermal_'+suffix+'_mass']+S['haline_'+suffix+'_mass'],S['density_'+suffix+'_mass'],atol=1e-11)
    np.testing.assert_allclose(S.lower_mass+S.upper_mass+S.both_mass+S.neither_mass,S.fixed_failure,atol=1e-12)
    np.testing.assert_allclose(S.lower_mass-S.upper_mass,S.directional,atol=1e-12)
    commonkeys=['model','region','scenario','sampling','thermo']
    metricsB=[c for c in B if c not in ID]
    metricsS=[c for c in S if c not in ID+['method','scale']]
    assert all(pd.api.types.is_numeric_dtype(B[c]) for c in metricsB)
    assert all(pd.api.types.is_numeric_dtype(S[c]) for c in metricsS)
    BM=B.groupby(commonkeys,as_index=False)[metricsB].mean().merge(roster[['model','institution']],on='model',validate='many_to_one')
    SM=S.groupby(commonkeys+['method','scale'],as_index=False)[metricsS].mean().merge(roster[['model','institution']],on='model',validate='many_to_one')
    assert len(BM)==468 and len(SM)==1248
    assert BM.institution.nunique()==10
    BE=summarize(BM,commonkeys[1:],metricsB)
    SE=summarize(SM,commonkeys[1:]+['method','scale'],metricsS,True)
    # Paired changes of ALL-candidate structure; no conditioning on analog recovery.
    diffs=[]
    for comparison,future,base in [('ssp245_minus_historical','ssp245','historical'),('ssp585_minus_historical','ssp585','historical'),('ssp585_minus_ssp245','ssp585','ssp245')]:
        keys=['model','region','sampling','thermo']
        a=BM.query('scenario==@future').set_index(keys)
        b=BM.query('scenario==@base').set_index(keys).loc[a.index]
        v=a[metricsB]-b[metricsB]
        # Depth/support metadata describe the pair, not change quantities.
        for c in SUPPORT:
            if c in v: v[c]=a[c]
        v['institution']=a.institution
        v['comparison']=comparison
        diffs.append(v.reset_index())
    DM=pd.concat(diffs,ignore_index=True)
    DE=summarize(DM,['region','sampling','thermo','comparison'],metricsB)
    for frame,name in [(B,'background_tile.csv.gz'),(S,'selected_tile.csv.gz'),(U,'support.csv'),(BM,'background_model.csv'),(conditional(SM),'selected_model.csv'),(BE,'background_summary.csv'),(SE,'selected_summary.csv'),(DM,'background_change_model.csv'),(DE,'background_change_summary.csv')]:
        kw={'compression':{'method':'gzip','mtime':0}} if name.endswith('.gz') else {}
        frame.to_csv(P/name,index=False,**kw)
    primary=[]
    bb=BE.query('sampling=="raw" and thermo=="CT" and weight=="model_equal"')
    ss=SE.query('sampling=="raw" and thermo=="CT" and weight=="model_equal" and method=="annual_sd" and scale==1')
    dd=DE.query('sampling=="raw" and thermo=="CT" and weight=="model_equal" and comparison=="ssp585_minus_historical"')
    for region in ['regional','BISC','GOPT']:
        h=bb.query('region==@region and scenario=="historical"').iloc[0]
        f=bb.query('region==@region and scenario=="ssp585"').iloc[0]
        x=ss.query('region==@region and scenario=="ssp585"').iloc[0]
        c=dd.query('region==@region').iloc[0]
        primary.append(dict(region=region,background_cooler_saltier_pct=100*f.sign_Tneg_Spos,selected_cooler_saltier_pct=100*x.sign_Tneg_Spos_conditional,lower_only_reference_pct=100*x.lower_mass,selected_lower_T_offset_C=x.T_offset_conditional,selected_lower_S_offset=x.S_offset_conditional,selected_density_per10m=x.density_per10m_conditional,background_historical_density_per10m=h.density_per10m,background_ssp585_density_per10m=f.density_per10m,background_change_pct=100*(f.density_per10m/h.density_per10m-1),density_increase_models=int(c.density_per10m_positive),density_decrease_models=int(c.density_per10m_negative)))
    pd.DataFrame(primary).to_csv(P/'TableS10_primary.csv',index=False)
    receipt={'background_tile_rows':len(B),'selected_tile_rows':len(S),'support_rows':len(U),'background_model_rows':len(BM),'selected_model_rows':len(SM),'background_summary_rows':len(BE),'selected_summary_rows':len(SE),'background_change_model_rows':len(DM),'background_change_summary_rows':len(DE),'models':13,'institutions':10,'all_partitions_and_density_decompositions':'PASS','selection_denominator':'conditional ratios formed after averaging numerator/denominator masses','numerical_sign_zero':EPS,'model_qa_files':{str(p.relative_to(P)):sha(p) for p in qpaths},'output_sha256':{p.name:sha(p) for p in P.glob('*.csv*')},'scoring_qa':qa}
    (P/'qa.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k not in ['model_qa_files','output_sha256','scoring_qa']},indent=2))
    print('\nPrimary all-candidate density structure:')
    print(BE.query('sampling=="raw" and thermo=="CT" and weight=="model_equal"')[['region','scenario','T_offset','S_offset','density_per10m','thermal_per10m','haline_per10m','density_positive','haline_dominant']].to_string(index=False))
    print('\nPrimary selected lower-only structure:')
    cols=['region','scenario','lower_mass','T_offset_conditional','S_offset_conditional','density_per10m_conditional','thermal_per10m_conditional','haline_per10m_conditional','density_positive_conditional','haline_dominant_conditional']
    print(SE.query('sampling=="raw" and thermo=="CT" and weight=="model_equal" and method=="annual_sd" and scale==1')[cols].to_string(index=False))

if __name__=='__main__':main()
