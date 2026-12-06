// Metadata-only Gaussian design sensitivity; Node.js, no packages.
// Run: node model/power/design_sensitivity.cjs from the research/emperor_environment_support_20261206 directory.
const fs=require('node:fs'), path=require('node:path');
function calculate(d,csv){
 const T=d.transition_years.length,S=d.site_ids.length;
 if(d.status!=="DESIGN_READY_RESPONSES_UNOPENED"||S!==27||T!==9||d.manifest.biological_response_magnitudes_read_by_script!==false)throw Error("unexpected design lock");
 const lines=csv.trim().split(/\r?\n/),h=lines.shift().split(","),ix=k=>h.indexOf(k);
 if(["source","site_id","year","retained_source_exact"].some(k=>ix(k)<0))throw Error("metadata schema");
 const counts=d.site_ids.map(()=>Array.from({length:T+1},()=>[0,0]));
 for(const line of lines){const a=line.split(",");if(a[ix("retained_source_exact")].toLowerCase()!=="true")continue;const s=d.site_ids.indexOf(a[ix("site_id")]),t=d.years.indexOf(+a[ix("year")]);if(s<0||t<0)continue;const m=["aerial","satellite"].indexOf(a[ix("source")]);if(m<0)throw Error("source");counts[s][t][m]++}
 const total=[0,0];let adj=0,intervals=0;
 for(const c of counts){for(const x of c){total[0]+=x[0];total[1]+=x[1]} const obs=c.map(x=>x[0]+x[1]>0);intervals+=obs.filter(Boolean).length-1;for(let t=0;t<T;t++)adj+=+(obs[t]&&obs[t+1]);}
 if(total[0]!==111||total[1]!==272||adj!==189)throw Error("metadata totals mismatch "+[...total,adj]);
 const zeros=(m,n)=>Array.from({length:m},()=>Array(n).fill(0));
 function inv(A){const n=A.length,B=A.map((r,i)=>r.concat(Array.from({length:n},(_,j)=>+(i===j))));for(let j=0;j<n;j++){let k=j;for(let i=j+1;i<n;i++)if(Math.abs(B[i][j])>Math.abs(B[k][j]))k=i;if(Math.abs(B[k][j])<1e-10)throw Error("rank deficient");[B[k],B[j]]=[B[j],B[k]];const v=B[j][j];B[j]=B[j].map(x=>x/v);for(let i=0;i<n;i++){if(i===j)continue;const f=B[i][j];for(let l=0;l<2*n;l++)B[i][l]-=f*B[j][l]}}return B.map(r=>r.slice(n))}
 function cdf(x){const a=Math.abs(x),t=1/(1+0.2316419*a),p=1-Math.exp(-a*a/2)/Math.sqrt(2*Math.PI)*(0.31938153*t-0.356563782*t**2+1.781477937*t**3-1.821255978*t**4+1.330274429*t**5);return x>=0?p:1-p}
 const power=(b,se)=>cdf(-1.959963984540054-b/se)+1-cdf(1.959963984540054-b/se);
 function fit(scenario,omit=null){const ids=d.site_ids.map((_,s)=>s).filter(s=>d.region_labels[s]!==omit),P=5+ids.length+T-1,G=zeros(P,P);for(let si=0;si<ids.length;si++){const s=ids[si],obs=[],v=[];for(let t=0;t<=T;t++){const [a,b]=counts[s][t];if(scenario.oracle||a+b){obs.push(t);v.push(scenario.oracle?0:1/(a/scenario.aerial_sd**2+b/scenario.satellite_sd**2));}}const m=obs.length-1,X=zeros(m,P),C=zeros(m,m);for(let i=0;i<m;i++){const lo=obs[i],hi=obs[i+1];X[i][5+si]=hi-lo;for(let t=lo;t<hi;t++){for(let p=0;p<5;p++)X[i][p]+=d.environment[s][t][p];if(t<T-1)X[i][5+ids.length+t]++}C[i][i]=(hi-lo)*scenario.process_sd**2+v[i]+v[i+1];if(i){C[i][i-1]=C[i-1][i]=-v[i];}}const W=inv(C),WX=zeros(m,P);for(let i=0;i<m;i++)for(let j=0;j<m;j++)for(let p=0;p<P;p++)WX[i][p]+=W[i][j]*X[j][p];for(let p=0;p<P;p++)for(let q=0;q<P;q++)for(let i=0;i<m;i++)G[p][q]+=X[i][p]*WX[i][q];}const V=inv(G);return [3,4].map(p=>{const se=Math.sqrt(V[p][p]);return {term:d.environmental_terms[p],se,mde80:2.801581*se,power:Object.fromEntries([0,.025,.05,.1,.2,.3].map(b=>[b,power(b,se)]))}})}
 const scenarios=[{name:"oracle_low",oracle:true,process_sd:.1},{name:"oracle_mid",oracle:true,process_sd:.2},{name:"oracle_high",oracle:true,process_sd:.35},{name:"low_noise",oracle:false,process_sd:.1,aerial_sd:.1,satellite_sd:.2},{name:"mid_noise",oracle:false,process_sd:.2,aerial_sd:.2,satellite_sd:.4},{name:"high_noise",oracle:false,process_sd:.35,aerial_sd:.35,satellite_sd:.7}];
 const regions=[...new Set(d.region_labels)].sort();
 return {status:"DESIGN_ONLY_GAUSSIAN_SENSITIVITY_NOT_JAGS_POWER",response_values_read:false,site_count:S,regions,source_record_counts:total,adjacent_observed_pairs:adj,observed_intervals_including_gaps:intervals,assumptions:"Known independent Gaussian process increments and annual log observation error, known calibration, independent records conditional on positive latent attendance, fixed colony growth and common-year effects. GLS differences between consecutive observed years include gaps; shared endpoints induce negative covariance. Two-sided marginal normal test at alpha=.05; signs symmetric. No JAGS priors, occupancy, quality categories, calibration uncertainty, regional residual dependence or posterior convergence modeled. Assumed noise scenarios, not estimated; not a formal upper bound or actual fitted-model power.",scenarios:scenarios.map(s=>({...s,full:fit(s),region_deletions:regions.map(r=>({omitted:r,terms:fit(s,r)}))}))}
}
const root=path.resolve(__dirname,'../..');
const d=JSON.parse(fs.readFileSync(path.join(root,'model/design/design.json'),'utf8'));
const csv=fs.readFileSync(path.join(root,'observation_support/record_inclusion_audit.csv'),'utf8');
console.log(JSON.stringify(calculate(d,csv),null,2));
