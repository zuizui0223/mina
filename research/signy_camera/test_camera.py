from analyse import analyse
d=[dict(MaxDepth=str(z),KrillCaught=c,BirdID=b,DiveOutcome='swarm') for z,c,b in [(39.99,'4','a'),(40,'0','a'),(42,'2','b'),(49.99,'NA','a'),(50,'1','b')]]
r=analyse(d,5)
a=r['primary']
assert (a['dives'],a['positive'],a['missing_counts'],a['fraction'])==(3,1,1,.5)
assert a['omit_one_range']==[0,1] and a['positive_units']==1
assert r['positive_event_depth_dive_rows'] is None
assert r['deeper']['dives']==r['shallower']['dives']==1
for row,e in zip(d,[20,30,32,40,42]):row['CaptureDepth']=str(e)
assert analyse(d,5)['positive_event_depth_dive_rows']==1
try:analyse(d)
except ValueError:pass
else:raise AssertionError
print('Synthetic tests passed. No observations used.')
