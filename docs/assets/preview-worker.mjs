import {preview} from "./shiki.mjs";

self.onmessage = async ({data:{blob,encoding}}) => {
  try {
    let raw="";
    for (const b of new Uint8Array(await blob.arrayBuffer())) raw+=String.fromCharCode(b);
    const s=preview(btoa(raw),encoding);
    if(s.startsWith("!")) throw Error(s.slice(1));
    const [name,unit,note,kind,shape,origin,step,axis,data]=s.split("\n");
    const decode=x=>new TextDecoder().decode(Uint8Array.from(atob(x),c=>c.charCodeAt(0)));
    const dims=shape.split(",").map(Number);
    const samples=dims[0] ? data.split(",") : [];
    self.postMessage({name:decode(name),unit:decode(unit),note:decode(note),kind:+kind,dims,
      origin:+origin,step:+step,axis:decode(axis),samples:+kind===0?samples.map(decode):samples});
  } catch (e) {self.postMessage({error:e.message});}
};
