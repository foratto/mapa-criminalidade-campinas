// Caminho pelas ruas e registros perto dele. Usado pela página e por comparacao.cjs.
// Coordenadas em 1e-4 grau desde (-47.3, -23.1); x já multiplicado por KX para ficar em escala com y.
const Rota=(()=>{
const KX=Math.cos(22.9*Math.PI/180),MET=11.12,VEL=[90,70,45,40,35,22,22,15,5];   // MET = metros por unidade; VEL = km/h típicos por classe de via
const RAIO=100;   // metros em volta do caminho
function prepara(J){
  const n=J.nos.length/2,X=new Float64Array(n),Y=new Float64Array(n);let x=0,y=0;
  for(let i=0;i<n;i++){x+=J.nos[2*i];y+=J.nos[2*i+1];X[i]=x*.1*KX;Y[i]=y*.1}
  const viz=Array.from({length:n},()=>[]);
  const E=J.arestas.map((a,k)=>{const p=[[X[a[0]],Y[a[0]]]];let u=X[a[0]]/KX*10,v=Y[a[0]]*10;for(let i=4;i<a.length;i+=2){u+=a[i];v+=a[i+1];p.push([u*.1*KX,v*.1])}p.push([X[a[1]],Y[a[1]]]);
    let m=0;for(let i=1;i<p.length;i++)m+=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1])*MET;
    viz[a[0]].push(k);if(a[1]!=a[0])viz[a[1]].push(k);return{u:a[0],v:a[1],c:a[2]/3|0,mao:a[2]%3,nome:J.nomes[a[3]],p,m}});
  return{n,X,Y,E,viz}
}
const passa=(e,pe)=>pe?e.c>1:e.c<8;   // a pé: fora de rodovias; de carro: fora de calçadões
function perto(G,x,y,pe){let b=-1,bd=1e18;for(let i=0;i<G.n;i++){const d=(G.X[i]-x)**2+(G.Y[i]-y)**2;if(d<bd&&G.viz[i].some(k=>passa(G.E[k],pe))){bd=d;b=i}}return b}
function menor(G,a,b,pe){
  const D=new Float64Array(G.n).fill(Infinity),via=new Int32Array(G.n).fill(-1),H=[];
  const sobe=(c,v)=>{let i=H.length;H.push([c,v]);while(i){const p=i-1>>1;if(H[p][0]<=H[i][0])break;[H[p],H[i]]=[H[i],H[p]];i=p}};
  const tira=()=>{const t=H[0],l=H.pop();if(H.length){H[0]=l;let i=0;for(;;){let k=2*i+1;if(k>=H.length)break;if(k+1<H.length&&H[k+1][0]<H[k][0])k++;if(H[i][0]<=H[k][0])break;[H[k],H[i]]=[H[i],H[k]];i=k}}return t};
  D[a]=0;sobe(0,a);
  while(H.length){const[c,v]=tira();if(v==b)break;if(c>D[v])continue;
    for(const k of G.viz[v]){const e=G.E[k];if(!passa(e,pe))continue;const ida=e.u==v;if(!pe&&(ida?e.mao==2:e.mao==1)&&e.u!=e.v)continue;
      const w=ida?e.v:e.u,z=c+(pe?e.m:e.m/VEL[e.c]);if(z<D[w]){D[w]=z;via[w]=k;sobe(z,w)}}}
  if(D[b]==Infinity)return null;
  const tr=[];for(let v=b;v!=a;){const e=G.E[via[v]],ida=e.v==v;tr.push([e,ida]);v=ida?e.u:e.v}tr.reverse();
  const pts=[[G.X[a],G.Y[a],0]],nomes=[];let m=0;
  for(const[e,ida]of tr){const p=ida?e.p:[...e.p].reverse(),m0=m;for(let i=1;i<p.length;i++){m+=Math.hypot(p[i][0]-p[i-1][0],p[i][1]-p[i-1][1])*MET;pts.push([p[i][0],p[i][1],m])}
    const u=nomes[nomes.length-1];if(u&&u.nome==e.nome)u.fim=m;else nomes.push({nome:e.nome,ini:m0,fim:m})}
  return{pts,nomes,m}
}
// registros a até RAIO metros: devolve índices e a posição (em metros) ao longo do caminho
function registros(r,D,n){
  const T=RAIO/MET,g=new Map,S=[],ch=(a,b)=>a*1e5+b;let x0=1e9,x1=-1e9,y0=1e9,y1=-1e9;
  const poe=(x,y,m)=>{const k=ch(Math.floor(x/T),Math.floor(y/T));(g.get(k)||g.set(k,[]).get(k)).push(S.length);S.push([x,y,m]);x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)};
  poe(...r.pts[0]);for(let i=1;i<r.pts.length;i++){const[a,b,c]=r.pts[i-1],[d,e,f]=r.pts[i],q=Math.max(1,Math.ceil((f-c)/15));for(let j=1;j<=q;j++)poe(a+(d-a)*j/q,b+(e-b)*j/q,c+(f-c)*j/q)}
  const idx=[],pos=[];
  for(let i=0;i<n;i++){if(D.x[i]<0)continue;const x=D.x[i]*KX,y=D.y[i];if(x<x0-T||x>x1+T||y<y0-T||y>y1+T)continue;const a=Math.floor(x/T),b=Math.floor(y/T);let bd=T*T,m=-1;
    for(let p=a-1;p<=a+1;p++)for(let q=b-1;q<=b+1;q++)for(const s of g.get(ch(p,q))||[]){const d=(S[s][0]-x)**2+(S[s][1]-y)**2;if(d<=bd){bd=d;m=S[s][2]}}
    if(m>=0){idx.push(i);pos.push(m)}}
  return{idx,pos}
}
// ponto que representa cada bairro ou rua: o registro mais perto da mediana
function centros(col,D,n,total){
  const L=Array.from({length:total},()=>[]);for(let i=0;i<n;i++)if(D[col][i]>=0&&D.x[i]>=0)L[D[col][i]].push(i);
  const med=a=>a.sort((p,q)=>p-q)[a.length>>1];
  return L.map(l=>{if(l.length<3)return null;const x=med(l.map(i=>D.x[i]))*KX,y=med(l.map(i=>D.y[i]));let b,bd=1e18;for(const i of l){const d=(D.x[i]*KX-x)**2+(D.y[i]-y)**2;if(d<bd){bd=d;b=i}}return[D.x[b]*KX,D.y[b],l.length]})
}
return{KX,MET,RAIO,prepara,perto,menor,registros,centros}
})();
if(typeof module!='undefined')module.exports=Rota;
