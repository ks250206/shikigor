import { readFileSync } from "node:fs";
import { simulate_with } from "./shiki.mjs";
import { parseSnapshot } from "./lab-engine.mjs";
try {
  const { input, format, entry, actions, inputs } = JSON.parse(readFileSync(0, "utf8"));
  process.stdout.write(
    JSON.stringify(parseSnapshot(simulate_with(input, format, entry, actions, inputs, -1))),
  );
} catch (e) {
  console.error(e.message);
  process.exitCode = 1;
}
