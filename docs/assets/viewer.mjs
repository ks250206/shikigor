import {catalog} from "./catalog.mjs";

const $ = id => document.getElementById(id);
const canvas=$("chart"), ctx=canvas.getContext("2d");
const status = s => $("vstatus").textContent=s;
const fmt = x => Number.isFinite(x)?String(Number(x.toPrecision(5))):"—";
let file, wave, worker, timer, link, generation=0;

function cancel(){
  clearTimeout(timer);
  worker?.terminate();
  if(link) URL.revokeObjectURL(link);
  $("panel").hidden=true;
  wave=null;
}
function select(entry,button){
  cancel();
  for(const el of $("vlist").children) el.setAttribute("aria-pressed",String(el===button));
  const {blob,path}=entry;
  $("panel").hidden=false;
  $("vname").textContent=path;
  $("summary").textContent="";
  for(const el of [$("chart"),$("value"),$("preview").parentElement,$("mode").parentElement]) el.hidden=true;
  link=URL.createObjectURL(blob);
  $("raw").href=link;
  if(blob.size>524288) return status("プレビュー上限を超えました。IBW を抽出できます。");
  status("解析中…");
  worker=new Worker(new URL("./preview-worker.mjs",import.meta.url),{type:"module"});
  timer=setTimeout(()=>{worker.terminate();status("時間制限を超えました。");},20000);
  worker.onerror=()=>{clearTimeout(timer);status("変換モジュールを読み込めません。");};
  worker.onmessage=({data})=>{
    clearTimeout(timer);
    worker.terminate();
    if(data.error) return status(data.error);
    wave=data;
    const {samples,dims,kind,unit,note}=data;
    status(file.name+" · "+$("vlist").children.length+" Waves");
    $("summary").textContent=dims.join(" × ")+"  ·  kind "+kind+"  ·  "+blob.size.toLocaleString()+" B  ·  "+unit;
    $("preview").textContent=note+"\n\n"+samples.slice(0,100).map((x,i)=>i+"\t"+x).join("\n");
    $("preview").parentElement.hidden=false;
    if(!kind || !samples.length) { $("preview").parentElement.open=true;return; }
    for(const [id,n] of [["layer",dims[2]],["chunk",dims[3]]]){
      $(id).parentElement.hidden=!n;
      $(id).max=(n||1)-1;
      $(id).value=0;
    }
    $("mode").parentElement.hidden=dims.length===1;
    $("mode").value="heat";
    canvas.hidden=false;
    $("value").hidden=false;
    draw();
  };
  worker.postMessage({blob,encoding:$("encoding").value});
}

async function open(f){
  const id=++generation;
  cancel();
  file=f;
  $("vlist").replaceChildren();
  status("索引を作成中…");
  try{
    const entries=await catalog(f,$("encoding").value);
    if(id!==generation) return;
    for(const e of entries){
      const btn=document.createElement("button");
      btn.textContent=e.path;
      btn.onclick=()=>select(e,btn);
      $("vlist").append(btn);
    }
    $("vlist").firstChild.click();
  } catch(e){if(id===generation)status(e.message);}
}

function draw(){
  if(!wave || canvas.hidden) return;
  const {samples,dims:[nx,ny=1,nz=1],origin,step,axis,unit}=wave;
  const z=+$("layer").value, c=+$("chunk").value;
  const start=nx*ny*(z+c*nz);
  const a=samples.slice(start,start+nx*ny).map(Number);
  $("ln").textContent=z;
  $("cn").textContent=c;
  const surface=ny>1 && $("mode").value==="surface";
  $("angle").parentElement.hidden=!surface;
  let min=Infinity,max=-Infinity;
  for(const v of a) if(Number.isFinite(v)){min=Math.min(v,min);max=Math.max(v,max);}
  const norm=v=>max===min?.5:(v-min)/(max-min);
  const color=v=>Number.isFinite(v)?"hsl("+(215-175*norm(v))+" 65% "+(24+42*norm(v))+"%)":"#ddd";
  $("value").textContent="最小 "+fmt(min)+"　最大 "+fmt(max)+" "+unit;
  ctx.clearRect(0,0,960,510);
  ctx.font="20px sans-serif";
  ctx.fillStyle="#214b52";
  ctx.lineWidth=1;
  if(ny===1){
    ctx.textAlign="right";
    for(let i=0;i<=4;i++){
      const y=40+i*100;
      ctx.fillText(fmt(max-(max-min)*i/4),111,y+6);
      ctx.fillStyle="#dce9eb";
      ctx.fillRect(128,y,782,1);
      ctx.fillStyle="#214b52";
    }
    ctx.textAlign="center";
    for(let i=0;i<=4;i++)ctx.fillText(fmt(origin+(nx-1)*step*i/4)+" "+axis,128+782*i/4,482);
    ctx.strokeStyle="#007d74";
    ctx.lineWidth=3;
    ctx.beginPath();
    let gap=true;
    a.forEach((v,i)=>{
      if(!Number.isFinite(v)){gap=true;return;}
      const x=128+782*i/Math.max(nx-1,1),y=440-400*norm(v);
      if(gap)ctx.moveTo(x,y);else ctx.lineTo(x,y);
      if(nx<80)ctx.fillRect(x-2,y-2,4,4);
      gap=false;
    });
    ctx.stroke();
  } else if(!surface){
    const dx=820/nx,dy=435/ny;
    for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){
      ctx.fillStyle=color(a[j*nx+i]);
      ctx.fillRect(34+i*dx,24+(ny-1-j)*dy,dx+.6,dy+.6);
    }
    for(let i=0;i<435;i++){
      ctx.fillStyle=color(max-(max-min)*i/435);
      ctx.fillRect(883,24+i,33,1);
    }
    ctx.fillStyle="#214b52";ctx.textAlign="left";
    ctx.fillText(fmt(origin)+" "+axis,34,489);
    ctx.textAlign="right";ctx.fillText(fmt(origin+(nx-1)*step)+" "+axis,854,489);
  } else {
    const angle=+$("angle").value*Math.PI/180,s=Math.sin(angle),t=Math.cos(angle);
    function point(i,j){
      const x=i/Math.max(1,nx-1)-.5,y=j/(ny-1)-.5,v=a[i+nx*j],d=x*s+y*t;
      return [480+595*(x*t-y*s),331+185*d-164*norm(v),d,v];
    }
    const faces=[];
    const dx=Math.ceil(nx/96),dy=Math.ceil(ny/96);
    for(let i=0;i<nx-1;i+=dx)for(let j=0;j<ny-1;j+=dy){
      const u=Math.min(i+dx,nx-1),v=Math.min(j+dy,ny-1);
      const face=[point(i,j),point(u,j),point(u,v),point(i,v)];
      if(face.every(p=>Number.isFinite(p[3])))faces.push(face);
    }
    faces.sort((a,b)=>a[0][2]-b[0][2]);
    ctx.strokeStyle="#06384155";
    for(const face of faces){
      ctx.fillStyle=color(face[0][3]);
      ctx.beginPath();
      for(const [x,y] of face)ctx.lineTo(x,y);
      ctx.closePath();ctx.fill();ctx.stroke();
    }
  }
}
async function example(){
  try{
    const r=await fetch(new URL("../samples/lab.pxp",import.meta.url));
    if(!r.ok)throw Error("サンプルを取得できません。");
    await open(new File([await r.blob()],"lab.pxp"));
  }catch(e){status(e.message);}
}
$("vfile").onchange=e=>{if(e.target.files.length)open(e.target.files[0]);};
$("encoding").onchange=()=>{if(file)open(file);};
$("demo").onclick=example;
for(const id of ["layer","chunk","mode","angle"])$(id).oninput=draw;
example();
