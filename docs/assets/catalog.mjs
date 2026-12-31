// Read only record headers and names. Wave payloads stay in the original Blob.
export async function catalog(file, encoding="utf-8") {
  if (!file.size) throw Error("Empty file");
  if (/\.ibw$/i.test(file.name)) return [{path:file.name, blob:file}];
  const decoder = new TextDecoder(encoding);
  const entries = [], stack = [];
  let p = 0, le, count = 0;
  while (p < file.size) {
    if (++count > 50000) throw Error("Record limit (50000)");
    const header = new DataView(await file.slice(p,p+8).arrayBuffer());
    if (header.byteLength < 8) throw Error("Short record header");
    if (!p) {
      le = header.getUint8(0)%128 !== 0;
      if (header.getUint32(4,le) > file.size-8) le = !le;
    }
    const tag = header.getUint16(0,le), size = header.getInt32(4,le);
    p += 8;
    if (size < 0 || size > file.size-p) throw Error("Invalid record length");
    const blob = file.slice(p,p+size);
    if (tag===9 || tag===101) {
      if (size>4096 || stack.length>128) throw Error("Invalid folder");
      const raw = await blob.arrayBuffer();
      if (tag===101 && new DataView(raw).getUint32(0,le)!==size-4) throw Error("Invalid folder length");
      stack.push(decoder.decode(raw.slice(tag===9?0:4)).split("\0")[0]);
    }
    if (tag===10 && stack.pop()===undefined) throw Error("Unexpected folder end");
    if (tag===3) {
      const raw = await blob.slice(0,124).arrayBuffer();
      const v = new DataView(raw), little = v.getUint8(0)!==0;
      const version = v.getUint16(0,little);
      const start = ({1:14,2:22,3:26,5:92,7:92})[version];
      let name = start ? decoder.decode(raw.slice(start,start+(version<5?20:32))).split("\0")[0] : "?";
      if (version===7) {
        let offset=64;
        for(let i=4;i<56;i+=4) offset+=v.getUint32(i,little);
        const length=v.getUint32(56,little);
        if(length && length<=255 && offset+length<=size) name=decoder.decode(await blob.slice(offset,offset+length).arrayBuffer());
      }
      entries.push({path:[...stack,name].join(" / "),blob});
    }
    p += size;
  }
  if(stack.length) throw Error("Unclosed folder");
  if(!entries.length) throw Error("No active waves");
  return entries;
}
