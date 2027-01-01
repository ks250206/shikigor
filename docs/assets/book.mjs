const el=id=>document.getElementById(id);
let file,rows=[],worker,timer,url,seq=0;
function show(){
  const q=el("query").value.toLowerCase();
  const target=el("reading");
  target.replaceChildren();
  let shown=0;
  rows.forEach(({style,text,runs},i)=>{
    const heading=/^(topic|subtopic|function|operation)/i.test(style)||text.startsWith("•");
    if((el("heads").checked&&!heading)||!text.toLowerCase().includes(q))return;
    shown++;
    if(shown>500)return;
    const item=document.createElement("button");
    item.className=heading?"topic":"paragraph";
    item.textContent=text.trimEnd()||"↵";
    item.title="#"+i+" · "+(style||"Normal")+" · "+runs+" runs";
    item.onclick=()=>{
      el("para").value=i;
      el("replace").value=text.replace(/\r$/,"");
      el("update").disabled=false;
      el("replace").focus();
    };
    target.append(item);
  });
  el("count").textContent=shown+" 件"+(shown>500?"（先頭 500 件を表示）":"");
}
async function process(index=-1){
  const request=++seq;
  clearTimeout(timer);
  worker?.terminate();
  URL.revokeObjectURL(url);
  el("exportBook").hidden=true;
  el("update").disabled=true;
  if(index<0){
    rows=[];show();
    el("para").value=el("replace").value="";
  }
  function fail(msg){
    if(request!==seq)return;
    clearTimeout(timer);worker?.terminate();
    el("feedback").textContent="処理できませんでした。"+msg;
    el("update").disabled=!rows.length;
  }
  try{
    el("feedback").textContent="読み込み中…";
    if(file.size>2**21)throw Error("上限は 2 MiB です。");
    const buffer=await file.arrayBuffer();
    if(request!==seq)return;
    worker=new Worker(new URL("./book-worker.mjs",import.meta.url),{type:"module"});
    worker.onerror=e=>fail(e.message);
    worker.onmessage=({data})=>{
      if(request!==seq)return;
      clearTimeout(timer);worker.terminate();
      if(data.error)return fail(data.error);
      if(data.edit){
        url=URL.createObjectURL(new Blob([data.edit]));
        const link=el("exportBook");
        link.href=url;link.download="edited-"+file.name;link.hidden=false;
        el("feedback").textContent="編集したコピーを保存できます。";
        el("update").disabled=false;
      }else{
        rows=data.rows;
        el("feedback").textContent=[file.name,"v"+data.version,data.encoding,rows.length+" 段落"].join(" · ");
        show();
      }
    };
    timer=setTimeout(()=>fail("時間制限を超えました。"),30000);
    const value=index<0?"":el("replace").value+(rows[index].text.endsWith("\r")?"\r":"");
    worker.postMessage({buffer,index,value,legacy:el("legacy").value},[buffer]);
  }catch(e){fail(e.message);}
}
el("bookfile").onchange=e=>{
  if(e.target.files[0]){file=e.target.files[0];process();}
};
el("legacy").onchange=()=>file&&process();
el("query").oninput=el("heads").onchange=show;
el("update").onclick=()=>process(Number(el("para").value));
const demo=await fetch("../samples/guide.ihf");
if(!file&&demo.ok){file=new File([await demo.arrayBuffer()],"guide.ihf");process();}
