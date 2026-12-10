// Windows and macOS file systems ignore case: two files whose paths differ only by case
// (e.g. Pins.tsx and pins.ts) break `next build` there while Linux CI stays green.
import { readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, it } from "vitest";

function files(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) files(path, out);
    else out.push(path);
  }
  return out;
}

describe("file names", () => {
  it("no two modules differ only by case", () => {
    const root = join(__dirname, "..", "..");
    const seen = new Map<string, string>();
    const clashes: string[] = [];
    for (const dir of ["src", "e2e"]) {
      for (const path of files(join(root, dir))) {
        const rel = relative(root, path);
        const key = rel.replace(/\.(tsx?|jsx?|mjs)$/, "").toLowerCase();
        const other = seen.get(key);
        if (other && other !== rel) clashes.push(`${other} / ${rel}`);
        else seen.set(key, rel);
      }
    }
    expect(clashes).toEqual([]);
  });
});
