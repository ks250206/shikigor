import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {exchange} from "../docs/assets/shiki.mjs";

const binary = readFileSync("docs/samples/current.ibw").toString("base64");
const text = readFileSync("docs/samples/current.itx", "utf8");
assert.equal(exchange(binary, true), text);
assert.equal(exchange(text, false), binary);
assert.match(exchange("broken", false), /^!/);
assert.match(exchange("AA==", true), /^!/);

import {catalog} from "../docs/assets/catalog.mjs";
import {preview} from "../docs/assets/shiki.mjs";
const f = new File([readFileSync("docs/samples/lab.pxp")],"lab.pxp");
const records = await catalog(f);
assert.deepEqual(records.map(r=>r.path),["Measurements / transient","Measurements / field","Measurements / volume"]);
for(const [i,r] of records.entries()){
  const s=preview(Buffer.from(await r.blob.arrayBuffer()).toString("base64"),"utf-8");
  assert.equal(s.split("\n")[4],["256","48,40","48,40,6"][i]);
}
await assert.rejects(catalog(new File([new Uint8Array([1])],"bad.pxp")));

import {notebook} from "../docs/assets/shiki.mjs";
for(const name of ["guide.ihf","compiled.ihf","log.ifn"]){
  const raw=readFileSync("docs/samples/"+name).toString("base64");
  const lines=notebook(raw,"mac_roman",-1,"").split("\n");
  assert.equal(lines[0],"2");
  if(name==="log.ifn"){
    const edit=notebook(raw,"mac_roman",1,"Reading: 25\r");
    assert.equal(notebook(edit,"mac_roman",1,"Reading: 12\r"),raw);
    assert.match(notebook(raw,"mac_roman",1,"x"),/^!/);
  }else{
    assert.equal(Buffer.from(lines[4].split(" ")[1],"base64").toString(),"測定データを読み書きします。\r");
  }
}
