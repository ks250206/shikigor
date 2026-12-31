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
