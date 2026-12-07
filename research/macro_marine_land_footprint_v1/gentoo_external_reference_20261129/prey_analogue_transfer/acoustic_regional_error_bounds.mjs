// Reproduce the deterministic sensitivity from the pinned published-table arithmetic.
// No biological fit or new source selection.
import {readFileSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
const p=process.argv[2]??new URL("./ACOUSTIC_REGIONAL_REALLOCATION_READBACK.json",import.meta.url);
const bytes=readFileSync(p);
const sha=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
if(sha!=="e3b7223970a2890033064dd5b43d9f0bdd13d7f1")throw Error("Unexpected source blob");
function analyze(v) {
  const rows=v.values, X=v.before,Y=v.after;
  if(rows.length!==7||rows.reduce((s,x)=>s+x.before,0)!==X||rows.reduce((s,x)=>s+x.after,0)!==Y)throw Error("source roster mismatch");
  const fraction=(g,l)=>g+l>0?2*Math.min(g,l)/(g+l):null;
  const t=rows.map(r=>({stratum:r.stratum,before:r.before,after:r.after,direction:Math.sign(r.after-r.before),critical_rel_error:Math.abs(r.after-r.before)/(r.after+r.before)}));
  function panel(e){
    const l=rows.map(r=>r.after-r.before-e*(r.after+r.before)),h=rows.map(r=>r.after-r.before+e*(r.after+r.before));
    const Gmin=l.reduce((a,z)=>a+Math.max(0,z),0),Gmax=h.reduce((a,z)=>a+Math.max(0,z),0),Lmin=h.reduce((a,z)=>a+Math.max(0,-z),0),Lmax=l.reduce((a,z)=>a+Math.max(0,-z),0);
    return {relative_error:e,robust_positive:l.filter(x=>x>0).length,robust_negative:h.filter(x=>x<0).length,total_delta_bounds:[Y-X-e*(X+Y),Y-X+e*(X+Y)],Gmin,Gmax,Lmin,Lmax,min_replacement_fraction:Math.min(fraction(Gmin,Lmax),fraction(Gmax,Lmin))};
  }
  let lo=0,hi=.999999;
  for(let i=0;i<80;i++){const m=(lo+hi)/2;if(panel(m).min_replacement_fraction>.5)lo=m;else hi=m}
  if(Math.abs(panel(0).min_replacement_fraction-v.replacement_fraction)>1e-12)throw Error("original C/BC mismatch");
  return {before:X,after:Y,total_sign_critical:Math.abs(Y-X)/(X+Y),both_direction_critical:Math.min(Math.max(...t.filter(x=>x.direction>0).map(x=>x.critical_rel_error)),Math.max(...t.filter(x=>x.direction<0).map(x=>x.critical_rel_error))),replacement_majority_critical:(lo+hi)/2,rows:t,scenarios:[0,.05,.1,.2,.3,.4,.5].map(panel)};
}
function calculate(d){
  const bound=v=>Math.abs(v.after-v.before)/(v.after+v.before);
  return {status:"DETERMINISTIC_ERROR_BOX_SENSITIVITY",source_blob:"e3b7223970a2890033064dd5b43d9f0bdd13d7f1",day:analyze(d.primary),all_hour:analyze(d.all_hour_sensitivity),all_four_island_labelled_total_sign_critical:{day:bound(d.all_four_island_labelled_strata.day_only),all_hour:bound(d.all_four_island_labelled_strata.all_hour)},assumption:"Each of fourteen published biomass point estimates can vary independently within its own symmetric relative-error interval [estimate*(1-e),estimate*(1+e)]. These are hypothetical deterministic bounds, not confidence intervals or calibrated observation error.",biological_effect_fitted:false};
}
const result=calculate(JSON.parse(bytes.toString("utf8")).area48);
const output=JSON.stringify(result,null,2)+"\n";
if(process.argv[3])writeFileSync(process.argv[3],output);else process.stdout.write(output);
