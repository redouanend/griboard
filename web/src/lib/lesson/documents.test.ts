import { describe, expect, it } from "vitest";

import { documentChoice, liveQuery, liveRequest, notionUrl, uploadFile, type LiveRequest } from "./live";

// D1: the request typed with a document, the choice before any lesson, another notion
const base: LiveRequest = { statement: "C'est quoi le bagging ?", mode: "notion", level: "", stops: "guide", deroule: "interactif", lecture: "abc123" };

const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

describe("D1 documents", () => {
  it("keeps the typed request with the document", () => {
    const q = new URLSearchParams(liveQuery(base));
    expect(q.get("lecture")).toBe("abc123");
    expect(q.get("demande")).toBe("C'est quoi le bagging ?");
    expect(q.get("enonce")).toBeNull();
    expect(liveRequest(q)?.statement).toBe("C'est quoi le bagging ?");
    expect(new URLSearchParams(liveQuery({ ...base, statement: "" })).get("demande")).toBeNull();
  });

  it("sends the typed request with the file", async () => {
    let sent: FormData | null = null;
    const fetcher = (async (_url: string, init?: RequestInit) => {
      sent = init?.body as FormData;
      return json({ id: "x1" });
    }) as typeof fetch;
    await uploadFile(new File(["%PDF-"], "cm3.pdf"), "", fetcher, "C'est quoi le bagging ?");
    expect((sent as unknown as FormData).get("demande")).toBe("C'est quoi le bagging ?");
  });

  it("waits for the reading, then gives the exercises with their numbers", async () => {
    const answers = [json({ status: "en_cours" }), json({ status: "apercu", notion: "", choix: [{ index: 0, title: "Exercise 5", start: "…", number: "5" }, { index: 1, title: "Exercise 6", start: "…", number: "6" }] })];
    const urls: string[] = [];
    const fetcher = (async (url: string) => {
      urls.push(url);
      return answers.shift()!;
    }) as typeof fetch;
    const got = await documentChoice("abc123", fetcher);
    expect(urls[0]).toBe("/api/entree/abc123?attendre=1");
    expect(got?.choix.map((c) => c.number)).toEqual(["5", "6"]);
    expect(got?.notion).toBe("");
  });

  it("gives nothing when the reading failed or cannot be reached", async () => {
    expect(await documentChoice("x", (async () => json({ status: "echec" })) as typeof fetch)).toBeNull();
    expect(await documentChoice("x", (async () => json({}, 404)) as typeof fetch)).toBeNull();
    expect(await documentChoice("x", (async () => { throw new Error("net"); }) as typeof fetch)).toBeNull();
    expect(await documentChoice("x", (async () => json({ status: "en_cours" })) as typeof fetch, 2)).toBeNull();
  });

  it("opens another notion of the same course", () => {
    const url = notionUrl({ ...base, mode: "exercise", exercice: 2 }, "Boosting", "?dev=1");
    const q = new URLSearchParams(url.split("?")[1]);
    expect(q.get("mode")).toBe("notion");
    expect(q.get("demande")).toBe("C'est quoi Boosting ?");
    expect(q.get("exercice")).toBeNull();
    expect(url.endsWith("&dev=1")).toBe(true);
  });
});
