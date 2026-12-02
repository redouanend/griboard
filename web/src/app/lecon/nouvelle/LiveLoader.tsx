"use client";
// Lesson « au fil » (S08k2): /lecon/nouvelle?enonce=…&mode=…&niveau=…&arrets=…&deroule=…
// asks the API for the header and step 1 (POST /generation/fil, server-sent events), then for
// each next step when a step starts playing (POST …/suite, one step ahead), again after the
// student's answer (the step may come back rewritten), and for a mini-step when the student
// asks a question (POST …/question). Every change is prepared (/scenario/preparer?partiel=1,
// with the solutions not shown: no hole in the notebook); the lesson waits on
// « Visualisation… » when the next step is not there yet. ?vitesse= (tests).
// S08j: without a statement, a small form starts the lesson; a step that could not be written
// offers « Réessayer la suite » or « Terminer la leçon ».
// S11c: with the « Voix » setting on, the voice of each step is fetched as soon as the step
// comes (GET …/voix/{step}, the API says it in background); a step whose voice is not there
// yet waits on the same « Visualisation… » as a step not written yet. The setting is sent at
// the start and with each /suite (off: the API says nothing more).
// S11d: the tutor of the settings is sent at the start (`tuteur`). While step 1 is written, the
// tutor says « Voyons ça… » and the statement (shown on a sticky note), then the plan once the
// header came (GET …/voix/_debut, …/voix/_plan); step 1 follows by itself after it. Another
// tutor in the settings: POST …/tuteur, the steps not begun are asked their voice again. The
// short phrases (relances) are said at the moments of the player, in the tutor's voice.
import dynamic from "next/dynamic";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";

import { clearWidths, loadFonts } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import {
  FIL_START, filAnswer, filDone, filReducer, filScenario, playable, type FilAction, type FilEvent, type FilMode,
} from "@/lib/lesson/fil";
import { failureText, liveQuery, liveRequest, readEvents, type LiveRequest } from "@/lib/lesson/live";
import { loadSettings, preparerUrl, saveSettings } from "@/lib/lesson/settings";
import { TutorCards } from "@/lib/lesson/TutorCards";
import { clipsOf, phraseUrl, playPhrase, RelancePicker, startOver, type Situation, type Tutor } from "@/lib/lesson/tutors";
import { readStepVoice, stepSig, voicedSteps, STEP_PAUSE, VOICE_PAUSE, type StepVoice } from "@/lib/lesson/voice";
import type { Scenario } from "@/lib/scenario/types";

import "@/lib/board/fonts.css";

const RELANCE_WAIT_MS = 3000; // S11e: longest wait for a relance (the lesson waits for it)

const LessonScreen = dynamic(() => import("@/lib/lesson/LessonScreen").then((m) => m.LessonScreen), { ssr: false });

type Ready = Prepared & { scenario: Scenario; rev: number };

async function post(url: string, body: object): Promise<Record<string, unknown>> {
  const res = await fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  const out = (await res.json().catch(() => ({}))) as Record<string, unknown>;
  if (!res.ok) return { type: "error", reason: String(out.detail ?? `erreur ${res.status}`) };
  return out;
}

export function LiveLoader() {
  const [fil, dispatch] = useReducer(filReducer, FIL_START);
  const [prepared, setPrepared] = useState<Ready | null>(null);
  const [error, setError] = useState("");
  const params = useSearchParams();
  const req = useMemo(() => liveRequest(new URLSearchParams(params.toString())), [params]);
  const v = Number(params.get("vitesse"));
  const speed = Number.isFinite(v) && v > 0 ? v : undefined;
  const [finished, setFinished] = useState(false); // « Terminer la leçon » after a stop
  const [prepFailed, setPrepFailed] = useState(false); // S08l: a later preparation failed
  // S08n: the student's board font, the notebook's lines are cut with it (read in the browser)
  const [font, setFont] = useState<string | null>(null);
  useEffect(() => {
    Promise.resolve(loadSettings(window.localStorage)).then((s) => setFont(s.font));
  }, []);
  const wait = Number(params.get("attente")); // tests: the stall delay (ms)
  const stallMs = Number.isFinite(wait) && wait > 0 ? wait : undefined;
  const started = useRef(false); // one request, even when React runs the effect twice (dev)
  // preparations are numbered: an older answer that comes after a newer one is dropped
  const asked = useRef(0);
  const applied = useRef(0);
  // what the calls need now (callbacks of the player keep their first closure)
  const now = useRef(fil);
  useEffect(() => {
    now.current = fil;
  }, [fil]);
  const events = useRef<FilEvent[]>([]);
  const playing = useRef(""); // the step being played (the API writes the one after it)
  const begun = useRef(new Set<string>());
  const calls = useRef(0);
  const latest = useRef(new Map<string, number>());
  // S11c: the voice of the steps (by id), the texts each was asked for, the setting
  const [voices, setVoices] = useState<ReadonlyMap<string, StepVoice | "none">>(new Map());
  const [voicePause, setVoicePause] = useState(VOICE_PAUSE);
  const [voiceStepPause, setVoiceStepPause] = useState(STEP_PAUSE);
  const [voiceOn, setVoiceOn] = useState(true);
  const voiceRef = useRef(true);
  const askedVoice = useRef(new Map<string, string>());
  // S11d: the tutor, the spoken start, the relances
  const tutorRef = useRef("");
  const [tutor, setTutor] = useState<Tutor | null>(null);
  const [voiceGen, setVoiceGen] = useState(0); // another tutor: the voices are asked again
  const [intro, setIntro] = useState({ debut: false, plan: false, header: false, played: false, text: "" });
  const [header] = useState(() => {
    let open = () => undefined as void;
    const came = new Promise<void>((r) => (open = r));
    return { came, open };
  });
  const audio = useRef<HTMLAudioElement | null>(null);
  const picker = useRef(new RelancePicker());

  /** « Voyons ça… » and the statement, then the plan once the header came (S11d). */
  const runIntro = useCallback(async (id: string) => {
    audio.current ??= typeof Audio === "undefined" ? null : new Audio();
    const a = audio.current;
    const part = async (name: string) => {
      const res = await fetch(`/api/generation/fil/${id}/voix/${name}`).catch(() => null);
      return clipsOf(res && res.ok ? await res.json().catch(() => null) : null);
    };
    let played = false;
    try {
      for (const clip of a ? await part("_debut") : []) {
        setIntro((s) => ({ ...s, text: clip.text }));
        if (!(await playPhrase(a!, clip.url))) throw new Error("refused"); // no gesture: silent start
        played = true;
      }
      setIntro((s) => ({ ...s, debut: true, played }));
      await header.came;
      for (const clip of a && played ? await part("_plan") : []) {
        setIntro((s) => ({ ...s, text: clip.text }));
        await playPhrase(a!, clip.url);
      }
    } catch {
      // nothing more is said: the lesson goes on without the start
    }
    setIntro((s) => ({ ...s, debut: true, plan: true, played, text: "" }));
  }, [header]);

  useEffect(() => {
    if (!req || started.current) return;
    started.current = true;
    const settings = loadSettings(window.localStorage);
    voiceRef.current = settings.voice;
    tutorRef.current = settings.tutor;
    setVoiceOn(voiceRef.current);
    if (!settings.voice) setIntro((s) => ({ ...s, debut: true, plan: true }));
    (async () => {
      try {
        const [res] = await Promise.all([
          fetch("/api/generation/fil", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ statement: req.statement, mode: req.mode, level: req.level, stops: req.stops, fil_mode: req.deroule, voix_active: voiceRef.current, tuteur: tutorRef.current || undefined }),
          }),
          loadFonts().then(clearWidths),
        ]);
        if (res.status === 409) throw new Error(failureText("busy"));
        if (!res.ok || !res.body) throw new Error(`erreur ${res.status}`);
        dispatch({ type: "mode", mode: req.deroule });
        for await (const ev of readEvents(res.body)) {
          const pause = (ev as { voice?: { pause?: unknown } }).voice?.pause;
          const type = (ev as { type: string }).type;
          if (type === "session" && typeof pause === "number") setVoicePause(pause);
          const stepPause = (ev as { voice?: { step_pause?: unknown } }).voice?.step_pause;
          if (type === "session" && typeof stepPause === "number") setVoiceStepPause(stepPause);
          if (type === "session") {
            const got = (ev as { tutor?: Tutor }).tutor;
            if (got?.id) {
              tutorRef.current = got.id;
              setTutor(got);
            }
            if (voiceRef.current) void runIntro(String((ev as { id?: unknown }).id ?? ""));
          }
          if (type === "header") {
            setIntro((s) => ({ ...s, header: true }));
            header.open();
          }
          dispatch(ev as unknown as FilAction);
        }
      } catch (e) {
        setError((e as Error).message);
      }
    })();
  }, [req, runIntro, header]);

  /** The step after `after` (`mode`: the student changed it), or a mini-step for `question`. */
  const call = useCallback(async (after: string, hold: boolean, extra: { mode?: FilMode; question?: string } = {}) => {
    const id = now.current.id;
    if (!id || !after) return;
    dispatch({ type: "ask", at: after, hold });
    const seq = ++calls.current;
    latest.current.set(after, seq); // an older answer about `after` is out of date
    const kind = extra.question ? "question" : "suite";
    const body = extra.question
      ? { after, text: extra.question, events: events.current }
      : { after, events: events.current, voix_active: voiceRef.current, ...(extra.mode ? { mode: extra.mode } : {}) };
    try {
      const out = await post(`/api/generation/fil/${id}/${kind}`, body);
      dispatch(filAnswer(kind, after, out, hold, latest.current.get(after) !== seq));
    } catch (e) {
      dispatch({ type: "failed", reason: (e as Error).message, hold });
    }
  }, []);

  // S11c: the voice of each step received (again when the step was written again)
  const sigs = useMemo(() => new Map(fil.steps.map((st) => [st.id, stepSig(st)])), [fil.steps]);
  useEffect(() => {
    if (!voiceOn || !fil.id) return;
    for (const [stepId, sig] of sigs) {
      if (askedVoice.current.get(stepId) === sig) continue;
      askedVoice.current.set(stepId, sig);
      (async () => {
        let got: StepVoice | "none" = "none"; // a failure: the step plays without sound
        try {
          const res = await fetch(`/api/generation/fil/${fil.id}/voix/${encodeURIComponent(stepId)}`);
          if (res.ok) got = readStepVoice(await res.json(), sig);
        } catch {
          // network error: no sound for this step, the lesson goes on
        }
        if (askedVoice.current.get(stepId) !== sig) return; // written again meanwhile
        setVoices((m) => new Map(m).set(stepId, got));
      })();
    }
  }, [sigs, voiceOn, fil.id, voiceGen]);

  // each change: the lesson received so far is prepared again, on what was played
  useEffect(() => {
    const scenario = filScenario(fil);
    if (!scenario || !font) return;
    const seq = ++asked.current;
    const rev = fil.rev;
    (async () => {
      try {
        const res = await fetch(preparerUrl(font, true), {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(scenario),
        });
        const body = await res.json();
        if (!res.ok || !body.scenario || !body.layout) throw new Error(body.detail ?? `erreur ${res.status}`);
        if (seq <= applied.current) return;
        applied.current = seq;
        setPrepared({ ...body, rev });
        setPrepFailed(false);
      } catch (e) {
        if (!applied.current) setError((e as Error).message);
        else if (seq === asked.current) setPrepFailed(true); // the lesson may wait for it
      }
    })();
  }, [fil.rev, font]); // eslint-disable-line react-hooks/exhaustive-deps -- the steps of this revision

  /** S11d: another tutor during the lesson: its voice for the steps not begun yet. */
  const changeTutor = async (id: string) => {
    const lesson = now.current.id;
    if (!lesson || !id || id === tutorRef.current) return;
    tutorRef.current = id;
    const out = await post(`/api/generation/fil/${lesson}/tuteur`, { tuteur: id });
    const got = (out as { tutor?: Tutor }).tutor;
    if (got?.id) setTutor(got);
    for (const stepId of [...askedVoice.current.keys()]) if (!begun.current.has(stepId)) askedVoice.current.delete(stepId);
    setVoiceGen((g) => g + 1);
  };
  /** S11d: a short phrase of the tutor, in its voice (cached; said at once when missing). */
  const relance = async (situation: Situation) => {
    if (!voiceRef.current || !tutor) return;
    const key = picker.current.key(tutor, situation);
    if (!key) return;
    // S11e: the lesson waits for the phrase; a phrase that does not come soon is not said
    const res = await fetch(phraseUrl(tutor.id, key), { signal: AbortSignal.timeout(RELANCE_WAIT_MS) }).catch(() => null);
    const body = (res && res.ok ? await res.json().catch(() => null) : null) as { url?: unknown } | null;
    audio.current ??= typeof Audio === "undefined" ? null : new Audio();
    if (audio.current && typeof body?.url === "string") await playPhrase(audio.current, body.url);
  };

  const fail = fil.started && fil.status === "echec" && !prepared;
  if (!req) return <LiveForm />;
  if (error || fail) {
    return (
      <p className="lesson-loading" role="alert" data-testid="live-error">
        {error || failureText(fil.reason)}
      </p>
    );
  }
  const introOver = startOver(intro);
  if (!prepared || !introOver) {
    const waiting = (
      <p className="lesson-loading" role="status" data-testid="live-waiting">
        {fil.position ? `Le tuteur termine d'autres leçons (place ${fil.position})…` : "Le tuteur prépare ta leçon…"}
      </p>
    );
    if (!voiceOn || !fil.id) return waiting;
    // S11d: the statement on a sticky note while the tutor reads it
    return (
      <main className="live-intro" data-testid="live-intro">
        <div className="live-fiche">{req.statement}</div>
        <p className="live-said" data-testid="live-said" aria-live="polite">{intro.text}</p>
        {waiting}
      </main>
    );
  }
  const n = prepared.scenario.steps.length;
  const stopped = (!!fil.error || prepFailed) && !finished;
  const done = finished || filDone(fil, n, prepared.rev);
  const filPlayable = finished ? n : playable(fil, n, prepared.rev);
  const said = voiceOn ? voicedSteps(prepared.scenario.steps, voices, sigs) : n;
  return (
    <LessonScreen name="nouvelle" prepared={prepared} testSpeed={speed} onFont={setFont}
      live={{
        done: done && said >= n, stopped, playable: Math.min(filPlayable, said),
        voices: voiceOn ? voices : undefined,
        voicePause,
        voiceStepPause,
        autoStart: intro.played,
        onTutor: (id) => void changeTutor(id),
        onRelance: (s) => relance(s),
        onVoice: (on) => {
          voiceRef.current = on;
          setVoiceOn(on);
        },
        stallMs,
        onRetry: () => {
          setPrepFailed(false);
          void call(playing.current, true);
        },
        onFinish: () => setFinished(true),
        mode: fil.mode,
        onMode: (mode) => {
          dispatch({ type: "mode", mode });
          void call(playing.current, true, { mode });
        },
        onStepStart: (stepId) => {
          playing.current = stepId;
          if (begun.current.has(stepId)) return;
          begun.current.add(stepId);
          void call(stepId, false);
        },
        onEvent: (ev) => {
          events.current = [...events.current, ev];
        },
        onDecide: (stepId, shown) => {
          if (shown) events.current = [...events.current, { step: stepId, kind: "solution" }];
          dispatch({ type: "decided", step: stepId, shown });
          void call(stepId, true);
        },
        onAsk: (text) => {
          const at = playing.current;
          void call(at, true, { question: text }); // the API adds the question to the events
          events.current = [...events.current, { step: at, kind: "question", text }];
        },
      }} />
  );
}

const MODES: { value: LiveRequest["mode"]; label: string }[] = [
  { value: "exercise", label: "Mon exercice" },
  { value: "notion", label: "Une notion" },
  { value: "exam", label: "Mon examen" },
];

/** S08j: the small form of /lecon/nouvelle without parameters (the real home page comes later). */
function LiveForm() {
  const router = useRouter();
  const [req, setReq] = useState<LiveRequest>({ statement: "", mode: "exercise", level: "lycée", stops: "guide", deroule: "interactif" });
  const set = <K extends keyof LiveRequest>(k: K, v: LiveRequest[K]) => setReq((r) => ({ ...r, [k]: v }));
  const [tutorId, setTutorId] = useState(() => (typeof window === "undefined" ? "" : loadSettings(window.localStorage).tutor));
  const pickTutor = (id: string) => {
    setTutorId(id);
    saveSettings(window.localStorage, { ...loadSettings(window.localStorage), tutor: id });
  };
  return (
    <main className="live-form-page">
      <form className="live-form" data-testid="live-form" onSubmit={(e) => {
        e.preventDefault();
        if (!req.statement.trim()) return;
        router.push(`/lecon/nouvelle?${liveQuery(req)}`);
      }}>
        <h1>Nouvelle leçon</h1>
        <fieldset className="live-modes">
          <legend>Mode</legend>
          {MODES.map((m) => (
            <label key={m.value} className={req.mode === m.value ? "on" : ""}>
              <input type="radio" name="mode" value={m.value} checked={req.mode === m.value} onChange={() => set("mode", m.value)} />
              {m.label}
            </label>
          ))}
        </fieldset>
        <label className="live-field">
          {req.mode === "notion" ? "La notion à expliquer" : "L'énoncé"}
          <textarea name="enonce" rows={7} required maxLength={20000} value={req.statement}
            placeholder={req.mode === "notion" ? "Par exemple : la dérivée d'une fonction composée" : "Colle ou écris ton exercice ici"}
            onChange={(e) => set("statement", e.target.value)} />
        </label>
        <label className="live-field small">
          Niveau
          <input name="niveau" list="live-levels" maxLength={40} value={req.level} onChange={(e) => set("level", e.target.value)} />
          <datalist id="live-levels">
            {["lycée", "terminale", "L1", "L2", "L3", "prépa", "master"].map((l) => <option key={l} value={l} />)}
          </datalist>
        </label>
        {req.mode === "exercise" && (
          <fieldset className="live-modes">
            <legend>Arrêts</legend>
            <label className={req.stops === "guide" ? "on" : ""}>
              <input type="radio" name="arrets" value="guide" checked={req.stops === "guide"} onChange={() => set("stops", "guide")} />
              Guide-moi <span>(un arrêt à chaque étape)</span>
            </label>
            <label className={req.stops === "explique" ? "on" : ""}>
              <input type="radio" name="arrets" value="explique" checked={req.stops === "explique"} onChange={() => set("stops", "explique")} />
              Explique-moi <span>(2 à 4 arrêts)</span>
            </label>
          </fieldset>
        )}
        <fieldset className="live-modes">
          <legend>Déroulé</legend>
          <label className={req.deroule === "interactif" ? "on" : ""}>
            <input type="radio" name="deroule" value="interactif" checked={req.deroule === "interactif"} onChange={() => set("deroule", "interactif")} />
            Interactif <span>(je réponds aux questions)</span>
          </label>
          <label className={req.deroule === "expose" ? "on" : ""}>
            <input type="radio" name="deroule" value="expose" checked={req.deroule === "expose"} onChange={() => set("deroule", "expose")} />
            Exposé <span>(sans arrêt)</span>
          </label>
        </fieldset>
        <TutorCards value={tutorId} onChange={pickTutor} />
        <button type="submit" className="live-go" data-action="live-start" disabled={!req.statement.trim()}>Lancer la leçon</button>
      </form>
    </main>
  );
}
