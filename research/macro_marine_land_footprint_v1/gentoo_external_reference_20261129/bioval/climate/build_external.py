"""Assemble dated, locally georeferenced breeding records from the frozen external replay."""
import argparse
from pathlib import Path
import pandas as pd


def build(source, output):
    observations = pd.read_csv(source/'sources/herman_positive_sites.csv')
    observations = observations.loc[(observations['year'] <= 2014) & (observations['count'] > 0)
        & observations['coordinate_provenance'].eq('published site coordinates')].copy()
    observations = observations.rename(columns={'latitude':'lat','longitude':'lon'})
    observations['region'] = observations['region'].replace({'Falkland Islands':'Falklands'})
    observations['evidence'] = observations['original_source'] + ' | Herman et al. sheet row ' + observations['source_row'].astype(str)
    observations['source'] = 'https://doi.org/' + observations['doi']
    climate_variables = ['wet_y','wet_x','siconc','sos','tos','joint_valid_months']
    climate = pd.read_csv(source/'global/reference_audit.csv')
    old = observations.merge(climate[['lat','lon',*climate_variables]], on=['lat','lon'], validate='many_to_one')
    assert len(old)==len(observations)==63
    sandwich = pd.read_csv(source/'global/ssi2011_audit.csv')
    evidence = pd.read_csv(source/'sources/ssi_2011_breeding_sites.csv')
    sandwich = sandwich.merge(evidence[['site','observed_reproduction','species_evidence']],on='site',validate='one_to_one')
    sandwich = sandwich.rename(columns={'observed_reproduction':'evidence','species_evidence':'source'})
    combined = pd.concat([old,sandwich],ignore_index=True)
    assert len(combined)==69 and combined.year.max()<=2014 and combined.joint_valid_months.eq(80).all()
    assert combined[['lat','lon']].drop_duplicates().shape[0] == 63
    columns = ['site_id','site','region','year','lat','lon',*climate_variables,'evidence','source']
    combined[columns].to_csv(output,index=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('.'))
    parser.add_argument('--output',type=Path,default=Path(__file__).with_name('external_pre2015.csv'))
    args=parser.parse_args()
    build(args.source,args.output)
