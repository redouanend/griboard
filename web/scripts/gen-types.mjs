// Generate src/lib/scenario/types.ts from the scenario JSON Schema written by api/.
import { readFile, writeFile } from "node:fs/promises";

import { compile } from "json-schema-to-typescript";

const SCHEMA = new URL("../../api/app/scenario/scenario.schema.json", import.meta.url);
const OUT = new URL("../src/lib/scenario/types.ts", import.meta.url);

// json-schema-to-typescript only knows draft-07 tuples: rewrite 2020-12 `prefixItems`.
function draft7Tuples(node) {
  if (Array.isArray(node)) return node.map(draft7Tuples);
  if (node === null || typeof node !== "object") return node;
  const out = {};
  for (const [key, value] of Object.entries(node)) {
    if (key === "prefixItems") {
      out.items = draft7Tuples(value);
      out.additionalItems = false;
    } else {
      out[key] = draft7Tuples(value);
    }
  }
  return out;
}

const schema = draft7Tuples(JSON.parse(await readFile(SCHEMA, "utf8")));
const ts = await compile(schema, "Scenario", {
  bannerComment:
    "/* Generated from api/app/scenario/scenario.schema.json by `npm run gen:types`. Do not edit. */",
  additionalProperties: false,
  unreachableDefinitions: true,
  maxItems: -1,
  style: { singleQuote: false, printWidth: 100 },
});
await writeFile(OUT, ts.replace(/\r\n/g, "\n"));
console.log(`wrote ${OUT.pathname}`);
