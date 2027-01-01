import {notebook} from "./shiki.mjs";
const decode = value => new TextDecoder().decode(Uint8Array.from(atob(value), c=>c.charCodeAt(0)));
onmessage = ({data:{buffer,legacy,index,value}})=>{
  try {
    const a=new Uint8Array(buffer);
    let s="";
    for(let i=0;i<a.length;i+=8192) s+=String.fromCharCode(...a.subarray(i,i+8192));
    const result=notebook(btoa(s),legacy,index,value);
    if(result.startsWith("!")) throw Error(result.slice(1));
    if(index>=0){
      postMessage({edit:Uint8Array.from(atob(result),c=>c.charCodeAt(0))});
      return;
    }
    const [version,encoding,...lines]=result.split("\n");
    const rows=lines.map(line=>{
      const [style,text,runs]=line.split(" ");
      return {style:decode(style),text:decode(text),runs:Number(runs)};
    });
    postMessage({version,encoding,rows});
  } catch(e){postMessage({error:e.message});}
};
