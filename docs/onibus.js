// Sugestão de linha de ônibus: direto ou com uma troca. Usa onibus.json (EMDEC, por onibus.py) e as coordenadas de rota.js.
const Bus=(()=>{
const MET=11.12,VP=70,DESVIO=1.3,VB=300,TROCA=6;   // andar 70 m/min com 30% de desvio; ônibus 18 km/h; minutos de incômodo por troca
const LONGE=1100,LT=250;   // metros em linha reta: até o ponto; entre pontos numa troca
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1])*MET,anda=m=>m*DESVIO/VP;
function prepara(J){
  const P=J.pontos.map(p=>[p[0]/10,p[1]/10,p[2]]);
  const R=J.rotas.map(r=>{const g=[];let x=0,y=0,m=0;for(let i=0;i<r.g.length;i+=2){x+=r.g[i];y+=r.g[i+1];const q=[x/10,y/10];if(i)m+=dist(g[g.length-1],q);g.push([q[0],q[1],m])}
    const S=[];for(let i=0;i<r.p.length;i+=3)S.push({p:r.p[i],v:r.p[i+1],m:g[r.p[i+1]][2],so:r.p[i+2]});   // so = só desembarque
    return{l:r.l,n:r.n,s:r.s,g,S,h:r.h.map(d=>[...d].map(c=>c.charCodeAt(0)-48))}});
  const T=LT/MET,G=new Map,ch=(a,b)=>a*1e5+b;P.forEach((p,i)=>{const k=ch(Math.floor(p[0]/T),Math.floor(p[1]/T));(G.get(k)||G.set(k,[]).get(k)).push(i)});
  const viz=P.map((p,i)=>{const o=[],a=Math.floor(p[0]/T),b=Math.floor(p[1]/T);for(let x=a-1;x<=a+1;x++)for(let y=b-1;y<=b+1;y++)for(const j of G.get(ch(x,y))||[]){const d=dist(p,P[j]);if(d<=LT)o.push([j,j==i?0:anda(d)])}return o});
  return{P,R,viz,data:J.data,linhas:J.linhas}
}
// espera média: metade do intervalo entre partidas na hora pedida e na seguinte; sem partida, a linha não serve
const espera=(r,dia,h)=>{const n=r.h[dia][h]+r.h[dia][(h+1)%24];return r.h[dia][h]||n>1?Math.min(30,60/n):Infinity};
function busca(B,a,b,dia,h){
  const N=B.P.length,A=new Float64Array(N).fill(Infinity),Z=new Float64Array(N).fill(Infinity);
  for(let i=0;i<N;i++){let d=dist(B.P[i],a);if(d<=LONGE)A[i]=anda(d);d=dist(B.P[i],b);if(d<=LONGE)Z[i]=anda(d)}
  const w=B.R.map(r=>espera(r,dia,h)),um=new Float64Array(N).fill(Infinity),de=new Array(N).fill(null),O=[];
  B.R.forEach((r,k)=>{if(w[k]==Infinity)return;let c=Infinity,e=-1,bo=null,mc=Infinity;
    r.S.forEach((s,j)=>{if(e>=0){const t=c+s.m/VB;if(t<um[s.p]){um[s.p]=t;de[s.p]=[k,e,j]}if(Z[s.p]<Infinity&&t+Z[s.p]<mc){mc=t+Z[s.p];bo=[k,e,j]}}
      if(!s.so&&A[s.p]+w[k]-s.m/VB<c){c=A[s.p]+w[k]-s.m/VB;e=j}});
    if(bo)O.push({t:mc,v:[bo]})});
  B.R.forEach((r,k)=>{if(w[k]==Infinity)return;let c=Infinity,e=null,bo=null,mc=Infinity;
    r.S.forEach((s,j)=>{if(e&&Z[s.p]<Infinity){const t=c+s.m/VB+Z[s.p];if(t<mc){mc=t;bo=[...e,j]}}
      if(!s.so)for(const[q,d]of B.viz[s.p]){if(!de[q]||B.R[de[q][0]].l==r.l)continue;const t=um[q]+d+w[k]+TROCA-s.m/VB;if(t<c){c=t;e=[de[q],j]}}});
    if(bo)O.push({t:mc,v:[bo[0],[k,bo[1],bo[2]]]})});
  O.sort((p,q)=>p.t-q.t);const sai=[],ja=new Set;   // até 3 opções com linhas diferentes; quem repete a primeira linha só entra se for direto
  for(const o of O){const pc=x=>x.v.map(([k,i,j])=>B.R[k].S[i].p+'-'+B.R[k].S[j].p).join(),irm=o.v.length==1&&sai.find(x=>pc(x)==pc(o));if(irm){const l=B.R[o.v[0][0]].l;if(l!=B.R[irm.v[0][0]].l&&!irm.tb.includes(l)&&irm.tb.length<6)irm.tb.push(l);continue}   // outra linha que serve nos mesmos pontos
    const L=o.v.map(v=>B.R[v[0]].l),k=L.join('>');if(ja.has(k)||sai.length&&(o.t>sai[0].t*1.6+5||L.length>1&&sai.some(s=>s.v.some(v=>B.R[v[0]].l==L[0]))))continue;ja.add(k);if(sai.length<3)sai.push({...o,tb:[]})}
  return sai.map(o=>({min:o.t-(o.v.length-1)*TROCA,tb:o.tb,v:o.v.map(([k,i,j])=>{const r=B.R[k];return{l:r.l,n:r.n,s:r.s,de:B.P[r.S[i].p],ate:B.P[r.S[j].p],par:j-i,esp:w[k],part:r.h[dia][h],m:r.S[j].m-r.S[i].m,pts:r.g.slice(r.S[i].v,r.S[j].v+1)}})}))
}
return{prepara,busca,dist}
})();
if(typeof module!='undefined')module.exports=Bus;
