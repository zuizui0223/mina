"""Exploratory paired-year settlement-index bridge, frozen before association.
Use one within-source-label/species adjacent-year difference only if the
label has >=3 observed seasons, constant tile and cam, unique seasons.
Aggregate changes across stable labels within tile/species/year transition.
No absolute date conversion. Constant date origin cancels; year-transition
effects absorb common annual coding offsets, not label-specific changes.
July/August antecedence is plausible from published season dates and the
encoding sanity audit, NOT formally documented for every row. Do not
describe as causal or externally validated, nor as validation of summer
DJF three-axis future forecasts. Primary observation-weighted salinity
gate failed. This is a separate two-axis exploratory comparison.

Freeze M0 species and transition-year effects; M1 adds August median
camera air temperature change and signed July/August SIC change; M2 adds
signed EN4 temperature change; M3 adds the original-scale two-axis
compound regional nonavailability change (K=2 locally, no strict 300km
analogue). Same complete cases throughout, no variable/window selection.
Primary equal-tile-transition weights, equal-block sensitivity. OLS slopes
with all fixed effects, rank and condition diagnostics, leave-one-block
sign sensitivity; no p-values. Training-only scaling, fixed ridge alpha=1,
LOBO comparison of nested model MAE; adjacent blocks and 300km search
domains overlap, so internal geographic stress test, not external transfer.
Report all models and all fixed half/double-scale sensitivity fits.
"""
import io,json,sys,hashlib
from pathlib import Path
import numpy as np,pandas as pd
from settlement_zenodo_source_audit import fetch
from settlement_geographic_support import URL,PIN
from settlement_antecedent_physical_support import get_geometry
SPECIES=["Adelie","Chinstrap","Gentoo"]
AIR="tmedian_8"
FEATURES=["signed_sic","signed_thetao","scale_1.0_compound_unmatched300","scale_0.5_compound_unmatched300","scale_2.0_compound_unmatched300"]
BASE=["signed_sic","aug_air"]
def finite(d,cols):return np.isfinite(d[cols].to_numpy(float)).all(1)
def panel(frame,physical):
    raw,r=fetch(URL);assert r["sha256"]==PIN
    d=pd.read_csv(io.BytesIO(raw));assert len(d)==288
    d["year"]=d.season.str.extract(r"^s(\d{2})-\d{2}$")[0].astype(int)+2000
    for c in ("settlement",AIR):d[c]=pd.to_numeric(d[c],errors="coerce")
    core=d[d.lat<=-60].copy()
    g,_=get_geometry(frame)
    keys=["colname","cam","species","year"]
    assert not core.duplicated(keys).any() and not g.duplicated(keys).any()
    core=core.merge(g[keys+["tile","block"]],on=keys,validate="one_to_one")
    assert len(core)==261
    phys=pd.read_csv(physical/"two_axis_tile_year.csv",dtype={"block":str})
    assert not phys.duplicated(["tile","block","year"]).any()
    assert phys.tile.nunique()==22 and set(phys.year)<=set(range(2011,2022))
    assert finite(phys,FEATURES).all()
    core=core.merge(phys[["tile","block","year"]+FEATURES],on=["tile","block","year"],validate="many_to_one",how="left")
    assert finite(core,FEATURES).all()
    stable=[];allpairs=[];pairs=[]
    for (label,sp),z in core.groupby(["colname","species"]):
        if z.tile.nunique()!=1 or z.cam.nunique()!=1 or z.duplicated("year").any():continue
        z=z.sort_values("year");n=len(z)
        if n>=3:stable.append(z)
        for i in range(n-1):
            a,b=z.iloc[i],z.iloc[i+1]
            if b.year-a.year!=1:continue
            row=dict(tile=int(a.tile),block=str(a.block),species=sp,year=int(b.year),
                     label=str(label),n_history=n,model_peninsula_both=bool(a["model"]==b["model"]=="Peninsula"),
                     delta_settlement=float(b.settlement-a.settlement),
                     aug_air=float(b[AIR]-a[AIR]),**{k:float(b[k]-a[k]) for k in FEATURES})
            allpairs.append(row)
            if n>=3:pairs.append(row)
    stable=pd.concat(stable,ignore_index=True);aa=pd.DataFrame(allpairs);bb=pd.DataFrame(pairs)
    k=["tile","block","species","year"]
    assert len(stable)==221 and len(aa)==140 and aa[k].drop_duplicates().shape[0]==92 and aa.block.nunique()==6
    metrics=["delta_settlement","aug_air"]+FEATURES
    def group(z):
        z=z[finite(z,metrics)].copy()
        assert not z.duplicated(k+["label"]).any()
        assert all((z.groupby(k)[v].max()-z.groupby(k)[v].min()).abs().max()<1e-8 for v in FEATURES)
        out=z.groupby(k,as_index=False)[metrics].mean()
        out["n_labels"]=z.groupby(k).size().values
        return out
    primary=group(bb)
    alternate=group(bb[bb.model_peninsula_both])
    receipt=dict(n_raw_rows=len(d),n_core=len(core),n_stable_rows=len(stable),all_label_pairs=len(aa),all_unique_pairs=92,
        n_eligible_label_pairs=len(bb),n_complete_label_pairs=int(finite(bb,metrics).sum()),n_unique_pairs=len(primary),n_tiles=int(primary.tile.nunique()),n_blocks=int(primary.block.nunique()),n_transition_years=int(primary.year.nunique()),
        species_counts={str(k):int(v) for k,v in primary.species.value_counts().items()},
        pairs_by_block={str(k):int(v) for k,v in primary.groupby("block").size().items()},alternate_n=len(alternate))
    return primary,alternate,receipt
def weights(d,mode):
    w=1./d.groupby(["tile","year"]).species.transform("size").to_numpy(float)
    if mode=="block_equal":
        z=pd.Series(w,index=d.index);w=w/z.groupby(d.block).transform("sum").to_numpy(float)
    return w/w.mean()
def matrices(train,test,num,mode):
    # Treatment-coded species/year indicators based on training levels only;
    # new transition years are represented by baseline rather than estimating
    # an intercept from held-out responses. LOBO uses known years if available.
    w=weights(train,mode)
    a=[np.ones(len(train))];b=[np.ones(len(test))];names=["intercept"];scale={}
    for k in ("species","year"):
        lev=sorted(train[k].unique())
        for v in lev[1:]:
            a.append((train[k]==v).to_numpy(float));b.append((test[k]==v).to_numpy(float));names.append(str(k)+":"+str(v))
    for k in num:
        x=train[k].to_numpy(float);y=test[k].to_numpy(float)
        mu=float(np.average(x,weights=w));sd=float(np.sqrt(np.average((x-mu)**2,weights=w)))
        if sd<1e-12:return None,None,None,None,None
        a.append((x-mu)/sd);b.append((y-mu)/sd);names.append(k);scale[k]=sd
    return np.column_stack(a),np.column_stack(b),names,scale,w
def coef(d,num,mode):
    a,_,names,sd,w=matrices(d,d,num,mode)
    if a is None:return dict(status="NO_FEATURE_VARIATION")
    x=a*np.sqrt(w)[:,None];y=d.delta_settlement.to_numpy(float)*np.sqrt(w)
    beta,_,rank,s=np.linalg.lstsq(x,y,rcond=None)
    if rank!=a.shape[1]:return dict(status="RANK_HOLD",rank=int(rank),n_coef=a.shape[1])
    return dict(status="EXPLORATORY",rank=int(rank),n=len(d),condition=float(s[0]/s[-1]),
        slopes={k:float(beta[names.index(k)]/sd[k]) for k in num})
def cv(d,specs,mode):
    blocks=sorted(d.block.unique());preds=[];folds=[];fit_checks=[]
    for block in blocks:
        tr=d[d.block!=block].copy();te=d[d.block==block].copy()
        if len(tr)<15 or len(te)==0:continue
        row=dict(block=block,n_train=len(tr),n_test=len(te),unseen_year_pairs=int((~te.year.isin(tr.year)).sum()))
        pp={}
        for lab,num in specs.items():
            a,b,names,sd,w=matrices(tr,te,num,mode)
            if a is None:
                fit_checks.append(dict(block=block,model=lab,status="NO_FEATURE_VARIATION"));continue
            # Fixed ridge on training-standardized numeric features and
            # indicator coefficients, with unpenalized intercept.
            x=a*np.sqrt(w)[:,None];y=tr.delta_settlement.to_numpy(float)*np.sqrt(w)
            reg=np.eye(a.shape[1]);reg[0,0]=0
            beta=np.linalg.solve(x.T@x+reg,x.T@y)
            pp[lab]=b@beta
        if set(pp)!=set(specs):
            row["status"]="HOLD";folds.append(row);continue
        y=te.delta_settlement.to_numpy(float);wt=weights(te,"tile_equal")
        row["mae"]={k:float(np.average(np.abs(v-y),weights=wt)) for k,v in pp.items()}
        folds.append(row)
        for i,(_,r) in enumerate(te.iterrows()):
            preds.append(dict(tile=int(r.tile),year=int(r.year),block=block,species=r.species,**{k:abs(float(v[i]-y[i])) for k,v in pp.items()}))
    if len(preds)!=len(d):return dict(status="CV_SUPPORT_HOLD",folds=folds,fit_checks=fit_checks)
    p=pd.DataFrame(preds);w=weights(p,mode)
    mae={k:float(np.average(p[k],weights=w)) for k in specs}
    gains={a+"_"+b:{"mae_reduction":mae[a]-mae[b],"blocks_improved":sum(f["mae"][a]>f["mae"][b] for f in folds),"blocks":len(folds)} for a,b in zip(specs,list(specs)[1:])}
    return dict(status="INTERNAL_BLOCK_STRESS_TEST",mae=mae,incremental=gains,folds=folds,fit_checks=fit_checks)
def analyze(d,mode,compound):
    specs={"M0":[],"M1":BASE,"M2":BASE+["signed_thetao"],"M3":BASE+["signed_thetao",compound]}
    if d.block.nunique()<5 or d.tile.nunique()<5 or d.year.nunique()<4:
        return dict(status="SUPPORT_HOLD",n=len(d),blocks=int(d.block.nunique()))
    fits={}
    for lab,nums in specs.items():
        fit=coef(d,nums,mode)
        if fit["status"]=="EXPLORATORY":
            leave=[coef(d[d.block!=b],nums,mode) for b in sorted(d.block.unique())]
            for k in nums:
                a=[x["slopes"][k] for x in leave if x["status"]=="EXPLORATORY"]
                fit.setdefault("leave_block_out",{})[k]=dict(defined=len(a),same_sign=int(sum(np.sign(x)==np.sign(fit["slopes"][k]) for x in a)),min=float(min(a)) if a else None,max=float(max(a)) if a else None)
        fits[lab]=fit
    return dict(status="EXPLORATORY_ONLY",n=len(d),blocks=int(d.block.nunique()),weight=mode,compound=compound,fits=fits,cv=cv(d,specs,mode))
def main(frame,physical,out):
    out.mkdir(exist_ok=True,parents=True)
    d,alt,receipt=panel(frame,physical)
    print("SETTLEMENT_PAIR_SUPPORT",json.dumps(receipt),flush=True)
    result=dict(status="PROVISIONAL_ENCODING_EXPLORATORY",support=receipt,primary={},sensitivity={},
      limits="Source-label/year differences, not confirmed camera identity or absolute dates. Calendar origin unresolved; published autumn timing supports plausible antecedence only. Six adjacent Peninsula/Scotia blocks; overlapping climate domains, no continental or future validation. No direct observed salinity or causal/fitness inference.")
    if d.block.nunique()<5:
        result["status"]="SUPPORT_HOLD"
    else:
        result["primary"]=analyze(d,"tile_equal","scale_1.0_compound_unmatched300")
        for lab,mode,compound,sub in [("block_equal","block_equal","scale_1.0_compound_unmatched300",d),("half","tile_equal","scale_0.5_compound_unmatched300",d),("double","tile_equal","scale_2.0_compound_unmatched300",d),("author_model_subset","tile_equal","scale_1.0_compound_unmatched300",alt)]:
            result["sensitivity"][lab]=analyze(sub,mode,compound)
    # No individual dates, source labels, exact coordinates or pair-level
    # outcomes exported. Keep model results and support summaries only.
    (out/"result.json").write_text(json.dumps(result,indent=2,allow_nan=False))
    print("SETTLEMENT_PAIRED_RESPONSE",json.dumps(result,allow_nan=False,separators=(",",":")),flush=True)
if __name__=="__main__":main(*map(Path,sys.argv[1:4]))
