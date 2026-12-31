import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {exchange} from "../docs/assets/shiki.mjs";

const binary = readFileSync("docs/samples/current.ibw").toString("base64");
const text = readFileSync("docs/samples/current.itx", "utf8");
assert.equal(exchange(binary, true), text);
assert.equal(exchange(text, false), binary);
assert.match(exchange("broken", false), /^!/);
assert.match(exchange("AA==", true), /^!/);
