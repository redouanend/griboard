// S13k2: the card of a missing figure (request, event, upload) and « autrement » said only when
// the student asked for it.
import { describe, expect, it } from "vitest";

import { otherWayReaction, reactionTo } from "./chat";
import { liveQuery, liveRequest, missingFigure, uploadFigure, type LiveRequest } from "./live";

const base: LiveRequest = { statement: "", mode: "exercise", level: "", stops: "guide", deroule: "interactif", lecture: "abc123", exercice: 0 };

describe("a figure the statement refers to", () => {
  it("keeps the student's choice in the request of this exercise", () => {
    expect(liveQuery(base)).not.toContain("figure");
    for (const figure of ["sans", "ajoutee"] as const) {
      const params = new URLSearchParams(liveQuery({ ...base, figure }));
      expect(params.get("figure")).toBe(figure);
      expect(liveRequest(params)).toMatchObject({ lecture: "abc123", exercice: 0, figure });
    }
    expect(liveRequest(new URLSearchParams("lecture=abc123&figure=autre"))?.figure).toBeUndefined();
    expect(liveRequest(new URLSearchParams("enonce=x&figure=sans"))?.figure).toBeUndefined(); // a document only
  });

  it("reads the event `figure`", () => {
    const ev = { type: "figure", exercice: 2, figures: ["Figure 1", 3], message: "Ton énoncé parle de « Figure 1 ».", voice: { url: "/api/voix/audio/x.mp3" } };
    expect(missingFigure(ev)).toEqual({ exercice: 2, figures: ["Figure 1"], message: "Ton énoncé parle de « Figure 1 ».", voiceUrl: "/api/voix/audio/x.mp3" });
    const bare = missingFigure({ type: "figure", voice: null });
    expect(bare.exercice).toBe(0);
    expect(bare.voiceUrl).toBeNull();
    expect(bare.message).toContain("figure que je n'ai pas");
  });

  it("sends the figure alone, to the reading already done", async () => {
    const calls: { url: string; form: FormData }[] = [];
    const fetcher = (async (url: string, init: { body: FormData }) => {
      calls.push({ url, form: init.body });
      return { ok: true, json: async () => ({ id: "abc123", exercice: 1, figures: 1 }) };
    }) as unknown as typeof fetch;
    const file = new File([new Uint8Array([1, 2, 3])], "figure.png", { type: "image/png" });
    expect(await uploadFigure("abc123", 1, file, fetcher)).toEqual({ id: "abc123" });
    expect(calls[0].url).toBe("/api/entree/abc123/figure");
    expect(calls[0].form.get("exercice")).toBe("1");
    expect(calls[0].form.get("fichier")).toBeInstanceOf(File);
    const refused = (async () => ({ ok: false, status: 422, json: async () => ({ detail: { code: "figure", message: "Je n'ai pas réussi à lire cette figure." } }) })) as unknown as typeof fetch;
    expect(await uploadFigure("abc123", 1, file, refused)).toEqual({ error: "Je n'ai pas réussi à lire cette figure.", code: "figure" });
  });
});

describe("« je te l'explique autrement » only when the student asked", () => {
  it("is never the reaction when the model chose the form by itself", () => {
    // the student asked a precise question: no reaction said yet, the neutral « D'accord… »
    expect(reactionTo("et le h")).toBeNull();
    expect(otherWayReaction(reactionTo("et le h"))).toBe("ecoute");
    // a reaction was already said at once: nothing more
    expect(otherWayReaction(reactionTo("pourquoi on divise par deux ici ?"))).toBeNull();
    expect(otherWayReaction("ecoute")).toBeNull();
    for (const said of [null, "ecoute", "bonne_question", "voyons", "autrement"] as const) expect(otherWayReaction(said)).not.toBe("autrement");
  });

  it("stays the reaction said at once when the student says they do not understand", () => {
    expect(reactionTo("je comprends pas")).toBe("autrement");
    expect(otherWayReaction(reactionTo("je comprends pas"))).toBeNull(); // said once, not twice
  });
});
