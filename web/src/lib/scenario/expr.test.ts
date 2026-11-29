// Cross-check of the TypeScript expression port with Python (api/app/scenario/expr.py).
// Fixtures: `uv run python -m app.scenario.fixtures` (the API tests check they are fresh).
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import fixtures from "./__fixtures__/expr.json";
import { ExprError, evaluate, fillLive, formatValue } from "./expr";

type Case = { expr: string; value?: number; error?: string };

describe("expressions (same results as Python)", () => {
  for (const c of fixtures.cases as Case[]) {
    it(JSON.stringify(c.expr), () => {
      if (c.error !== undefined) {
        expect(() => evaluate(c.expr, fixtures.env)).toThrow(ExprError);
      } else {
        const got = evaluate(c.expr, fixtures.env);
        expect(Math.abs(got - c.value!)).toBeLessThanOrEqual(1e-11 * Math.max(1, Math.abs(c.value!)));
      }
    });
  }

  it("gives the same message for syntax and name errors", () => {
    const messages = (fixtures.cases as Case[]).filter(
      (c) => c.error && !c.error.startsWith("math error") && !c.error.startsWith("non-finite"),
    );
    for (const c of messages) {
      expect(() => evaluate(c.expr, fixtures.env)).toThrow(c.error);
    }
  });
});

describe("live values", () => {
  it("formats like Python", () => {
    for (const f of fixtures.formats) {
      expect(formatValue(f.value, f.digits, f.lang), JSON.stringify(f)).toBe(f.text);
    }
  });

  it("fills placeholders, '?' when the expression fails", () => {
    expect(fillLive("h = {{h:1}} ft, {{ 2 * h }}", { h: 2.25 })).toBe("h = 2,2 ft, 4,5");
    expect(fillLive("{{1 / b}}", { b: 0 })).toBe("?");
  });
});

describe("no dynamic code in web/src", () => {
  it("never uses eval or new Function", () => {
    const root = join(__dirname, "..", "..");
    const bad: string[] = [];
    const walk = (dir: string) => {
      for (const entry of readdirSync(dir, { withFileTypes: true })) {
        const p = join(dir, entry.name);
        if (entry.isDirectory()) walk(p);
        else if (/\.(ts|tsx)$/.test(entry.name) && !entry.name.endsWith(".test.ts")) {
          const src = readFileSync(p, "utf8");
          if (/\beval\s*\(|new\s+Function\b/.test(src)) bad.push(p);
        }
      }
    };
    walk(root);
    expect(bad).toEqual([]);
  });
});
