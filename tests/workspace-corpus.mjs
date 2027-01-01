// Optional. Pass the path to an extracted Igor installation.
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { simulate } from "../docs/assets/shiki.mjs";
import { parseSnapshot, columns } from "../docs/assets/lab-engine.mjs";
const tally = { files: 0, failed: 0, diagnostics: 0, overLimit: 0, types: {} };
function scan(dir) {
  for (const file of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, file.name);
    if (file.isDirectory()) scan(path);
    if (!file.isFile() || !file.name.toLowerCase().endsWith(".pxp")) continue;
    if (statSync(path).size > 2097152) {
      tally.overLimit++;
      continue;
    }
    try {
      const model = parseSnapshot(
        simulate(readFileSync(path).toString("base64"), "pxp", "", "", false),
      );
      tally.files++;
      if (model.warnings.length) tally.diagnostics++;
      for (const w of model.windows.slice(0, 64)) {
        const count = (tally.types[w.type] ??= { total: 0, withElements: 0 });
        count.total++;
        if (
          w.traces.some(
            (t) => columns(model, t.y).length && (!t.x || columns(model, t.x).length),
          ) ||
          w.controls?.length ||
          w.drawings?.length ||
          w.notes?.length ||
          w.objects?.some((o) => model.windows.some((t) => t.id === o.target))
        )
          count.withElements++;
      }
    } catch (e) {
      tally.failed++;
      console.error(file.name, e.message.slice(0, 160));
    }
  }
}
scan(process.argv[2]);
console.log(JSON.stringify(tally));
if (!tally.files || tally.failed) process.exitCode = 1;
