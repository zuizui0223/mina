// Run: node synchrony.mjs annual_ocean.csv annual_polynya.csv matched_rosters.csv matched_support.csv observed_counts_used.csv
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
function run(oceanText,polyText,rosterText,supportText,countText){
 function csv(s){let all=[],row=[],v="",q=false;for(let i=0;i<s.length;i++){let c=s[i];if(q){if(c==='"'&&s[i+1]==='"'){v+='"';i++;}else if(c==='"')q=false;else v+=c;}else if(c==='"'&&!v)q=true;else if(c===','){row.push(v);v="";}else if(c==='\n'){row.push(v.replace(/\r$/,''));all.push(row);row=[];v='';}else v+=c;}if(v||row.length){row.push(v.replace(/\r$/,''));all.push(row)}let h=all.shift();return all.filter(x=>x.some(Boolean)).map(x=>{if(x.length!==h.length)throw Error('CSV fields');return Object.fromEntries(h.map((k,i)=>[k,x[i]]))});}
 const [ocean,poly,roster,support,counts]=[oceanText,polyText,rosterText,supportText,countText].map(csv);
 const sum=x=>x.reduce((a,b)=>a+b,0),mean=x=>sum(x)/x.length,assert=(ok,s)=>{if(!ok)throw Error(s)},eq=(x,y,s)=>assert(Math.abs(x-y)<1e-8*(1+Math.abs(x)+Math.abs(y)),s),num=x=>{assert(x!==undefined&&x!==""&&Number.isFinite(+x),"nonfinite");return +x},seq=(a,b)=>Array.from({length:b-a+1},(_,i)=>a+i),full=seq(1993,2020),short=[...seq(2004,2010),...seq(2013,2020)],median=x=>{let a=[...x].sort((a,b)=>a-b),i=Math.floor(a.length/2);return a.length%2?a[i]:(a[i-1]+a[i])/2};
 assert(ocean.length===720&&poly.length===450&&roster.length===35&&support.length===53,"source rows");
 function index(rows,k){const m=new Map;for(const r of rows){let key=k(r);assert(!m.has(key),"duplicate "+key);m.set(key,r)}return m}
 const oi=index(ocean,r=>`${r.site_id}/${r.year}`),pi=index(poly,r=>`${r.site_id}/${r.year}/${r.radius}`),ci=index(counts,r=>`${r.site_id}/${r.season}`);
 let checks=0;
 function weight(rows,k){let n=rows.map(r=>num(r[k]));assert(n.every(x=>x>=0)&&sum(n)>0,"weights");return n.map(x=>x/sum(n))}
 function series(rows,years,v,rad){return rows.map(r=>years.map(y=>num((v==="polynya_pp"?pi.get(`${r.site_id}/${y}/${rad}`):oi.get(`${r.site_id}/${y}`))?.[v])))}
 function residual(x,y,detrend){let m=mean(x),t=y.map(z=>z-mean(y)),b=detrend?sum(x.map((v,i)=>(v-m)*t[i]))/sum(t.map(v=>v*v)):0;let e=x.map((v,i)=>v-m-b*t[i]);eq(sum(e),0,"center");if(detrend)eq(sum(e.map((v,i)=>v*t[i])),0,"detrend");return e}
 function calc(rows,years,v,rad,detrend){
  const xx=series(rows,years,v,rad).map(x=>residual(x,years,detrend)),n=years.length,C=xx.map(x=>xx.map(y=>sum(x.map((z,i)=>z*y[i]))/(n-1))),s=C.map((x,i)=>Math.sqrt(Math.max(0,x[i]))),reg=rows.map(r=>r.source_region);
  function metrics(p){
   let agg=years.map((_,k)=>sum(p.map((w,i)=>w*xx[i][k]))),V=sum(agg.map(x=>x*x))/(n-1),A=sum(p.map((w,i)=>w*s[i])),diag=0,within=0,between=0,pairden=0;
   for(let i=0;i<p.length;i++)for(let j=0;j<p.length;j++){let c=p[i]*p[j]*C[i][j];if(i===j)diag+=c;else {pairden+=p[i]*p[j]*s[i]*s[j];if(reg[i]===reg[j])within+=c;else between+=c}}
   eq(V,diag+within+between,"covariance identity");eq(A*A,diag+pairden,"correlation denominator");assert(V>=0&&V<=A*A+1e-8,"phi bounds");let phi=A>0?V/(A*A):null,cor=pairden>1e-14?(within+between)/pairden:null;
   if(cor!==null){assert(Math.abs(cor)<=1+1e-8,"r bounds");eq(V,diag+cor*pairden,"r identity")}
   checks++;return {sd:Math.sqrt(V),mean_site_sd:A,phi,cross_r:cor,var:V,diagonal:diag,within_region_offdiag:within,between_region_offdiag:between,N_eff:1/sum(p.map(x=>x*x)),regional_N_eff:1/sum([...new Set(reg)].map(r=>sum(p.filter((_,i)=>reg[i]===r))**2))}
  }
  const early=metrics(weight(rows,"n0")),late=metrics(weight(rows,"n1")),delta={};
  for(const k of Object.keys(early))delta[k]=early[k]===null||late[k]===null?null:late[k]-early[k];
  const a=early.mean_site_sd,b=late.mean_site_sd,u=Math.sqrt(early.phi),w=Math.sqrt(late.phi),sd_components={site_variability:(b-a)*(u+w)/2,synchrony:(w-u)*(a+b)/2};eq(delta.sd,sd_components.site_variability+sd_components.synchrony,"SD decomposition");return {early,late,delta,sd_components}
 }
 const panels=[],coverage=[];
 for(const [name,comparison,radius,src,expected] of [["long_parent23","long","0",support,23],["long_complete17","long","0",roster,17],["short_parent15","polynya","100",support,15],["short_complete9","polynya","100",roster,9]]){
  const rows=src.filter(r=>r.comparison===comparison&&r.radius===radius&&r.eligible_counts==="True"),windows=comparison==="long"?[[1993,2000],[2011,2020]]:[[2004,2010],[2013,2020]];assert(rows.length===expected&&new Set(rows.map(r=>r.site_id)).size===expected,"roster");
  for(const r of rows)for(let i=0;i<2;i++){let [lo,hi]=windows[i],years=seq(lo,hi).filter(y=>ci.has(`${r.site_id}/${y}`)),c=years.map(y=>ci.get(`${r.site_id}/${y}`));assert(c.length===+r[`n_years${i}`]&&years.join(";")===r[`years${i}`]&&new Set(c.map(x=>x.original_survey_method)).size===1,"count years");eq(median(c.map(x=>num(x.observed_nest_count))),num(r[`n${i}`]),"median")}
  const cy=full.filter(y=>rows.every(r=>ci.has(`${r.site_id}/${y}`))),pairs=cy.filter(y=>cy.includes(y+1));coverage.push({cohort:name,n:rows.length,complete_years:cy,adjacent_start_years:pairs,per_year:full.map(y=>[y,rows.filter(r=>ci.has(`${r.site_id}/${y}`)).length])});
  let fields=[["sic_pp",0]];if(name.includes("complete"))fields.push(["salinity",0],["sst_C",0]);if(comparison==="polynya")fields.push(["polynya_pp",25],["polynya_pp",100]);
  for(const [v,rad] of fields){
   const arows=rad?src.filter(r=>r.comparison===comparison&&+r.radius===rad&&r.eligible_counts==="True"):rows;assert(arows.length===rows.length&&arows.map(r=>r.site_id).sort().join(",")===rows.map(r=>r.site_id).sort().join(","),"radius roster");
   for(const r of arows)for(let i=0;i<2;i++){let [lo,hi]=windows[i];eq(mean(series([r],seq(lo,hi),v,rad)[0]),num(r[`${v}${i}`]),"archive mean")}
   const ys=rad?short:full,blocks=rad?[seq(2004,2010),seq(2013,2020)]:[seq(1993,2006),seq(2007,2020)];
   const main=calc(rows,ys,v,rad,true),center=calc(rows,ys,v,rad,false),split=blocks.map(y=>({years:y,stats:calc(rows,y,v,rad,true)})),shortmatch=comparison==="polynya"&&!rad?calc(rows,short,v,rad,true):null;
   let omreg={},omyear={};for(const r of new Set(rows.map(r=>r.source_region))){let keep=rows.filter(t=>t.source_region!==r);if(keep.length>=2&&sum(keep.map(x=>+x.n0))>0&&sum(keep.map(x=>+x.n1))>0)omreg[r]=calc(keep,ys,v,rad,true).delta}
   for(const y of ys)omyear[y]=calc(rows,ys.filter(x=>x!==y),v,rad,true).delta;
   const sensitivity={};for(const k of ["sd","mean_site_sd","phi","cross_r"]){const rr=Object.values(omreg).map(x=>x[k]).filter(x=>x!==null),yy=Object.values(omyear).map(x=>x[k]).filter(x=>x!==null);sensitivity[k]={region_range:rr.length?[Math.min(...rr),Math.max(...rr)]:null,region_same_sign:rr.length>0&&rr.length===Object.keys(omreg).length&&rr.every(x=>Math.sign(x)===Math.sign(main.delta[k])),year_range:yy.length?[Math.min(...yy),Math.max(...yy)]:null,year_same_sign:yy.length>0&&yy.length===Object.keys(omyear).length&&yy.every(x=>Math.sign(x)===Math.sign(main.delta[k])),both_blocks_same_sign:split.every(x=>Math.sign(x.stats.delta[k])===Math.sign(main.delta[k]))}}
   panels.push({cohort:name,n:expected,variable:v,radius:rad,years:ys,primary:main,center_only:center,blocks:split,short_ocean_same_years:shortmatch,sensitivity,omit_region_deltas:omreg,omit_year_deltas:omyear});
  }
 }
 assert(panels.length===12,"12 distinct fields");return {status:"EXECUTED_FIXED_ALLOCATION_OBSERVED_EXPOSURE_SYNCHRONY",checks,census_coverage:coverage,panels,limitations:"Observed source-derived annual fields, fixed earlier/recent median nest weights, not realized individual climate or annual population weights. Descriptive sample variance with T-1 denominator even after detrending. No p-values, no demographic mechanism or independent replication."};
}
const pins=[["annual_ocean.csv","aab9beb4f57a79ad30b516b22593a78fc89efb7f"],["annual_polynya.csv","1331cfebb1da9a8ac1de7e197785e75fc2c5672a"],["matched_rosters.csv","bc1a1401d9130bd30bfeae13cc8c6225491cc275"],["matched_support.csv","da2b63a6d290d5f786badbcd0fbc0931f41ad52a"],["observed_counts_used.csv","204e5f4e30cc675f9f0bd8ba424a6f01f9db5ee6"]];
const args=pins.map(([name,sha],i)=>{const b=readFileSync(process.argv[i+2]);if(createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex')!==sha)throw Error('blob mismatch '+name);return b.toString('utf8')});
console.log(JSON.stringify(run(...args),null,2));
