// R36 (R35 point 8, essai du 13/12 19 h): « Bonjour Redouane, je prépare ton tableau » said on
// the loading screen (without a first name: « Bonjour, je prépare ton tableau »). The API says
// « Bonjour {prénom}, » once per first name and voice, the fixed part once per tutor (then from
// its cache). Never a wait: every part not there in 1.5 s, nothing is said (the board's
// « Bonjour … ! » is said as before). One « Bonjour » per lesson (S11g, R15): once said here,
// the opening's greeting is only written.

export const HELLO_WAIT_MS = 1500;

export interface HelloPart {
  text: string;
  url: string;
}

/** The parts of the greeting with their sound, or null (late, failed, a part without sound). */
export async function fetchHello(
  tutor: string, name: string, get: (url: string, signal: AbortSignal) => Promise<Response> = (u, s) => fetch(u, { signal: s }),
  waitMs = HELLO_WAIT_MS,
): Promise<HelloPart[] | null> {
  const ctrl = new AbortController();
  const late = new Promise<null>((r) => setTimeout(() => { ctrl.abort(); r(null); }, waitMs));
  const asked = (async () => {
    const q = name.trim() ? `?prenom=${encodeURIComponent(name.trim().slice(0, 60))}` : "";
    const res = await get(`/api/voix/tuteurs/${encodeURIComponent(tutor || "defaut")}/bonjour${q}`, ctrl.signal);
    if (!res.ok) return null;
    const body = (await res.json()) as { parts?: unknown };
    if (!Array.isArray(body.parts) || !body.parts.length) return null;
    const parts: HelloPart[] = [];
    for (const p of body.parts as { text?: unknown; url?: unknown }[]) {
      if (typeof p?.url !== "string" || !p.url || typeof p.text !== "string") return null; // one part mute: nothing said
      parts.push({ text: p.text, url: p.url });
    }
    return parts;
  })().catch(() => null);
  return Promise.race([asked, late]);
}

/** R42: the greeting made ahead, from the launch page (the API keeps it, the browser its
 * sounds): on the loading screen it comes within the 1.5 s, the first time too. Never awaited,
 * never an error. */
export function warmHello(
  tutor: string, name: string, get: (url: string) => Promise<Response> = (u) => fetch(u),
): Promise<void> {
  const q = name.trim() ? `?prenom=${encodeURIComponent(name.trim().slice(0, 60))}` : "";
  return get(`/api/voix/tuteurs/${encodeURIComponent(tutor || "defaut")}/bonjour${q}`)
    .then(async (res) => {
      if (!res.ok) return;
      const body = (await res.json()) as { parts?: { url?: unknown }[] };
      const urls = (Array.isArray(body.parts) ? body.parts : []).map((p) => p?.url).filter((u): u is string => typeof u === "string" && u.startsWith("/"));
      await Promise.all(urls.map((u) => get(u).then((r) => r.blob()).catch(() => undefined)));
    })
    .catch(() => undefined);
}
