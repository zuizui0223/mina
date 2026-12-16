import pandas as pd
a=pd.read_csv('work/event_counts.csv')
assert len(a)==150 and a.dep.nunique()==150
assert (a.minutes50>=10).sum()==126
def calc(d):
 return pd.Series(dict(n=len(d),ten_min=(d.minutes50>=10).sum(),one=(d.deep300>=1).sum(),five=(d.deep300>=5).sum(),ten=(d.deep300>=10).sum(),twenty=(d.deep300>=20).sum(),tight=(d.deep120>=10).sum(),over51=(d.over51_300>=10).sum(),firstday=(d.first24_300>=10).sum(),hundred=(d.within100_300>=10).sum(),median=d.deep300.median()))
r=pd.DataFrame({k:calc(v) for k,v in [('all',a),('no_flags',a[a.flagged==0]),('omit2018',a[a.year!=2018]),*a.groupby('species'),*a.groupby('year')]}).T
print(r.to_string());print(a.cadence.value_counts());print(pd.crosstab(a.minutes50>=10,a.deep300>=10))
r.to_csv('work/event_summary.csv')
assert (a.deep300.ge(10)==a.separated50.ge(10)).all()
a.filter(regex='^separated').ge(10).groupby(a.species).sum().to_csv('work/table_B1_radii.csv')
