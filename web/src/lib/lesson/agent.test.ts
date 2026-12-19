import { describe, expect, it } from "vitest";
import { interventionUrl, pathOf, readTool, toolNames } from "./agent";
import { finAnswer, SpeechTurn, type ActionsLine, type SaidLine } from "./parole";

describe("AG1: the stream of the agent", () => {
  it("knows the path told at the start", () => {
    expect(pathOf("agent")).toBe("agent");
    expect(pathOf("parole")).toBe("parole");
    expect(pathOf(undefined)).toBe("decision");
    expect(interventionUrl("agent")).toBe("agent");
    expect(interventionUrl("parole")).toBe("intervention/parole");
    expect(interventionUrl("decision")).toBe("intervention/flux");
  });

  it("reads a tool's board effect and its mini-step", () => {
    expect(readTool({ type: "outil", nom: "effacer", effet: { tableau: [{ nom: "effacer_tout" }] } })).toEqual({ acts: [{ nom: "effacer_tout" }], writes: false, refused: false });
    expect(readTool({ type: "outil", nom: "ecrire", effet: { ecrire: { quoi: "x", genre: "calcul" } } })?.writes).toBe(true);
    expect(readTool({ type: "outil", nom: "programme_refaire", effet: { plan: true } })).toBeNull();
    expect(readTool({ type: "outil", nom: "effacer", effet: { tableau: [{ nom: "inconnu" }] } })).toBeNull();
    expect(readTool({ type: "phrase", text: "x" })).toBeNull();
    expect(toolNames([{ type: "outil", nom: "pause" }, { type: "phrase", text: "Je m'arrête." }])).toEqual(["pause"]);
  });

  it("says each sentence, the board acts at the end of the sentence before them, then the end", async () => {
    const order: string[] = [];
    const turn = new SpeechTurn({
      say: async (l: SaidLine) => {
        order.push(`dit:${l.text}`);
      },
      act: async (l: ActionsLine) => {
        order.push(`fait:${l.acts.map((a) => a.nom).join(",")}`);
      },
    });
    const lines: Record<string, unknown>[] = [
      { type: "phrase", text: "D'accord, j'efface.", voice: null, index: 0 },
      { type: "outil", nom: "effacer", args: { tout: true }, effet: { tableau: [{ nom: "effacer_tout" }] } },
      { type: "phrase", text: "Voilà.", voice: null, index: 1 },
    ];
    for (const line of lines) {
      const tool = readTool(line);
      if (tool) turn.actions(tool);
      else turn.line(line);
    }
    await turn.idle();
    expect(order).toEqual(["dit:D'accord, j'efface.", "fait:effacer_tout", "dit:Voilà."]);
    expect(turn.acted).toBe(true);
    const end = finAnswer({ type: "fin", chemin: "agent", dit: "D'accord, j'efface. Voilà.", plan: null });
    expect(end.type).toBe("intervention");
    expect(end.voice).toBeNull();
  });

  it("stops the sentences after a mini-step begins", async () => {
    const said: string[] = [];
    const turn = new SpeechTurn({ say: async (l) => void said.push(l.text), act: async () => undefined });
    turn.line({ type: "phrase", text: "Je te l'écris.", voice: null });
    turn.actions(readTool({ type: "outil", nom: "ecrire", effet: { ecrire: { quoi: "x" } } })!);
    turn.line({ type: "phrase", text: "Regarde bien.", voice: null });
    await turn.idle();
    expect(said).toEqual(["Je te l'écris."]);
  });
});
