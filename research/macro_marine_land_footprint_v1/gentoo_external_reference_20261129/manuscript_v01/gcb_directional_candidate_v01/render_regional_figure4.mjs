// Node.js renderer. Input: figure4_regional_source.csv (aggregate fractions rounded to 8 decimal places).
// Usage: node render_regional_figure4.mjs figure4_regional_source.csv Figure4_regional.svg
import { readFileSync, writeFileSync } from 'node:fs';
function render(csv) {
 const [header,...body]=csv.trim().split(/\r?\n/);const keys=header.split(",");const rows=body.map(x=>Object.fromEntries(x.split(",").map((v,i)=>[keys[i],i<4?v:Number(v)])));
 const fail=m=>{throw Error(m)};
 if(rows.length!==9)fail("9 rows required");
 for(const r of rows){const sum=r.joint+r.sic_no_ts+r.separate+r.ts_no_sic+r.neither;if(Math.abs(sum-1)>5e-8||Math.abs(r.sic-r.joint-r.sic_no_ts-r.separate)>5e-8||Math.abs(r.ts-r.joint-r.ts_no_sic-r.separate)>5e-8)fail("partition mismatch "+r.region);}
 const colors={sic:"#4575a6",ts:"#bd7629",joint:"#176b63",sic_no_ts:"#a7c9e5",separate:"#d9b56d",ts_no_sic:"#bd7629",neither:"#dededb"}, out=[];
 const emit=s=>out.push(s);
 const t=(x,y,s,o={})=>emit(`<text x="${x}" y="${y}" font-size="${o.size||15}" font-weight="${o.bold?700:400}" fill="${o.fill||"#20272b"}" text-anchor="${o.anchor||"start"}">${s.replace(/&/g,"&amp;").replace(/</g,"&lt;")}</text>`);
 const line=(x,y,x2,y2,o={})=>emit(`<line x1="${x}" y1="${y}" x2="${x2}" y2="${y2}" stroke="${o.color||"#d8dcdf"}" stroke-width="${o.width||1}"${o.dash?' stroke-dasharray="5 4"':""}/>`);
 const rect=(x,y,w,h,c)=>emit(`<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c}"/>`);
 const mark=(x,y,k)=>{if(k==="sic")emit(`<circle cx="${x}" cy="${y}" r="5.5" fill="${colors[k]}"/>`);else if(k==="ts")rect(x-5,y-5,10,10,colors[k]);else emit(`<path d="M ${x} ${y-7} L ${x+7} ${y} L ${x} ${y+7} L ${x-7} ${y} Z" fill="${colors[k]}"/>`);};
 const fixed=v=>Number(v.toFixed(3));const X=(v,x,w)=>fixed(x+w*v);
 const pct=v=>(v*100).toFixed(1)+"%";
 const grid=(x,w,top,bottom)=>{for(let i=0;i<=4;i++){const xx=X(i/4,x,w);line(xx,top,xx,bottom);t(xx,bottom+22,String(i*25),{size:12,anchor:"middle"});}line(x,bottom,x+w,bottom,{color:"#727b80"});};
 const labels={AP:"Antarctic Peninsula",Ross:"Ross Sea",Terre_Adelie:"Terre Adélie",AmBel:"Amundsen–Bellingshausen",Prydz:"Prydz Bay"};
 emit('<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="770" viewBox="0 0 1180 770" font-family="Arial, Helvetica, sans-serif" role="img" aria-label="Regional and distance-dependent marine climate analogue availability">');
 rect(0,0,1180,770,"#ffffff");
 t(30,36,"Sea-ice analogues and joint marine climate persistence",{size:24,bold:true});
 t(30,63,"2081–2100 · 27 CMIP6 models · standard matching scale",{size:14,fill:"#56616a"});
 [["sic","Sea ice only",35],["ts","Temperature + salinity",235],["joint","All three",512]].forEach(([k,label,x])=>{mark(x+7,92,k);t(x+20,97,label,{size:14});});
 t(30,140,"a   Regional context",{size:19,bold:true});t(30,163,"SSP5-8.5 · 1,000 km · all eligible coastal anchors",{size:13,fill:"#56616a"});
 t(625,140,"b   Ross Sea breeding-recorded anchors",{size:19,bold:true});t(625,163,"14 anchors · three spatial blocks · both pathways",{size:13,fill:"#56616a"});
 const xa=236,wa=339,xb=805,wb=335,top=182,bot=409;grid(xa,wa,top,bot);grid(xb,wb,top,bot);
 const a=rows.filter(r=>r.panel==="a"),b=rows.filter(r=>r.panel==="b");
 a.forEach((r,i)=>{const y=207+i*43;t(xa-12,y-2,labels[r.region],{size:r.region==="AmBel"?12:14,anchor:"end",bold:r.region==="Ross"});t(xa-12,y+13,`n = ${r.n_tiles}`,{size:11,anchor:"end",fill:"#65717a"});line(X(r.joint,xa,wa),y,X(r.sic,xa,wa),y,{color:"#bac4cb",width:2});["sic","ts","joint"].forEach(k=>mark(X(r[k],xa,wa),y+(k==="ts"?-8:k==="joint"?5:0),k));});
 b.forEach((r,i)=>{const y=211+i*52;t(xb-12,y-2,r.scenario==="ssp245"?"SSP2-4.5":"SSP5-8.5",{size:14,anchor:"end",bold:r.scenario==="ssp585"});t(xb-12,y+13,`${r.radius_km===1000?"1,000":100} km`,{size:12,anchor:"end",fill:"#65717a"});line(X(r.joint,xb,wb),y,X(r.sic,xb,wb),y,{color:"#bac4cb",width:2});["sic","ts","joint"].forEach(k=>mark(X(r[k],xb,wb),y+(k==="ts"?-8:k==="joint"?5:0),k));t(X(r.joint,xb,wb)+8,y+21,pct(r.joint),{size:12,fill:colors.joint});});
 t(xa+wa/2,455,"Reference vectors matched (%)",{size:14,anchor:"middle"});t(xb+wb/2,455,"Reference vectors matched (%)",{size:14,anchor:"middle"});
 t(30,488,"c   Why sea-ice and joint matching differ",{size:19,bold:true});t(30,510,"Ross Sea breeding-recorded anchors · SSP5-8.5",{size:13,fill:"#56616a"});
 const cats=[["joint","Joint match"],["sic_no_ts","Ice match, no T–S match"],["separate","Separate matches only"],["ts_no_sic","T–S match, no ice match"],["neither","Neither subset matches"]];
 const lx=[32,195,435,680,930];cats.forEach(([k,l],i)=>{rect(lx[i],532,13,13,colors[k]);t(lx[i]+20,543,l,{size:12});});
 const xc=142,wc=998;const br=b.filter(r=>r.scenario==="ssp585");grid(xc,wc,563,691);
 br.forEach((r,i)=>{const y=572+i*58;t(xc-14,y+22,`${r.radius_km===1000?"1,000":100} km`,{size:14,anchor:"end"});let at=0;for(const [k] of cats){const start=X(at,xc,wc),end=X(at+r[k],xc,wc);rect(start,y,end-start,32,colors[k]);if(r[k]>=.055)t((start+end)/2,y+21,pct(r[k]),{size:13,anchor:"middle",bold:true,fill:k==="joint"?"#ffffff":"#20272b"});at+=r[k];}const si=X(r.sic,xc,wc);line(si,y-4,si,y+36,{color:"#273746",width:2,dash:true});});
 t(xc+wc/2,735,"Share of all historical reference vectors (%)",{size:14,anchor:"middle"});
 t(30,758,"Dashed marks: SIC-only availability. Dronning Maud Land and Weddell have no eligible anchors in the fixed boxes.",{size:12,fill:"#56616a"});
 emit("</svg>");return out.join("\n")+"\n";
}
writeFileSync(process.argv[3], render(readFileSync(process.argv[2], 'utf8')));
