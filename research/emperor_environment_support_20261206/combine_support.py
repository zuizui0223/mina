"""Join physical coverage and observation-year metadata, without responses."""
import json
from pathlib import Path
import pandas as pd

HERE=Path(__file__).resolve().parent
p=pd.read_csv(HERE/'colony_coverage.csv')
o=pd.read_csv(HERE/'observation_support/colony_observation_support.csv')
assert not p.duplicated(['site_id','radius_km','first_year']).any()
assert o.site_id.is_unique
joint=p.merge(o[['site_id','n_observed_years','n_consecutive_observed_year_pairs','meets_8_observed_years']],
              on='site_id',how='left',validate='many_to_one')
assert len(joint)==300 and joint.n_observed_years.notna().all()
joint['passes_joint_support']=joint.passes_physical_screen & joint.meets_8_observed_years.eq(1)
joint.to_csv(HERE/'joint_colony_support.csv',index=False)
regions=joint.groupby(['first_year','radius_km','ice_reg'],as_index=False).agg(
    colonies=('site_id','size'),physical_pass=('passes_physical_screen','sum'),
    observed_years_pass=('meets_8_observed_years','sum'),joint_pass=('passes_joint_support','sum'))
regions.to_csv(HERE/'joint_region_support.csv',index=False)
summary=[]
for (first_year,radius),group in joint.groupby(['first_year','radius_km']):
    good=group[group.passes_joint_support]
    summary.append(dict(first_year=int(first_year),radius_km=int(radius),n_colonies=50,
                        physical_pass=int(group.passes_physical_screen.sum()),observed_years_pass=35,
                        joint_pass=len(good),regions=good.ice_reg.nunique(),
                        adjacent_observed_year_pairs=int(good.n_consecutive_observed_year_pairs.sum())))
primary=joint[(joint.first_year==2009)&(joint.radius_km==100)]
good=primary[primary.passes_joint_support]
result=dict(status='SPATIAL_AND_OBSERVATION_SUPPORT_PASS' if good.ice_reg.nunique()>=5 else 'NO_GO',
            primary_radius_km=100,primary_biological_years=[2009,2018],n_joint_colonies=len(good),
            represented_regions=good.ice_reg.nunique(),adjacent_observed_year_pairs=int(good.n_consecutive_observed_year_pairs.sum()),
            eligible_site_ids=good.site_id.tolist(),summary=summary,
            biological_effects_fitted=False,
            limits=['This passes the support screen, not a statistical, substrate or causal hypothesis.',
                    'No change in a latent annual abundance index is treated as error-free.',
                    'Regions are predefined spatial validation blocks, not verified independent populations.',
                    'Annual fast-ice features and observation-error propagation remain separate prerequisites.'])
(HERE/'joint_support_summary.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
