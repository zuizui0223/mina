"""Count and rank strictly post-2023 nest changes using the frozen modern references."""
from pathlib import Path
import numpy as np
import pandas as pd
from validate import evaluate


def main():
    root=Path(__file__).resolve().parents[1]; out=root/'analysis'
    ground=pd.read_csv(root/'counts/unique_ground_site_seasons.csv')
    ground=ground.loc[ground.season.isin([2024,2025])]
    wide=ground.pivot(index=['block','tile','site_id'],columns='season',values='valid_nest_count').dropna().reset_index()
    wide['response']=np.log1p(wide[2025])-np.log1p(wide[2024])
    wide.to_csv(out/'strict_2024_2025_sites.csv', index=False)
    tiles=wide.groupby(['block','tile']).agg(n_sites=('site_id','count'),response=('response','mean'),roster=('site_id','|'.join)).reset_index()
    tiles['n_site_seasons']=tiles.n_sites*2; tiles['cohort']='strict_2024_to_2025'
    s=pd.read_csv(root/'climate/tile_scores.csv');inputs=[]
    for ref in ['modern_expanded','modern_antarctic']:
        parts=s.loc[s.reference==ref,['tile','block','score_joint','score_sic']]
        inputs.append((ref,{'score_joint':'SIC_SSS_SST','score_sic':'SIC'},parts))
    (summary,_,_),joins=evaluate(tiles,inputs)
    summary.to_csv(out/'strict_2024_2025_summary.csv',index=False)
    joins.to_csv(out/'strict_2024_2025_join.csv',index=False)
    print(summary[['reference','predictor','eligible_tiles','compared_tiles','informative_blocks','pairs','agree','balanced_concordance']].to_string(index=False))


if __name__=='__main__':main()
