// S09: a photo or PDF of the exercise: the request in the URL, the upload and its errors, the
// title of the document in the provisional header.
import { describe, expect, it } from "vitest";

import { FIL_START } from "./fil";
import { exerciseUrl, failureText, liveQuery, liveRequest, READ_FAILED, uploadFile, type LiveRequest } from "./live";
import { openingScenario } from "./opening";

const base: LiveRequest = { statement: "", mode: "exercise", level: "lycée", stops: "guide", deroule: "interactif" };

describe("a lesson on a document read", () => {
  it("keeps the reading and the exercise in the URL, not a statement", () => {
    const q = liveQuery({ ...base, lecture: "abc123", exercice: 1 });
    const params = new URLSearchParams(q);
    expect(params.get("lecture")).toBe("abc123");
    expect(params.get("exercice")).toBe("1");
    expect(params.has("enonce")).toBe(false);
    expect(liveRequest(params)).toMatchObject({ lecture: "abc123", exercice: 1, statement: "" });
  });

  it("S13zg: the new start after a card keeps `?dev=1`, and only it", () => {
    const req = { ...base, lecture: "abc123" };
    const plain = exerciseUrl(req, 2, undefined, "?lecture=abc123&mode=exercise&session=t1");
    expect(plain.startsWith("/lecon/nouvelle?")).toBe(true);
    expect(plain).not.toContain("dev=");
    expect(plain).not.toContain("session=");
    const dev = new URL(exerciseUrl(req, 2, "sans", "?lecture=abc123&dev=1&session=t1"), "http://x").searchParams;
    expect(dev.get("dev")).toBe("1");
    expect(dev.get("exercice")).toBe("2");
    expect(dev.get("figure")).toBe("sans");
    expect(dev.has("session")).toBe(false);
    expect(liveRequest(dev)).toMatchObject({ lecture: "abc123", exercice: 2, figure: "sans" });
    expect(exerciseUrl(req, 0, "ajoutee", "?dev=0")).not.toContain("dev=");
  });

  it("refuses a strange reading id and an exercise out of range", () => {
    expect(liveRequest(new URLSearchParams("lecture=../x"))).toBeNull();
    const req = liveRequest(new URLSearchParams("lecture=abc&exercice=99"));
    expect(req?.lecture).toBe("abc");
    expect(req?.exercice).toBeUndefined();
  });

  it("says a failed reading plainly", () => {
    expect(failureText("lecture")).toBe(READ_FAILED);
  });

  it("shows the title of the document before the header", () => {
    const board = openingScenario(FIL_START, { hello: "Bonjour !", start: [], title: "Vitesse d'une voiture" }, { mode: "exercise" });
    expect(board?.header.title).toBe("Vitesse d'une voiture");
  });
});

describe("uploadFile", () => {
  const file = new File([new Uint8Array([0x89, 0x50, 0x4e, 0x47])], "photo.png", { type: "image/png" });
  const answer = (status: number, body: object) =>
    (async () => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } })) as unknown as typeof fetch;

  it("sends the file without waiting for the reading", async () => {
    let sent: FormData | null = null;
    const fetcher = (async (_url: string, init: RequestInit) => {
      sent = init.body as FormData;
      return new Response(JSON.stringify({ id: "r1", status: "en_cours" }), { status: 200 });
    }) as unknown as typeof fetch;
    expect(await uploadFile(file, "2-3", fetcher)).toEqual({ id: "r1" });
    expect(sent!.get("attendre")).toBe("false");
    expect(sent!.get("pages")).toBe("2-3");
    expect((sent!.get("fichier") as File).name).toBe("photo.png");
  });

  it("returns the message of the API (too many pages)", async () => {
    const out = await uploadFile(file, "", answer(413, { detail: { code: "pages_max", message: "Ce PDF a 24 pages ; choisis les pages." } }));
    expect(out).toEqual({ error: "Ce PDF a 24 pages ; choisis les pages.", code: "pages_max" });
  });

  it("refuses a file too big before sending it, and survives a network error", async () => {
    const big = { size: 21 * 1024 * 1024, name: "gros.pdf" } as File;
    expect(await uploadFile(big)).toMatchObject({ code: "taille" });
    const down = (async () => { throw new TypeError("network"); }) as unknown as typeof fetch;
    expect(await uploadFile(file, "", down)).toMatchObject({ code: "reseau" });
  });
});
