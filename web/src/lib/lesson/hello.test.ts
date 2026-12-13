import { describe, expect, it } from "vitest";

import { fetchHello } from "./hello";

const ok = (parts: unknown) => new Response(JSON.stringify({ parts }), { status: 200, headers: { "content-type": "application/json" } });

describe("R36: the greeting of the loading screen", () => {
  it("asks the tutor's greeting with the first name, the default tutor without one", async () => {
    const urls: string[] = [];
    const get = async (u: string) => {
      urls.push(u);
      return ok([{ text: "Bonjour Léa,", url: "/a" }, { text: "je prépare ton tableau.", url: "/b" }]);
    };
    expect(await fetchHello("lea", "Léa", get)).toEqual([{ text: "Bonjour Léa,", url: "/a" }, { text: "je prépare ton tableau.", url: "/b" }]);
    await fetchHello("", "  ", get);
    expect(urls).toEqual(["/api/voix/tuteurs/lea/bonjour?prenom=L%C3%A9a", "/api/voix/tuteurs/defaut/bonjour"]);
  });

  it("says nothing when late, failed, or a part has no sound", async () => {
    const slow = (_u: string, s: AbortSignal) => new Promise<Response>((_, no) => s.addEventListener("abort", () => no(new Error("aborted"))));
    expect(await fetchHello("lea", "Léa", slow, 20)).toBeNull();
    expect(await fetchHello("lea", "", async () => new Response("", { status: 500 }))).toBeNull();
    expect(await fetchHello("lea", "Léa", async () => ok([{ text: "Bonjour Léa,", url: "/a" }, { text: "je prépare", url: null }]))).toBeNull();
  });
});
