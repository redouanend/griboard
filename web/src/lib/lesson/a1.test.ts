import { readFileSync } from "node:fs";
import path from "node:path";

import { describe, expect, it } from "vitest";

import { BLOCK_ACTIONS, blockLabel, selectableBlock } from "@/lib/board/Board";

import { elementText } from "./blocks";
import { scaleAfter, scaleAsked } from "./confidence";
import { liveQuery, liveRequest } from "./live";
import { filModeOf, MODE_NAMES } from "./modes";
import { DONT_KNOW, HAND_SENDS, quickButtons, quickOf } from "./quick";

const src = readFileSync(path.join(__dirname, "LessonScreen.tsx"), "utf8");

describe("A1: two modes with our names", () => {
  it("« Je participe » / « J'écoute », never their names", () => {
    expect(MODE_NAMES).toEqual({ interactif: "Je participe", expose: "J'écoute" });
    // their names are never shown (a comment may still name the values)
    expect(src).not.toMatch(/>\s*(Interactif|Exposé)\s*</);
  });

  it("old and new values read without breaking", () => {
    expect(filModeOf("interactif")).toBe("interactif");
    expect(filModeOf("expose")).toBe("expose");
    expect(filModeOf("ecoute")).toBe("expose");
    expect(filModeOf("J'écoute")).toBe("expose");
    expect(filModeOf("participe")).toBe("interactif");
    expect(filModeOf(undefined)).toBe("interactif");
    expect(filModeOf(42)).toBe("interactif");
  });

  it("« Je participe » asks « Où en es-tu ? » after a wrong answer, without the step-by-step setting", () => {
    expect(scaleAsked({ stepMode: false, canAnswer: true, mode: "interactif" })).toBe(true);
    expect(scaleAsked({ stepMode: true, canAnswer: true, mode: "expose" })).toBe(false);
    expect(scaleAsked({ stepMode: false, canAnswer: true, mode: "expose" })).toBe(false);
    expect(scaleAsked({ stepMode: false, canAnswer: false, mode: "interactif" })).toBe(false);
    expect(scaleAsked({ stepMode: true, canAnswer: true })).toBe(true); // a lesson without modes
    expect([...scaleAfter(true, ["s3"])]).toEqual(["s3"]);
  });

  it("no « Pas à pas » button; « Chaque phrase attend Suivant » in the settings only", () => {
    expect(src).not.toContain('data-action="step-mode"');
    expect(src).not.toContain(">Pas à pas<");
    expect(src).toContain("Chaque phrase attend « Suivant »</label>");
  });
});

describe("A1: a click on an element of the board", () => {
  it("our wordings for its menu", () => {
    expect(BLOCK_ACTIONS.map((a) => a.label)).toEqual(["Explique-moi ça", "Encore plus simple", "Montre un exemple"]);
  });

  it("texts, formulas, titles and figures are clickable; never « À toi » nor a sticky note", () => {
    expect(["text", "section", "figure"].every((k) => selectableBlock(k as never))).toBe(true);
    expect(selectableBlock("ask")).toBe(false);
    expect(selectableBlock("note")).toBe(false);
    expect(blockLabel("figure")).toContain("Entrée");
  });

  it("the element's text goes with its id (a figure: the texts drawn in it)", () => {
    const steps = [
      { beats: [{ do: [{ do: "draw", el: { id: "t1", type: "text", text: "Le  débit\nest constant" } }] }] },
      {
        beats: [
          { do: [{ do: "draw", el: { id: "f1", type: "figure", title: "Le cône" } }, { do: "say" }] },
          { do: [{ do: "draw", el: { id: "f1_h", in: "f1", type: "label", text: "h" } }] },
          { do: [{ do: "draw", el: { id: "m1", type: "math", latex: "\\frac{dh}{dt}" } }] },
        ],
      },
    ];
    expect(elementText(steps, "t1")).toBe("Le débit est constant");
    expect(elementText(steps, "f1")).toBe("Le cône h");
    expect(elementText(steps, "m1")).toBe("\\frac{dh}{dt}");
    expect(elementText(steps, "nope")).toBe("");
  });
});

describe("A1: quick answers", () => {
  it("the choices of the question, then « Je ne sais pas »", () => {
    expect(quickButtons({ choices: ["2", "4"] }).map((b) => [b.kind, b.text, b.index])).toEqual([
      ["choix", "2", 0],
      ["choix", "4", 1],
      ["ne-sais-pas", DONT_KNOW, undefined],
    ]);
    expect(quickButtons({ choices: null }).map((b) => b.text)).toEqual([DONT_KNOW]);
  });

  it("an open question of the tutor: its two proposals, checked again", () => {
    expect(quickOf(["L'hypoténuse", "  la  cathète ", "un autre"])).toEqual(["L'hypoténuse", "la cathète"]);
    expect(quickOf(["Le plus long côté du triangle rectangle", "je ne sais pas", 3, "Oui"])).toEqual(["Oui"]);
    expect(quickOf("Oui")).toEqual([]);
    expect(quickButtons({ proposed: ["Oui", "Non"] }).map((b) => b.kind)).toEqual(["propose", "propose", "ne-sais-pas"]);
  });

  it("a click is worth a typed answer (the same `send`), a choice the same as on the board", () => {
    const row = src.slice(src.indexOf('data-testid="quick-answers"'), src.indexOf('data-testid="quick-answers"') + 900);
    expect(row).toContain("p.onChoice(step.id, b.index)");
    expect(row).toContain("send(b.text)");
    expect(row).toContain("dontKnow()");
  });
});

describe("A1: the raised hand", () => {
  it("three sends in one click, our wordings", () => {
    expect(HAND_SENDS).toEqual(["J'ai pas compris", "Va plus loin", "Un exemple ?"]);
    const menu = src.slice(src.indexOf('data-testid="hand-menu"'), src.indexOf('data-testid="hand-menu"') + 500);
    expect(menu).toContain("handSend(text)");
    expect(menu).toContain("Baisser la main");
  });
});

describe("A1: the mode kept in a link", () => {
  it("« ecoute » in an old link is « J'écoute »", () => {
    const req = { statement: "x", mode: "exercise" as const, level: "", stops: "guide" as const, deroule: "expose" as const };
    expect(liveRequest(new URLSearchParams(liveQuery(req)))?.deroule).toBe("expose");
    expect(liveRequest(new URLSearchParams("enonce=x&deroule=ecoute"))?.deroule).toBe("expose");
    expect(liveRequest(new URLSearchParams("enonce=x"))?.deroule).toBe("interactif");
  });
});
