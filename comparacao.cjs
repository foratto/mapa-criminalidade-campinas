// Sorteia trajetos de carro entre bairros e guarda km e registros por dia/hora: a régua do "comum em Campinas".
// Uso: node comparacao.cjs   (depois de etl.py junta e malha.py) -> site/comparacao.json
const fs=require('fs'),R=require('./site/rota.js'),J=f=>JSON.parse(fs.readFileSync('site/'+f));
const M=J('meta.json'),G=R.prepara(J('malha.json')),L=fs.readFileSync('site/ocorrencias.csv','utf8').trim().split('\n'),c=L[0].trim().split(','),n=L.length-1,D={};
c.forEach(k=>D[k]=new Int32Array(n).fill(-1));for(let i=0;i<n;i++)L[i+1].split(',').forEach((v,j)=>{if(v.trim()!=='')D[c[j]][i]=+v});
const ult=((M.meses-1)/12|0)*12;let s=20261222;const al=()=>{s=(s*1103515245+12345)%2147483648;return s/2147483648};
const C=R.centros('bairro',D,n,M.bairros.length).filter(p=>p&&p[2]>=50),out=[];let t=Date.now(),falhas=0;
while(out.length<300){const a=C[al()*C.length|0],b=C[al()*C.length|0];if(a==b||out.length%2&&Math.hypot(a[0]-b[0],a[1]-b[1])*R.MET>4000)continue;   // metade são trajetos curtos, de até 4 km em linha reta
  const r=R.menor(G,R.perto(G,a[0],a[1]),R.perto(G,b[0],b[1]));if(!r||r.m<800){falhas++;continue}
  const h=new Array(336).fill(0);for(const i of R.registros(r,D,n).idx)if(D.hora[i]>=0&&D.dia_semana[i]>=0){const k=D.dia_semana[i]*24+D.hora[i];h[k]++;if(D.mes[i]>=ult)h[168+k]++}   // 168 de todo o período e 168 só do ano mais recente
  out.push([+(r.m/1000).toFixed(2),...h])}
fs.writeFileSync('site/comparacao.json',JSON.stringify(out));
const km=out.map(o=>o[0]).sort((a,b)=>a-b),d=out.map(o=>o.slice(1,169).reduce((a,b)=>a+b)/o[0]).sort((a,b)=>a-b);
console.log({bairros:C.length,falhas,ms:Date.now()-t,km:[km[0],km[150],km[299]],porKm:[0,50,100,150,200,250,299].map(i=>Math.round(d[i])),kb:fs.statSync('site/comparacao.json').size>>10});
