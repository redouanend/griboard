// S08k2: a fake server of the lesson « au fil » (POST /generation/fil, …/suite, …/question) in the
// browser, giving the steps of the « reservoir » example one by one (no model called).
import { expect, type Page } from "@playwright/test";

// the API of the e2e (another port when 8000 is taken: E2E_API_URL)
const API = process.env.E2E_API_URL ?? `http://localhost:${process.env.PW_API_PORT ?? 8000}`;
export type Ev = Record<string, unknown>;
export type Step = { id: string; beats: { say?: string }[]; question?: unknown };
export type Raw = { header: { plan: { id: string }[]; title: string }; steps: Step[] };

export interface Fake {
  raw: Raw;
  wait?: number; // place in the queue before the header
  startFails?: boolean;
  cutForBoard?: boolean; // S13ze: an answer on the board cuts the step after its beat too, as the API does since S13j
  refused?: string; // S13ze: the request is refused (S13k): the stream ends with this polite message
  startStatus?: number; // S11h: POST …/fil answers this HTTP error (e.g. 500: a provider misspelled)
  startBody?: Record<string, unknown>; // B0b: …with this JSON body (e.g. {code: "solde"}: a start refused by the guards)
  id?: string; // B0b: the id of the session (default « t1 »): a fresh lesson for the minutes counted by the API
  session?: Ev; // B0e: more fields of the event `session` (e.g. {controle: "differe"}: a slow database)
  failAfter?: string; // the first /suite calls after this step fail (« Réessayer la suite »)
  failTimes?: number; // S13z: how many of them fail (default 2: the call and its unseen retry); 1 with `failStatus`: a passing 500
  failStatus?: number; // S13z: they fail with this HTTP error instead of an error answer
  rewrite?: Record<string, Step>; // after -> the next step, written again after a wrong answer
  holdAfter?: string; // /suite after this step waits for window.__filRelease()
  hello?: { seconds: number; delay?: number }; // R36: GET /api/voix/tuteurs/{id}/bonjour answers (after `delay` ms); else 404
  modeRefused?: boolean; // R36: /suite with a mode answers the error line of an older API (« 's1' is not the step being played »)
  voiceHang?: string[]; // R34: GET …/voix/{step} of these steps never answers (a synthesis stuck at the provider)
  suiteDelay?: Record<string, number>; // R34: /suite after this step answers this many ms later (a real step: 15-25 s)
  stepDelay?: number; // R42: every /suite answers this many ms after the first call for its step (a real step: 12-15 s)
  suiteAgain?: number; // R42: a later call for the same step (after an answer): ready when the first is, plus this many ms (Q5: the take-up)
  voice?: number; // S11c: each beat said, this many seconds of silence (default: no voice)
  voiceFails?: Record<string, number>; // R14: GET …/voix/{part} answers a bare 500 this many times
  state?: number; // S11g: GET …/fil/t1 (a page loaded again) gives this many steps
  gone?: boolean; // S11g: GET …/fil/t1 answers 404 (the lesson expired)
  verdicts?: Ev[]; // S12: what POST …/reponse answers, in turn (then « juste »)
  hand?: string; // S12: the text of POST …/main (a raised hand); S13: …/intervention
  forme?: "orale" | "tableau" | "recentrer"; // S13: the form chosen by POST …/intervention
  formes?: ("orale" | "tableau" | "recentrer")[]; // S13zc: the forms of the interventions in turn (then `forme`)
  check?: string; // S13w: the oral answer ends with this check (« C'est plus clair ? »)
  back?: string; // S13w: the transition back to the lesson (« Je reprends : … »)
  show?: boolean; // S13v: the oral answer shows the first formula of the board sent (`montrer`)
  planDelay?: number; // S13e: the header (the plan) comes this many ms after the session
  tutor?: Record<string, unknown>; // S13p: the tutor of the session (its relances counted)
  miniBeats?: number; // S13q: the mini-step q1 has this many beats (default 1)
  miniHold?: boolean; // S13q: …/intervention/etape waits until DELETE (the page closed): « stale »
  hook?: { text: string; url: string; duration: number }; // S13s: …/accroche (default: none)
  reading?: number; // S13zg: a document is read: the event `lecture` (then the header) comes this many ms after the session
  progress?: number[]; // G2: with `reading`, the event `progression` (these pages) right after the session
  planAfterRead?: number; // G2: with `reading`, the header comes this many ms after the event `lecture`
  found?: { index: number; title: string; start: string }[]; // S13zg: the reading finds several exercises: the event `choix` ends the start (unless `exercice` is sent)
  missing?: string; // S13zg: the exercise chosen refers to a figure: the event `figure` (this message) ends the start (unless `figure` is sent)
  replan?: { plan: { id: string; title: string; kind: string; dur: number }[]; steps: Step[]; titre?: string; cut?: boolean; cutBeat?: number }; // R27: `cut`, the step played stops after its last beat, its question gone (as `cut_step`); S13zc: the intervention rewrites the plan: these steps follow the one played (SEO1: `titre`, another notion: the new title of the board)
  // I2: the decision of the interventions in turn (then `decision`, then « answer and resume »);
  // a silence (`reponse: "taire"`) says nothing; `null`: no decision at all (an old or cut answer)
  decisions?: (FakeDecision | null)[];
  decision?: FakeDecision | null;
  extra?: Ev; // R10: more fields of the answer (`revenir`, `actions_tableau`, `examen_rang`…)
  extras?: Ev[]; // C2: the fields of each answer in turn (then `extra`)
  pages?: boolean; // R18: an answer on the board while a page is open (`etat.page`) is written on it (q2, q3…)
  miniCheck?: string; // A2: the last beat of the mini-step q1 asks this (« C'est plus clair ? »)
  ancre?: string; // A2: the answer zone of q1 is level with this element (the API's `ancre`)
  handDelay?: number; // F1: …/intervention/flux answers this many ms after it is asked
  verdictDelay?: number; // R27: …/reponse answers this many ms after it is asked
  replanAt?: number; // R27: only the intervention of this rank (from 1) rewrites the plan (default: each one)
  miniDo?: unknown[]; // R25: what the first beat of the mini-step q1 writes (asides, a note…)
  gribouSound?: number; // R32: Gribou's opening phrase has a sound of this many seconds (else none)
  // V3: …/intervention/parole streams these lines, each `at` ms after it is asked (one list per
  // intervention in turn, then the last one again); `sound`: a phrase or `fait` with a sound of
  // this many seconds (its `voice` filled in)
  parole?: { at: number; line: Ev; sound?: number }[][];
  // AG1: POST …/agent streams these lines the same way (session told `intervention: "agent"`); a
  // `fin` line with `plan: "replan"` carries the plan rewritten by `replan` (cut as the API does)
  agent?: { at: number; line: Ev; sound?: number }[][];
  // X1: POST …/entrainement adds these steps after the last one (each « oui », with new ids:
  // `<id>_<rank>`), as `FilGenerator.practice`; absent: 422 (the offer goes on to « autre chose »)
  practice?: { plan: { id: string; title: string; kind: string; dur: number }[]; steps: Step[] };
  // R48: every answer of /suite carries the plan revision it was written for, as the real API
  // does (C3; without it, the bug of the 2nd trial of 15/12 never showed: after « oui » to the
  // exercise, the steps of the old revision held the player for ever)
  stamp?: boolean;
  // R48: POST …/entrainement with `seul` (one more exercise asked in the student's words): this
  // one step, the statement alone; POST …/correction: one step per correction, in turn (its ids
  // `<id>_<rank>`), as `FilGenerator.correction`
  alone?: { plan: { id: string; title: string; kind: string; dur: number }[]; steps: Step[] };
  corrections?: { plan: { id: string; title: string; kind: string; dur: number }; step: Step }[];
}
export type FakeDecision = { reponse?: string; reprise?: string; actions?: string[]; intentions?: string[] };

/** Replaces fetch for /api/generation/fil*: a fake server of the lesson « au fil ». */
export async function fakeFil(page: Page, fake: Fake) {
  await page.addInitScript((fake: Fake) => {
    const w = window as unknown as Record<string, unknown>;
    const log: { url: string; body: Ev; signal?: AbortSignal }[] = [];
    const prep: Ev[] = [];
    w.__fil = log;
    w.__prep = prep;
    let all = fake.raw.steps;
    let ids = all.map((s) => s.id);
    let plan = fake.raw.header.plan;
    const before: Record<string, string> = {}; // mini-step -> the step it follows
    const onPage: Record<string, string> = {}; // R18: mini-step -> the first step of its page
    let failed = 0;
    let revision = 0; // R48: the plan revision (each exercise, each correction: one more)
    const stampOf = () => (fake.stamp ? { revision } : {});
    const orig = window.fetch.bind(window);
    /** S11c: `seconds` of silence as a WAV data URL. */
    function wav(seconds: number): string {
      const rate = 8000;
      const n = Math.round(seconds * rate);
      const buf = new DataView(new ArrayBuffer(44 + n * 2));
      const put = (o: number, t: string) => [...t].forEach((c, i) => buf.setUint8(o + i, c.charCodeAt(0)));
      put(0, "RIFF"); buf.setUint32(4, 36 + n * 2, true); put(8, "WAVE"); put(12, "fmt ");
      buf.setUint32(16, 16, true); buf.setUint16(20, 1, true); buf.setUint16(22, 1, true);
      buf.setUint32(24, rate, true); buf.setUint32(28, rate * 2, true); buf.setUint16(32, 2, true);
      buf.setUint16(34, 16, true); put(36, "data"); buf.setUint32(40, n * 2, true);
      const bytes = new Uint8Array(buf.buffer);
      let bin = "";
      bytes.forEach((b) => (bin += String.fromCharCode(b)));
      return `data:audio/wav;base64,${btoa(bin)}`;
    }
    const json = (v: unknown, status = 200) => new Response(JSON.stringify(v), { status, headers: { "content-type": "application/json" } });
    window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
      // F1: the step and the mini-step read line by line answer here as one line (the whole step)
      const url = (typeof input === "string" ? input : input instanceof URL ? input.href : input.url).replace(/\/(suite|intervention\/etape)\/flux$/, "/$1");
      if (url.includes("/api/scenario/preparer")) prep.push(JSON.parse(String(init?.body)));
      // S13h: Gribou's cached phrases (opening, reaction by verdict), without sound
      if (url.endsWith("/api/voix/gribou")) return json({ voice: "x", entree: 2, reactions: { juste: 2, presque: 2, faux: 2, hors_sujet: 2 } });
      const phrase = url.match(/\/api\/voix\/gribou\/dire\/([a-z_]+)\.(\d+)(\?cache=seul)?$/); // R31: a reaction, from the cache only
      if (phrase) {
        w.__gribouSaid = ((w.__gribouSaid as string[] | undefined) ?? []).concat(phrase[1]);
        const text = phrase[1] === "entree" ? "Hop ! Une question pour toi." : phrase[1] === "juste" ? "Trop fort !" : "Presque !";
        // R32: a sound for the opening phrase (the reactions « cache seul » stay without one)
        if (fake.gribouSound && phrase[1] === "entree") return json({ text, url: `${wav(fake.gribouSound)}#gribou`, duration: fake.gribouSound, words: null });
        return json({ text, url: null, duration: 0, words: null });
      }
      // R36: the greeting of the loading screen (none by default: the opening's « Bonjour » said)
      const hello = url.match(/\/api\/voix\/tuteurs\/([^/?]+)\/bonjour(?:\?prenom=([^&]*))?$/);
      if (hello) {
        w.__hello = ((w.__hello as string[] | undefined) ?? []).concat(decodeURIComponent(hello[2] ?? ""));
        if (!fake.hello) return json({ detail: "unknown tutor" }, 404);
        const name = decodeURIComponent(hello[2] ?? "");
        const texts = name ? [`Bonjour ${name},`, "je prépare ton tableau."] : ["Bonjour, je prépare ton tableau."];
        if (fake.hello.delay) await new Promise((r) => setTimeout(r, fake.hello!.delay));
        return json({ parts: texts.map((text) => ({ text, url: `${wav(fake.hello!.seconds)}#bonjour`, duration: fake.hello!.seconds, words: null })) });
      }
      if (!url.includes("/api/generation/fil")) return orig(input, init);
      if (/\/accroche(\?|$)/.test(url)) {
        w.__hooks = ((w.__hooks as number | undefined) ?? 0) + 1;
        return json(fake.hook ?? { text: "" });
      }
      const said = url.match(/\/voix\/([^/?]+)$/);
      if (said) {
        // S11c: GET …/voix/{step}, apart from the calls that write the lesson
        const voiced = (w.__voix = ((w.__voix as string[] | undefined) ?? []).concat(said[1])) as string[];
        void voiced;
        if (fake.voiceHang?.includes(said[1])) return new Promise<Response>(() => undefined);
        const fails = fake.voiceFails ?? {};
        if ((fails[said[1]] ?? 0) > 0) {
          fails[said[1]] -= 1;
          return new Response("Internal Server Error", { status: 500 });
        }
        if (!fake.voice) return json({ type: "none", step: said[1] });
        const seconds = fake.voice;
        const audio = { url: wav(seconds), duration: seconds, words: null };
        const step = all.find((x) => x.id === said[1]) ?? Object.values(fake.rewrite ?? {}).find((x) => x.id === said[1]);
        const sol = (step?.question as { solution?: unknown[] } | undefined)?.solution ?? [];
        return json({ type: "voice", step: said[1], beats: (step?.beats ?? []).map(() => audio), solution: sol.map(() => audio) });
      }
      const asked = url.match(/\/gribou\/([^/?]+)(\?par=tuteur)?$/);
      if (asked) {
        // S12b: the question said by Gribou (no sound here: its line is shown, then read);
        // S13h: `?par=tuteur`, the tutor says it instead (Gribou's had no sound)
        if (!asked[2]) w.__gribou = ((w.__gribou as string[] | undefined) ?? []).concat(asked[1]);
        return json({ text: "Quand le niveau monte, la vitesse de montée de l'eau…", url: null, duration: 0, words: null });
      }
      if (url.endsWith("/transcrire")) {
        // S12: the microphone fallback (a recording): its text
        log.push({ url, body: { audio: init?.body instanceof FormData } });
        return json({ text: "la hauteur monte", seconds: 2, cost_usd: 0 });
      }
      if (init?.method === "DELETE") {
        // S13q: the annex page closed: the mini-step being written is cancelled
        log.push({ url, body: { cancel: true } });
        (w.__miniCancel as (() => void) | undefined)?.();
        return json({ cancelled: true });
      }
      const body = JSON.parse(String(init?.body ?? "{}")) as Ev;
      log.push({ url, body, signal: init?.signal ?? undefined }); // S13v: a prepared call may be aborted
      if (url.endsWith("/entrainement")) {
        // X1: the practice exercise: its steps after the last one, a new revision
        const given = body.seul && fake.alone ? fake.alone : fake.practice; // R48: the statement alone
        if (!given || ids[ids.length - 1] !== body.after) return new Response(JSON.stringify({ detail: "Pas d'exercice d'entraînement ici." }), { status: 422, headers: { "content-type": "application/json" } });
        const rank = (w.__practice = ((w.__practice as number | undefined) ?? 0) + 1) as number;
        const tag = (id: string) => `${id}_${rank}`;
        const renamed = JSON.parse(JSON.stringify(given.steps).replace(/"(x1[a-z0-9_]*)"/g, (_m, id: string) => `"${tag(id)}"`)) as Step[];
        all = [...all, ...renamed];
        ids = all.map((st) => st.id);
        plan = [...plan, ...given.plan.map((p) => ({ ...p, id: tag(p.id), title: rank > 1 ? p.title.replace("Entraînement", `Entraînement ${rank}`) : p.title }))];
        revision += 1;
        // X1b: « Je participe » from now on, as `FilGenerator.practice`
        return json({ type: "plan", plan, revision, entrainement: { rang: rank, etapes: renamed.map((st) => st.id) }, mode: "interactif" });
      }
      if (url.endsWith("/correction")) {
        // R48: the correction of one question (or of the whole: 0), one more step after the last
        const rank = ((w.__corrections as number[] | undefined) ?? []).length;
        const given = fake.corrections?.[rank];
        if (!given || ids[ids.length - 1] !== body.after) return json({ detail: "Pas d'exercice à corriger ici." }, 422);
        w.__corrections = [...((w.__corrections as number[] | undefined) ?? []), Number(body.question ?? 0)];
        const renamed = JSON.parse(JSON.stringify(given.step).replace(/"(x1[a-z0-9_]*)"/g, (_m, id: string) => `"${id}_${rank + 1}"`)) as Step;
        all = [...all, renamed];
        ids = all.map((st) => st.id);
        plan = [...plan, { ...given.plan, id: renamed.id }];
        revision += 1;
        return json({ type: "plan", plan, revision, entrainement: { rang: 1, etapes: [renamed.id] }, mode: "interactif" });
      }
      if (url.endsWith("/tuteur")) {
        // S14d: another tutor (the card « Avec qui tu veux travailler ? », the settings)
        return json({ type: "tutor", tutor: { ...(fake.tutor ?? {}), id: body.tuteur, name: String(body.tuteur) }, voice: "x" });
      }
      if (url.endsWith("/reponse")) {
        if (fake.verdictDelay) await new Promise((r) => setTimeout(r, fake.verdictDelay));
        const queue = (fake.verdicts ??= []);
        const out = queue.shift() ?? { verdict: "juste", by: "code", missing: "", relance: "" };
        return json(out.type === "plafond" ? out : { type: "verdict", voice: null, exchanges: 1, max: 30, ...out });
      }
      if (url.endsWith("/autrement")) {
        // S13b: « Explique-moi autrement » (the mini-step comes from …/intervention/etape)
        return json({ type: "intervention", forme: "autrement", dit: "", voice: null, suite: "garder", exchanges: 1, max: 30 });
      }
      if (url.endsWith("/bloc")) {
        // S13b: an action on a block: a mini-step on the board, linked to the block
        return json({ type: "intervention", forme: "tableau", dit: "", near: body.block, voice: null, suite: "garder", exchanges: 1, max: 30 });
      }
      if (url.endsWith("/ordre")) {
        // R19: a direct order told to the API (no model): the step N of the plan, the step
        // before it; a step not begun or « étape suivante »: the tutor decides (`modele`)
        const t = String(body.texte ?? "");
        const main = plan.map((p) => p.id).filter((id) => !/^q\d+t?$/.test(id));
        const here = main.indexOf(String(body.after ?? ""));
        const n = t.match(/(\d+)/);
        if (/pr[ée]c[ée]dente|d'avant/i.test(t)) return json(here > 0 ? { type: "ordre", ordre: "precedente", revenir: main[here - 1] } : { type: "ordre", ordre: "precedente", impossible: "On est déjà à la première étape." });
        if (/[ée]tape/i.test(t) && n) return json(Number(n[1]) - 1 <= here ? { type: "ordre", ordre: "etape", revenir: main[Number(n[1]) - 1] } : { type: "modele" });
        if (/suivante|suite/i.test(t)) return json({ type: "modele" });
        // R35: « Recommence » alone (or « depuis le début »): the step being played, from its start
        if (/^(?:on )?recommencer?(?: depuis le d[ée]but| du d[ée]but)?[\s.!]*$/i.test(t)) return json(here >= 0 ? { type: "ordre", ordre: "etape", revenir: main[here] } : { type: "modele" });
        // R25: « recommence la vallée »: asked only when nothing on the board is named so
        if (/^(?:recommence|refais|r[ée][ée]cris|redessine)\s/i.test(t)) return json(here >= 0 ? { type: "ordre", ordre: "redessiner", revenir: main[here] } : { type: "modele" });
        return json({ type: "ordre", ordre: "autre" });
      }
      if (url.endsWith("/agent") && fake.agent?.length) {
        // AG1: one turn of the agent: sentences, tools, then `fin` (one JSON a line)
        const script = fake.agent.length > 1 ? fake.agent.shift()! : fake.agent[0];
        const t0 = performance.now();
        const marks = (w.__agent = ((w.__agent as Ev[] | undefined) ?? [])) as Ev[];
        const enc = new TextEncoder();
        const replanNow = (after: string): unknown => {
          if (!fake.replan) return null;
          const at = ids.indexOf(after) + 1;
          all = [...all.slice(0, at), ...fake.replan.steps];
          ids = all.map((st) => st.id);
          plan = [...plan.slice(0, plan.findIndex((p) => p.id === after) + 1), ...fake.replan.plan];
          const cur = all.find((st) => st.id === after) as (Step & { kind?: string }) | undefined;
          const beat = typeof body.beat === "number" ? body.beat : 0; // AG1: always cut at once
          const coupe = cur ? { step: { ...cur, kind: "explain", question: undefined, overlaps: [], beats: cur.beats.slice(0, beat + 1) }, beat } : null;
          if (coupe) plan = plan.map((p) => (p.id === after ? { ...p, kind: "explain" } : p));
          return { plan, struck: [], ...(fake.replan.titre ? { titre: fake.replan.titre } : {}), ...(coupe ? { coupe } : {}), revision: 1 };
        };
        const stream = new ReadableStream<Uint8Array>({
          async start(ctrl) {
            for (const { at, line, sound } of script) {
              const wait = at - (performance.now() - t0);
              if (wait > 0) await new Promise((r) => setTimeout(r, wait));
              let out: Ev = line;
              if (sound && line.type === "phrase") out = { ...line, voice: { url: `${wav(sound)}#${String(line.text).slice(0, 12)}`, duration: sound, words: null } };
              if (line.type === "fin" && line.plan === "replan") out = { ...out, plan: replanNow(String(body.after ?? "")) };
              marks.push({ at: performance.now(), type: line.type });
              ctrl.enqueue(enc.encode(JSON.stringify(out) + "\n"));
            }
            ctrl.close();
          },
        });
        return new Response(stream, { status: 200, headers: { "content-type": "application/x-ndjson" } });
      }
      if (url.endsWith("/intervention/parole") && fake.parole?.length) {
        // V3: the speech path: the sentences first, the actions, then `fin` (one JSON a line)
        const script = fake.parole.length > 1 ? fake.parole.shift()! : fake.parole[0];
        const t0 = performance.now();
        const marks = (w.__parole = ((w.__parole as Ev[] | undefined) ?? [])) as Ev[];
        const enc = new TextEncoder();
        const stream = new ReadableStream<Uint8Array>({
          async start(ctrl) {
            for (const { at, line, sound } of script) {
              const wait = at - (performance.now() - t0);
              if (wait > 0) await new Promise((r) => setTimeout(r, wait));
              let out: Ev = line;
              if (sound && line.type === "phrase") out = { ...line, voice: { url: `${wav(sound)}#${String(line.text).slice(0, 12)}`, duration: sound, words: null } };
              if (sound && line.type === "fin" && line.fait) out = { ...line, fait: { ...(line.fait as Ev), voice: { url: `${wav(sound)}#fait`, duration: sound, words: null } } };
              marks.push({ at: performance.now(), type: line.type });
              ctrl.enqueue(enc.encode(JSON.stringify(out) + "\n"));
            }
            ctrl.close();
          },
        });
        return new Response(stream, { status: 200, headers: { "content-type": "application/x-ndjson" } });
      }
      if (url.endsWith("/intervention/flux")) {
        if (fake.handDelay) await new Promise((r) => setTimeout(r, fake.handDelay));
        // S13m: the decision streamed: the question restated, then the answer (one JSON a line)
        const dit = fake.hand ?? "Parce que le cône s'élargit vers le haut.";
        const forme = fake.formes?.shift() ?? fake.forme ?? "orale";
        const board = (body.tableau ?? []) as { id: string; type: string; texte: string }[];
        const isFormula = (b: { type: string; texte: string }) => b.type === "formule" || b.texte.includes("$");
        const shown = fake.show ? board.filter(isFormula).slice(0, 1).map((b) => b.id) : [];
        // S13zc: the plan rewritten from the step played (as `FilGenerator.replan`)
        let replanned: unknown = null;
        const rank = (w.__interventions = ((w.__interventions as number | undefined) ?? 0) + 1) as number;
        if (fake.replan && typeof body.after === "string" && (fake.replanAt === undefined || fake.replanAt === rank)) {
          const at = ids.indexOf(body.after) + 1;
          all = [...all.slice(0, at), ...fake.replan.steps];
          ids = all.map((s) => s.id);
          plan = [...plan.slice(0, plan.findIndex((p) => p.id === body.after) + 1), ...fake.replan.plan];
          const cur = all.find((st) => st.id === body.after) as (Step & { kind?: string }) | undefined;
          // R27: as `cut_step`: the step stops after the beat being said (a question step loses its question)
          const coupe = fake.replan.cut && cur ? { step: { ...cur, kind: "explain", question: undefined, overlaps: [], beats: cur.beats.slice(0, (fake.replan.cutBeat ?? cur.beats.length - 1) + 1) }, beat: fake.replan.cutBeat ?? cur.beats.length - 1 } : null;
          if (coupe) plan = plan.map((p) => (p.id === body.after ? { ...p, kind: "explain" } : p)); // as `_explained`
          replanned = { plan, struck: [], ...(fake.replan.titre ? { titre: fake.replan.titre } : {}), ...(coupe ? { coupe } : {}) };
        }
        // I2: the decision first (validated by the API), then the answer; no restated question
        const asked = fake.decisions?.length ? fake.decisions.shift() : fake.decision;
        const decision = asked === null ? undefined : { intentions: ["question_cours"], reponse: "repondre", pedagogie: "directe", reprise: replanned ? "replanifier" : "auto", actions: [], ...asked };
        const silent = decision?.reponse === "taire";
        const resumes = decision?.reprise === "auto" || decision?.reprise === "replanifier";
        const lines = [
          { type: "forme", forme },
          { type: "intervention", forme, dit: silent ? "" : dit, voice: null, suite: replanned ? "reecrire" : "garder", exchanges: 1, max: 30, montrer: shown, verifie: silent ? "" : fake.check, reprise: silent || !resumes ? "" : fake.back, plan: replanned, decision, ...(fake.extras?.length ? fake.extras.shift() : (fake.extra ?? {})) },
        ];
        return new Response(lines.map((l) => JSON.stringify(l)).join("\n") + "\n", { status: 200, headers: { "content-type": "application/x-ndjson" } });
      }
      if (url.endsWith("/main") || url.endsWith("/intervention")) {
        const dit = fake.hand ?? "Parce que le cône s'élargit vers le haut.";
        const decision = { intentions: ["question_cours"], reponse: "repondre", pedagogie: "directe", reprise: "auto", actions: [] };
        return json({ type: "intervention", forme: fake.forme ?? "orale", dit, voice: null, suite: "garder", exchanges: 1, max: 30, decision });
      }
      if (/\/api\/generation\/fil\/t1$/.test(url)) {
        // S11g: the lesson written so far, for a page loaded again
        if (fake.gone) return new Response(JSON.stringify({ detail: "Leçon inconnue ou expirée." }), { status: 404 });
        const steps = fake.raw.steps.slice(0, fake.state ?? 1);
        return json({ type: "state", id: "t1", mode: "interactif", header: fake.raw.header, steps, started: true, events: 4, voice: null, tutor: null });
      }
      if (url.endsWith("/api/generation/fil")) {
        if (fake.startStatus && fake.startBody) return json(fake.startBody, fake.startStatus);
        if (fake.startStatus) return new Response("Internal Server Error", { status: fake.startStatus });
        if (fake.refused) {
          const end = { type: "end", status: "refus", message: fake.refused };
          return new Response(`event: end\ndata: ${JSON.stringify(end)}\n\n`, { headers: { "content-type": "text/event-stream" } });
        }
        w.__filStartAt = performance.now(); // S13e: the click, for the time to the board
        const evs: Ev[] = [{ type: "session", id: fake.id ?? "t1", mode: body.fil_mode, ...(fake.tutor ? { tutor: fake.tutor } : {}), ...(fake.session ?? {}) }];
        if (fake.wait) evs.push({ type: "wait", position: fake.wait });
        if (fake.startFails) evs.push({ type: "end", status: "echec", reason: "timeout" });
        else evs.push({ type: "header", header: fake.raw.header }, { type: "step", step: fake.raw.steps[0], plan }, { type: "end", status: "valide" });
        const text = evs.map((ev) => `event: ${ev.type}\ndata: ${JSON.stringify(ev)}\n\n`).join("");
        const enc = new TextEncoder();
        if (fake.reading !== undefined) {
          // S13zg: a document read: the session at once, then (the reading over) its title, or
          // the card of the exercises found, or the card of a missing figure
          const sse = (list: Ev[]) => list.map((ev) => `event: ${ev.type}\ndata: ${JSON.stringify(ev)}\n\n`).join("");
          const picked = typeof body.exercice === "number";
          let after: Ev[] = [{ type: "lecture", lecture: body.lecture, exercice: picked ? body.exercice : 0, title: "Exercice lu", exercices: fake.found?.length ?? 1 }, ...evs.slice(1)];
          if (fake.found && !picked) after = [{ type: "choix", exercises: fake.found }, { type: "end", status: "choix" }];
          else if (fake.missing && !body.figure) after = [{ type: "figure", exercice: picked ? body.exercice : 0, figures: ["Figure 1"], message: fake.missing, voice: null }, { type: "end", status: "figure" }];
          const stream = new ReadableStream<Uint8Array>({
            async start(c) {
              c.enqueue(enc.encode(sse(evs.slice(0, 1))));
              if (fake.progress) c.enqueue(enc.encode(sse([{ type: "progression", etape: "lecture", pages: fake.progress }])));
              await new Promise((r) => setTimeout(r, picked ? 0 : fake.reading));
              if (fake.planAfterRead) {
                c.enqueue(enc.encode(sse(after.slice(0, 1))));
                await new Promise((r) => setTimeout(r, fake.planAfterRead));
                c.enqueue(enc.encode(sse(after.slice(1))));
              } else c.enqueue(enc.encode(sse(after)));
              c.close();
            },
          });
          return new Response(stream, { status: 200, headers: { "content-type": "text/event-stream" } });
        }
        if (fake.planDelay) {
          const [first, ...rest] = text.split(/(?<=\n\n)/);
          const stream = new ReadableStream<Uint8Array>({
            async start(c) {
              c.enqueue(enc.encode(first));
              await new Promise((r) => setTimeout(r, fake.planDelay));
              c.enqueue(enc.encode(rest.join("")));
              c.close();
            },
          });
          return new Response(stream, { status: 200, headers: { "content-type": "text/event-stream" } });
        }
        if (!fake.wait) return new Response(text, { status: 200, headers: { "content-type": "text/event-stream" } });
        const [first, ...rest] = text.split(/(?<=\n\n)/);
        const stream = new ReadableStream<Uint8Array>({
          async start(c) {
            c.enqueue(enc.encode(first + rest[0]));
            await new Promise((r) => (w.__filRelease = r));
            c.enqueue(enc.encode(rest.slice(1).join("")));
            c.close();
          },
        });
        return new Response(stream, { status: 200, headers: { "content-type": "text/event-stream" } });
      }
      const intervened = [...log].reverse().find((c) => c.url.endsWith("/intervention") || c.url.endsWith("/intervention/flux") || c.url.endsWith("/intervention/parole") || c.url.endsWith("/agent") || c.url.endsWith("/autrement") || c.url.endsWith("/bloc"));
      const after = String(url.endsWith("/intervention/etape") ? intervened?.body.after : body.after);
      if (url.endsWith("/intervention/etape") && fake.miniHold) {
        await new Promise<void>((r) => (w.__miniCancel = r));
        return json({ type: "stale" });
      }
      const open = (intervened?.body.etat as Ev | undefined)?.page;
      if (url.endsWith("/intervention/etape") && fake.pages && typeof open === "string" && open) {
        // R18: as `FilGenerator._ask_on_page`: on the page open, right after its last mini-step
        const root = onPage[open] ?? open;
        const id = `q${Object.keys(onPage).length + 2}`;
        const mates = plan.filter((p) => p.id === root || onPage[p.id] === root).map((p) => p.id);
        const last = mates[mates.length - 1] ?? root;
        const at = plan.findIndex((p) => p.id === last) + 1;
        plan = [...plan.slice(0, at), { id, title: "Ta question", kind: "explain", dur: 20 } as never, ...plan.slice(at)];
        onPage[id] = root;
        before[id] = before[root] ?? root;
        const step = { id, kind: "explain", beats: [{ say: "Sur la même page, je continue.", do: [{ do: "draw", el: { type: "text", id: `${id}_t`, text: `Encore : la réponse ${id}.` } }] }] };
        return json({ type: "step", step, plan, page: root, ...(last !== after ? { apres: last } : {}) });
      }
      if (url.endsWith("/question") || url.endsWith("/intervention/etape")) {
        const id = "q1";
        before[id] = after;
        const at = plan.findIndex((p) => p.id === after) + 1;
        plan = [...plan.slice(0, at), { id, title: "Ta question", kind: "explain", dur: 20 } as never, ...plan.slice(at)];
        const other = !!intervened?.url.endsWith("/autrement") && url.endsWith("/intervention/etape");
        if (other) plan = plan.map((p) => (p.id === id ? { ...p, title: "Autrement" } : p));
        if (intervened?.url.endsWith("/bloc")) plan = plan.map((p) => (p.id === id ? { ...p, title: "Montre un exemple" } : p));
        const extra = Array.from({ length: Math.max(0, (fake.miniBeats ?? 1) - 1) }, (_, i) => ({ say: `Et encore un point, le numéro ${i + 2}.`, do: [{ do: "draw", el: { type: "text", id: `q1_t${i + 2}`, text: `Point ${i + 2} : la pente compte.` } }] }));
        const step = { id, kind: "explain", beats: [{ say: "Bonne question : voici pourquoi.", do: (fake.miniDo as never[] | undefined) ?? [{ do: "draw", el: { type: "text", id: "q1_t", text: "Ta question : on regarde la pente." } }] }, ...extra] };
        // A2: the answer ends on a question (the check decided): the lesson waits for the student
        if (fake.miniCheck) step.beats.push({ say: fake.miniCheck, do: [{ do: "draw", el: { type: "text", id: "q1_c", text: "Clair ?" } }] });
        // S13b: « Autrement » cuts the step being played after its beat
        const cur = fake.raw.steps.find((st) => st.id === after) as { id: string; kind: string; beats: unknown[] } | undefined;
        const beat = intervened?.body.beat;
        const board = !!fake.cutForBoard && (!!intervened?.url.endsWith("/intervention/flux") || !!intervened?.url.endsWith("/intervention/parole"));
        if ((other || board) && cur && typeof beat === "number" && cur.kind === "explain" && beat < cur.beats.length - 1) {
          // S13c: as the API: an overlap goes with the part drawing its elements
          const later = new Set<string>();
          const walk = (n: unknown): void => {
            if (Array.isArray(n)) n.forEach(walk);
            else if (n && typeof n === "object") {
              const o = n as Record<string, unknown>;
              if (typeof o.id === "string" && "type" in o) later.add(o.id);
              Object.values(o).forEach(walk);
            }
          };
          (cur.beats.slice(beat + 1) as { do?: { do?: string; el?: unknown }[] }[]).forEach((b) => (b.do ?? []).forEach((a) => a.do === "draw" && walk(a.el)));
          const ovs = ((cur as { overlaps?: { ids: string[] }[] }).overlaps ?? []);
          const late = (o: { ids: string[] }) => o.ids.some((r) => later.has(r.split(".")[0]));
          const tail = { ...cur, id: "q1t", beats: cur.beats.slice(beat + 1), overlaps: ovs.filter(late) };
          before.q1t = after;
          const at2 = plan.findIndex((p) => p.id === id) + 1;
          plan = [...plan.slice(0, at2), { id: "q1t", title: "Suite", kind: "explain", dur: 10 } as never, ...plan.slice(at2)];
          return json({ type: "step", step, plan, ...(fake.ancre ? { ancre: fake.ancre } : {}), split: { head: { ...cur, beats: cur.beats.slice(0, beat + 1), overlaps: ovs.filter((o) => !late(o)) }, tail, beat } });
        }
        return json({ type: "step", step, plan, ...(fake.ancre ? { ancre: fake.ancre } : {}) });
      }
      if (fake.modeRefused && body.mode) return json({ type: "error", status: 422, reason: `'${after}' is not the step being played` });
      if (fake.holdAfter === after) await new Promise((r) => (w.__filRelease = r));
      if (fake.suiteDelay?.[after]) await new Promise((r) => setTimeout(r, fake.suiteDelay![after]));
      if (url.endsWith("/suite")) {
        const asked = (w.__suiteAt ??= {}) as Record<string, number>; // R42: when each step was first asked
        asked[after] ??= Math.round(performance.now());
      }
      if (fake.stepDelay && url.endsWith("/suite") && !fake.suiteDelay?.[after]) {
        // R42: the API writes a step once (12-15 s); a later call waits for it, plus the take-up
        const ready = (w.__readyAt ??= {}) as Record<string, number>;
        const first = ready[after] === undefined;
        if (first) ready[after] = performance.now() + fake.stepDelay;
        const wait = Math.max(0, ready[after] - performance.now()) + (first ? 0 : fake.suiteAgain ?? 0);
        if (wait > 0) await new Promise((r) => setTimeout(r, wait));
      }
      if (fake.failAfter === after && failed < (fake.failTimes ?? 2)) {
        failed += 1;
        if (fake.failStatus) return new Response("Internal Server Error", { status: fake.failStatus });
        return json({ type: "error", reason: "step refused after the repairs" });
      }
      const from = before[after] ?? after;
      const next = ids[ids.indexOf(from) + 1];
      if (!next) return json({ type: "end", ...stampOf() });
      const events = (body.events ?? []) as Ev[];
      const wrong = events.some((e) => e.step === after && (e.correct === false || e.kind === "ne_sais_pas"));
      if (wrong && fake.rewrite?.[after]) return json({ type: "step", step: fake.rewrite[after], plan, rewritten: true, discarded: 1, ...stampOf() });
      return json({ type: "step", step: all[ids.indexOf(next)], plan, rewritten: false, discarded: 0, ...stampOf() });
    };
  }, fake);
}

export const calls = async (page: Page) =>
  (await page.evaluate(() => (window as unknown as { __fil: { url: string; body: Ev; signal?: AbortSignal }[] }).__fil.map((c) => ({ url: c.url, body: c.body, aborted: !!c.signal?.aborted })))).map((c) => ({
    aborted: c.aborted, // S13v: a call prepared from the provisional words, then dropped
    kind: c.body.cancel ? "annuler" : c.url.endsWith("/intervention/flux") || c.url.endsWith("/intervention/parole") || c.url.endsWith("/agent") ? "intervention" : (["question", "suite", "reponse", "main", "intervention", "etape", "transcrire", "autrement", "bloc", "ordre", "entrainement", "correction"].find((k) => c.url.endsWith(`/${k}`)) ?? "start"),
    ...c.body,
  })) as (Ev & { kind: string; after?: string; events?: Ev[] })[];
export const release = (page: Page) => page.evaluate(() => (window as unknown as { __filRelease: () => void }).__filRelease());

export async function reservoir(page: Page): Promise<Raw> {
  const res = await page.request.get(`${API}/scenario/exemples/reservoir`);
  return (await res.json()) as Raw;
}


/** The lesson starts by itself (the « Lancer la leçon » button is gone): waits for it. Still
 * clicks the old button if a page shows one. */
export async function begin(page: Page): Promise<void> {
  const button = page.locator('[data-action="start"]');
  await expect(button.or(page.locator(".lesson-frame[data-started]")).first()).toBeVisible({ timeout: 60_000 });
  if (await button.isVisible()) await button.click();
}
