// AG1 (the tutor-agent, docs/recherche/AG0-agent.md § 1.4): the browser reads the stream of
// POST …/agent (TUTEUR_AGENT, told by the API at the start: `intervention: "agent"`):
//   {"type": "phrase", text, voice, index}  a sentence to say now (as the speech path)
//   {"type": "outil", nom, args, effet}  a tool carried out by the API, in order; its effect on
//      the board (`effet.tableau`) at the end of the sentence being said, `effet.ecrire`: a
//      mini-step begins (no sentence after the one being said)
//   {"type": "fin", …}  the same fields as POST …/intervention (plan, revenir, forme, decision…)
// Pure (no DOM): read by Vitest.

import { readActs } from "./actions";
import type { ActionsLine } from "./parole";

export type InterventionPath = "decision" | "parole" | "agent";

/** The path of the interventions told by the API at the start (anything else: « decision »). */
export function pathOf(value: unknown): InterventionPath {
  return value === "agent" || value === "parole" ? value : "decision";
}

/** The URL suffix of an intervention's request for a path (relative to /fil/{id}/). */
export function interventionUrl(path: InterventionPath): string {
  if (path === "agent") return "agent";
  return path === "parole" ? "intervention/parole" : "intervention/flux";
}

/** An `outil` line read as the actions of the speech turn (null: not one, or nothing to do on
 * the board now: a new plan, a step gone back to… come with `fin`). */
export function readTool(line: Record<string, unknown>): ActionsLine | null {
  if (line.type !== "outil") return null;
  const effet = line.effet && typeof line.effet === "object" ? (line.effet as Record<string, unknown>) : {};
  const acts = readActs(effet.tableau);
  const writes = !!effet.ecrire && typeof effet.ecrire === "object";
  if (!acts.length && !writes) return null;
  return { acts, writes, refused: false };
}

/** The tools of a turn, for the console (names only, never the student's words). */
export function toolNames(lines: Record<string, unknown>[]): string[] {
  return lines.filter((l) => l.type === "outil" && typeof l.nom === "string").map((l) => String(l.nom));
}
