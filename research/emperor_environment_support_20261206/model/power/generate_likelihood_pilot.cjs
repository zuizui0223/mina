// Blinded fixed-design full-likelihood synthetic generator. Node 18+; no packages.
// Run: node model/power/generate_likelihood_pilot.cjs /path/to/output
// All inputs are response-blind; never reads source workbooks or empirical fits.
const fs=require('node:fs'),path=require('node:path');
function generate(d,csv){
 if(d.status!=="DESIGN_READY_RESPONSES_UNOPENED"||d.manifest.biological_response_magnitudes_read_by_script!==false||d.site_ids.length!==27||d.transition_years.length!==9)throw Error("unexpected blind design");
 const lines=csv.trim().split(/\r?\n/),cols=lines.shift().split(",");
 const schedule=lines.map(l=>Object.fromEntries(l.split(",").map((v,i)=>[cols[i],v]))).filter(r=>r.retained_source_exact.toLowerCase()==="true"&&d.site_ids.includes(r.site_id)).map(r=>{const year=Number(r.year),date=Date.UTC(year,Number(r.month)-1,Number(r.day)),dos=(date-Date.UTC(year,0,1))/86400000+1-289;if(!Number.isInteger(dos)||dos< -45||dos>45||!d.years.includes(year))throw Error("invalid retained observation date");return {source:r.source,site:d.site_ids.indexOf(r.site_id)+1,year:d.years.indexOf(year)+1,dos,row:+r.source_excel_row}});
 if(schedule.filter(r=>r.source==="aerial").length!==111||schedule.filter(r=>r.source==="satellite").length!==272)throw Error("unexpected observation counts");
 function rng(seed){let a=seed>>>0;return ()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return ((t^t>>>14)>>>0)/4294967296}}
 const qrand=rng(20261207);const quality=schedule.filter(r=>r.source==="satellite").map(()=>1+Math.floor(qrand()*3));
 const base={process_sd:.20,aerial_sd:.20,quality_cv:[.10,.15,.20],quality_slope:[.9,1,1.1],occupancy_probability:1,initial_mean:5000,initial_log_sd:.35,mean_growth:0,site_growth_sd:.04,year_sd:.10,dos_slope:-.003,ice_beta:[.04,-.02,.04]};
 const plans=[
 {id:"null",seed:20261210,temperature:0,salinity:0},
 {id:"temperature_pos",seed:20261211,temperature:.10,salinity:0},
 {id:"temperature_neg",seed:20261212,temperature:-.10,salinity:0},
 {id:"salinity_pos",seed:20261213,temperature:0,salinity:.10},
 {id:"salinity_neg",seed:20261214,temperature:0,salinity:-.10},
 {id:"joint",seed:20261215,temperature:.20,salinity:-.20},
 {id:"stress",seed:20261216,temperature:.20,salinity:-.20,process_sd:.35,aerial_sd:.35,quality_cv:[.35,.50,.70],occupancy_probability:.98}
 ];
 const outputs=[];
 for(const plan of plans){
 const p={...base,...plan},U=rng(p.seed),norm=()=>Math.sqrt(-2*Math.log(Math.max(U(),Number.MIN_VALUE)))*Math.cos(2*Math.PI*U());
 function poisson(lambda){if(lambda===0)return 0;if(!Number.isFinite(lambda)||lambda<0||lambda>1e7)throw Error("unsupported simulated Poisson rate");const n=Math.max(1,Math.ceil(lambda/20)),L=Math.exp(-lambda/n);let total=0;for(let k=0;k<n;k++){let prod=1,c=0;do{c++;prod*=U()}while(prod>L);total+=c-1}return total}
 const beta=[...p.ice_beta,p.temperature,p.salinity],yr=d.transition_years.map(()=>norm()*p.year_sd),ym=yr.reduce((a,b)=>a+b,0)/yr.length;const ys=yr.map(x=>x-ym);
 const logs=d.site_ids.map((_,s)=>{const r=p.mean_growth+p.site_growth_sd*norm(),v=[Math.log(p.initial_mean)+p.initial_log_sd*norm()];for(let t=0;t<9;t++)v.push(v[t]+r+ys[t]+beta.reduce((a,b,k)=>a+b*d.environment[s][t][k],0)+p.process_sd*norm());return v});
 const occ=logs.map(row=>row.map(()=>+(U()<p.occupancy_probability)));
 const observations={aerial:{adult_count:[],site:[],year:[],day_of_season:[]},satellite:{area_m2:[],site:[],year:[],day_of_season:[],image_quality:[]}};
 let qidx=0;
 for(const r of schedule){const s=r.site-1,t=r.year-1,N=Math.exp(logs[s][t])*occ[s][t],season=Math.exp(p.dos_slope*r.dos),o=observations[r.source];o.site.push(r.site);o.year.push(r.year);o.day_of_season.push(r.dos);if(r.source==="aerial"){const lambda=N*season*Math.exp(p.aerial_sd*norm()-.5*p.aerial_sd**2);o.adult_count.push(poisson(lambda))}else if(r.source==="satellite"){const q=quality[qidx++];const mu=N*season*p.quality_slope[q-1];o.image_quality.push(q);o.area_m2.push(mu+(mu*p.quality_cv[q-1]+.00001)*norm())}else throw Error("unknown source")}
 const neg=observations.satellite.area_m2.filter(x=>x<0).length;
 const summary={id:p.id,seed:p.seed,true_beta:beta,assumed_parameters:p,negative_satellite_areas:neg,zero_aerial_counts:observations.aerial.adult_count.filter(x=>x===0).length,unoccupied_latent_years:occ.flat().filter(x=>x===0).length,n_aerial:111,n_satellite:272,quality_counts:[1,2,3].map(q=>quality.filter(x=>x===q).length),runner_input_status:neg?"HOLD_NEGATIVE_NORMAL_AREA":"READY_FOR_UNCHANGED_JAGS_RUNNER"};
 const data={...d,status:neg?"SYNTHETIC_INPUT_SUPPORT_HOLD":"SYNTHETIC_INPUTS_READY",observations,manifest:{...d.manifest,biological_response_magnitudes_read_by_script:false,synthetic:true,simulation:summary,satellite_quality_source:"hypothetical fixed seeded allocation; observed quality unavailable in response-blind CSV",note:"Retained dates/type/site/year are exact; simulated values not re-filtered. Untruncated Normal area draws may be negative, in which case frozen nonnegative runner contract rejects whole replicate; no clipping/resampling."}};
 outputs.push({summary,data});
 }
 return outputs;
}
const root=path.resolve(__dirname,'../..');
const out=path.resolve(process.argv[2]||'synthetic_likelihood_pilot');
fs.mkdirSync(out,{recursive:true});
const design=JSON.parse(fs.readFileSync(path.join(root,'model/design/design.json'),'utf8'));
const audit=fs.readFileSync(path.join(root,'observation_support/record_inclusion_audit.csv'),'utf8');
const runs=generate(design,audit);
for(const r of runs)fs.writeFileSync(path.join(out,r.summary.id+'.json'),JSON.stringify(r.data,null,2)+'\n',{flag:'wx'});
fs.writeFileSync(path.join(out,'generation_receipt.json'),JSON.stringify({status:'SYNTHETIC_GENERATION_COMPLETE_NOT_FITTED',response_values_read:false,replicates:runs.map(r=>r.summary)},null,2)+'\n',{flag:'wx'});
