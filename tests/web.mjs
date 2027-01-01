import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { exchange } from "../docs/assets/shiki.mjs";

const binary = readFileSync("docs/samples/current.ibw").toString("base64");
const text = readFileSync("docs/samples/current.itx", "utf8");
assert.equal(exchange(binary, true), text);
assert.equal(exchange(text, false), binary);
assert.match(exchange("broken", false), /^!/);
assert.match(exchange("AA==", true), /^!/);

import { catalog } from "../docs/assets/catalog.mjs";
import { preview } from "../docs/assets/shiki.mjs";
const f = new File([readFileSync("docs/samples/lab.pxp")], "lab.pxp");
const records = await catalog(f);
assert.deepEqual(
  records.map((r) => r.path),
  ["Measurements / transient", "Measurements / field", "Measurements / volume"],
);
for (const [i, r] of records.entries()) {
  const s = preview(Buffer.from(await r.blob.arrayBuffer()).toString("base64"), "utf-8");
  assert.equal(s.split("\n")[4], ["256", "48,40", "48,40,6"][i]);
}
await assert.rejects(catalog(new File([new Uint8Array([1])], "bad.pxp")));

import { notebook } from "../docs/assets/shiki.mjs";
for (const name of ["guide.ihf", "compiled.ihf", "log.ifn"]) {
  const raw = readFileSync("docs/samples/" + name).toString("base64");
  const lines = notebook(raw, "mac_roman", -1, "").split("\n");
  assert.equal(lines[0], "2");
  if (name === "log.ifn") {
    const edit = notebook(raw, "mac_roman", 1, "Reading: 25\r");
    assert.equal(notebook(edit, "mac_roman", 1, "Reading: 12\r"), raw);
    assert.doesNotMatch(notebook(raw, "mac_roman", 1, "x"), /^!/);
  } else {
    assert.equal(
      Buffer.from(lines[4].split(" ")[1], "base64").toString(),
      "測定データを読み書きします。\r",
    );
  }
}

import { simulate } from "../docs/assets/shiki.mjs";
import { parseSnapshot } from "../docs/assets/lab-engine.mjs";
const program = readFileSync("docs/samples/bench.ipf", "utf8");
const execute = (cmd) => parseSnapshot(simulate(program, "ipf", "Demo", cmd, true));
const initial = execute("");
const after = execute('Boost("boost")');
assert.equal(after.waves.length, 2);
assert.deepEqual(
  after.windows.map((win) => win.id),
  ["Response", "Readings", "Controls"],
);
assert.equal(after.windows[2].controls[0].proc, "Boost");
assert.equal(after.variables.find((v) => v.name === "gain").value, "3");
for (let i = 0; i < 201; i++) {
  const x = i * 0.005;
  assert.ok(
    Math.abs(initial.waves[0].values[i] - 2 * Math.sin(2 * Math.PI * 3 * x) * Math.exp(-2 * x)) <
      1e-12,
  );
  assert.ok(Math.abs(after.waves[0].values[i] - 1.5 * initial.waves[0].values[i]) < 1e-12);
}
const sess = readFileSync("docs/samples/session.pxp").toString("base64");
const restored = parseSnapshot(simulate(sess, "pxp", "", "", true));
assert.deepEqual(
  restored.windows.map((w) => w.type),
  ["Layout", "Table", "Graph"],
);
assert.equal(restored.windows[0].objects.length, 2);
assert.equal(restored.windows[2].traces.length, 2);
assert.deepEqual(restored.warnings, []);
assert.throws(() => execute('Execute "Print 1"'));
const bookfile = readFileSync("docs/samples/compiled.ihf").toString("base64");
const changed = notebook(bookfile, "mac_roman", 1, "Longer line 測定\nA second paragraph\r");
assert.doesNotMatch(changed, /^!/);
assert.equal(Buffer.from(changed, "base64").readUInt32LE(534), 0);
const rows = notebook(changed, "mac_roman", -1, "").split("\n");
assert.equal(rows.length, 10);
assert.equal(Buffer.from(rows[4].split(" ")[1], "base64").toString(), "A second paragraph\r");
console.log("Macro, GUI model and variable-length editing OK");
