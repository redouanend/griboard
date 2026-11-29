// The hand-written example scenarios must type-check against the generated types.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import ts from "typescript";
import { describe, expect, it } from "vitest";

const TYPES = fileURLToPath(new URL("./types.ts", import.meta.url));
const EXAMPLES = new URL("../../../../api/app/scenario/exemples/", import.meta.url);

/** Type-check `const s: Scenario = <json>` in memory; returns the diagnostics. */
function typeCheck(json: string): string[] {
  const file = "/virtual/example.ts";
  const source = `import type { Scenario } from ${JSON.stringify(TYPES.replace(/\.ts$/, ""))};\nexport const s: Scenario = ${json};\n`;
  const options: ts.CompilerOptions = {
    strict: true,
    noEmit: true,
    target: ts.ScriptTarget.ES2022,
    module: ts.ModuleKind.ESNext,
    moduleResolution: ts.ModuleResolutionKind.Bundler,
    skipLibCheck: true,
    types: [],
  };
  const host = ts.createCompilerHost(options);
  const readFile = host.readFile.bind(host);
  const getSourceFile = host.getSourceFile.bind(host);
  host.readFile = (name) => (name === file ? source : readFile(name));
  host.fileExists = (name) => name === file || ts.sys.fileExists(name);
  host.getSourceFile = (name, lang) =>
    name === file ? ts.createSourceFile(name, source, lang) : getSourceFile(name, lang);
  const program = ts.createProgram([file], options, host);
  return ts
    .getPreEmitDiagnostics(program)
    .map((d) => ts.flattenDiagnosticMessageText(d.messageText, "\n"));
}

function example(name: string): string {
  return readFileSync(new URL(`${name}.json`, EXAMPLES), "utf8");
}

describe("scenario types", { timeout: 60_000 }, () => {
  it.each(["cone", "pont", "gradient"])("%s.json matches the generated types", (name) => {
    expect(typeCheck(example(name))).toEqual([]);
  });

  it("rejects coordinates on a text", () => {
    const broken = JSON.parse(example("cone"));
    broken.steps[0].beats[0].do[0].el.x = 10;
    expect(typeCheck(JSON.stringify(broken)).join("\n")).toMatch(/"x"' does not exist in type 'Text'/);
  });
});
