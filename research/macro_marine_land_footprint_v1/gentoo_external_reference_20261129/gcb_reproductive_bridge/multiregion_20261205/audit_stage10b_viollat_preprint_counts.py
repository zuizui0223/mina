"""Reproduce the preprint-linked source count QC; never export count magnitudes.
Input: original Data/count_adelie.csv at commit 8f173a94e5c7bcc898d937ebe28d864452da3464.
The equivalent source audit was executed through the GitHub connector on 2026-12-06.
"""
import csv, hashlib, io, json, re, sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
PIN = "39cf32d6d743233024ba8f9857e5bb5bf56981d8"
def audit(raw):
    # Git object hash (not the plain SHA1 of the CSV).
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == PIN
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), delimiter=";")
    assert rows.fieldnames == ["Year","Nrb_breeder","Chicks"]
    missing = {"","na","nan","null","n/a","-","."}
    def number(s):
        if s is None or s.strip().lower() in missing: return None
        try:
            x=Decimal(s.strip().replace(",","."))
            return x if x.is_finite() else None
        except InvalidOperation:
            return None
    records=[]
    for r in rows:
        assert None not in r
        m=re.fullmatch(r"((?:19|20)\d{2})/((?:19|20)\d{2})",r["Year"].strip())
        assert m and int(m[2])==int(m[1])+1
        y=int(m[1]); a=number(r["Nrb_breeder"]); b=number(r["Chicks"])
        p=r["Nrb_breeder"].strip().lower() not in missing
        c=r["Chicks"].strip().lower() not in missing
        flags=[]
        if a is None or b is None: flags.append("missing_or_nonfinite")
        if a is not None and a<=0: flags.append("denominator_nonpositive")
        if b is not None and b<0: flags.append("numerator_negative")
        if a is not None and a>0 and b is not None and b>2*a: flags.append("numerator_exceeds_two_per_pair")
        records.append(dict(year=y,pair_field_present=p,chick_field_present=c,flags=flags))
    ys=[r["year"] for r in records]
    assert ys==list(range(1988,2019))
    window=[r for r in records if 2005<=r["year"]<=2018]
    good=[r["year"] for r in window if not r["flags"]]
    f=("missing_or_nonfinite","denominator_nonpositive","numerator_negative","numerator_exceeds_two_per_pair")
    return dict(source_blob=PIN,source_rows=len(records),unique_years=len(set(ys)),first_year=min(ys),last_year=max(ys),window_rows=len(window),paired_fields_present=sum(r["pair_field_present"] and r["chick_field_present"] for r in window),numeric_qc_pass=len(good),qc_failures={k:sum(k in r["flags"] for r in window) for k in f},supported_years=good,adjacent_contrasts=[y for y in good if y-1 in good],target_year_presence=[dict(year=r["year"],pair_field_present=r["pair_field_present"],chick_field_present=r["chick_field_present"],numeric_qc_pass=not r["flags"]) for r in window if r["year"] in (2013,2016)],raw_count_magnitudes_exported=False,models_fitted=False)
if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1]).read_bytes()),indent=2))
