// S10: a link (web page or YouTube video), the counted time of a video, a pasted text.
import { describe, expect, it } from "vitest";

import { clockText, FILE_ACCEPT, linkKind, sendLink, sendText, videoCountText, videoInfo, type VideoInfo } from "./live";

const info: VideoInfo = {
  id: "dQw4w9WgXcQ", url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ", title: "La dérivée",
  duration_s: 1200, cached: false, counted_minutes: 4, needs_extract: false,
};

describe("links and videos", () => {
  it("tells a YouTube link from a web page", () => {
    expect(linkKind("https://youtu.be/dQw4w9WgXcQ")).toBe("video");
    expect(linkKind(" https://www.youtube.com/watch?v=dQw4w9WgXcQ ")).toBe("video");
    expect(linkKind("https://fr.wikipedia.org/wiki/D%C3%A9riv%C3%A9e")).toBe("web");
    expect(linkKind("https://youtube.com.evil.test/x")).toBe("web");
    expect(linkKind("javascript:alert(1)")).toBe("");
    expect(linkKind("cours de maths")).toBe("");
  });

  it("says the time a video counts before it is launched", () => {
    expect(videoCountText(info)).toBe("Cette vidéo comptera environ 4 min de ton temps.");
    expect(videoCountText({ ...info, duration_s: null, counted_minutes: 12 })).toContain("jusqu'à 12 min");
    expect(videoCountText({ ...info, cached: true, counted_minutes: 0 })).toContain("ne compte rien");
    expect(clockText(1200)).toBe("20:00");
    expect(clockText(3725)).toBe("1:02:05");
  });

  it("accepts Word, slides and text files", () => {
    for (const ext of [".docx", ".pptx", ".txt", ".md", ".pdf"]) expect(FILE_ACCEPT).toContain(ext);
  });

  it("sends a link, a video extract and a pasted text", async () => {
    const calls: { url: string; body: unknown }[] = [];
    const fetcher = (async (url: string, init: RequestInit) => {
      calls.push({ url, body: init.body });
      if (url.endsWith("/video")) return new Response(JSON.stringify(info), { status: 200 });
      if (url.endsWith("/lien") && String(init.body).includes("prive")) {
        return new Response(JSON.stringify({ detail: { code: "acces", message: "Cette page demande une connexion. Colle le texte de la page ci-dessous." } }), { status: 422 });
      }
      return new Response(JSON.stringify({ id: "abc123" }), { status: 200 });
    }) as unknown as typeof fetch;
    expect(await videoInfo("https://youtu.be/dQw4w9WgXcQ", fetcher)).toEqual(info);
    expect(await sendLink("https://youtu.be/x", { debut: "10:00", fin: "40:00" }, fetcher)).toEqual({ id: "abc123" });
    expect(JSON.parse(String(calls[1].body))).toMatchObject({ debut: "10:00", fin: "40:00", attendre: false });
    const refused = await sendLink("https://cours.test/prive", {}, fetcher);
    expect(refused).toEqual({ code: "acces", error: expect.stringContaining("Colle le texte") });
    expect(await sendText("Exercice 1", fetcher)).toEqual({ id: "abc123" });
    expect((calls[3].body as FormData).get("texte")).toBe("Exercice 1");
  });
});
