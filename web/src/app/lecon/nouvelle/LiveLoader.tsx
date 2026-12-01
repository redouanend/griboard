"use client";
// Live generation (S08h): /lecon/nouvelle?enonce=…&mode=…&niveau=…&arrets=… asks the API for a
// lesson (POST /generation/lecon, server-sent events), prepares the steps received so far
// (/scenario/preparer?partiel=1) and plays them while the next ones are written: the lesson
// waits on « Visualisation… » when the next beat has not come yet. ?vitesse= (tests).
// S08j: without a statement, a small form (statement, mode, level, stops) starts the lesson;
// a lesson that stopped early offers « Réessayer la suite » (a new stream from the missing step,
// `resume`) or « Terminer la leçon ».
import dynamic from "next/dynamic";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";

import { clearWidths, loadFonts } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import {
  failureText, LIVE_START, liveQuery, liveReducer, liveRequest, partialScenario, readEvents, stoppedEarly, type LiveRequest,
} from "@/lib/lesson/live";
import type { Scenario } from "@/lib/scenario/types";

import "@/lib/board/fonts.css";

const LessonScreen = dynamic(() => import("@/lib/lesson/LessonScreen").then((m) => m.LessonScreen), { ssr: false });

type Ready = Prepared & { scenario: Scenario };

export function LiveLoader() {
  const [live, dispatch] = useReducer(liveReducer, LIVE_START);
  const [prepared, setPrepared] = useState<Ready | null>(null);
  const [error, setError] = useState("");
  const params = useSearchParams();
  const req = useMemo(() => liveRequest(new URLSearchParams(params.toString())), [params]);
  const v = Number(params.get("vitesse"));
  const speed = Number.isFinite(v) && v > 0 ? v : undefined;
  const [finished, setFinished] = useState(false); // « Terminer la leçon » after a stop
  const started = useRef(false); // one request, even when React runs the effect twice (dev)
  const request = useRef<LiveRequest | null>(null);
  // preparations are numbered: an older answer that comes after a newer one is dropped
  const asked = useRef(0);
  const applied = useRef(0);

  /** One stream of the API; `retry`: its failures end the stream (the stop card comes back). */
  const stream = useCallback(async (body: object, retry: boolean) => {
    try {
      const [res] = await Promise.all([
        fetch("/api/generation/lecon", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(body),
        }),
        loadFonts().then(clearWidths),
      ]);
      if (res.status === 409) throw new Error(failureText("busy"));
      if (!res.ok || !res.body) throw new Error(`erreur ${res.status}`);
      for await (const ev of readEvents(res.body)) dispatch(ev);
    } catch (e) {
      if (retry) dispatch({ type: "end", status: "echec", reason: (e as Error).message });
      else setError((e as Error).message);
    }
  }, []);

  useEffect(() => {
    if (!req || started.current) return;
    started.current = true;
    request.current = req;
    void stream(req, false);
  }, [req, stream]);

  // each new step: the lesson received so far is prepared again (layout of the notebook)
  useEffect(() => {
    const scenario = partialScenario(live);
    if (!scenario) return;
    const seq = ++asked.current;
    (async () => {
      try {
        const res = await fetch("/api/scenario/preparer?partiel=1", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(scenario),
        });
        const body = await res.json();
        if (!res.ok || !body.scenario || !body.layout) throw new Error(body.detail ?? `erreur ${res.status}`);
        if (seq <= applied.current) return;
        applied.current = seq;
        setPrepared(body);
      } catch (e) {
        if (!applied.current) setError((e as Error).message);
      }
    })();
  }, [live]);

  const stopped = stoppedEarly(live) && !finished;
  const retry = () => {
    const req = request.current;
    if (!req || !live.header) return;
    dispatch({ type: "retry" });
    void stream({ ...req, resume: { header: live.header, steps: live.steps } }, true);
  };

  if (!req) return <LiveForm />;
  const failed = live.done && live.status === "echec" && !prepared;
  if (error || failed) {
    return (
      <p className="lesson-loading" role="alert" data-testid="live-error">
        {error || failureText(live.reason)}
      </p>
    );
  }
  if (!prepared) {
    return (
      <p className="lesson-loading" role="status" data-testid="live-waiting">
        {live.position ? `Le tuteur termine d'autres leçons (place ${live.position})…` : "Le tuteur prépare ta leçon…"}
      </p>
    );
  }
  // the lesson ends after its last step only once that step is prepared; a lesson that
  // stopped early waits on its card until the student chooses
  const done = live.done && !stopped && prepared.scenario.steps.length >= live.steps.length;
  return (
    <LessonScreen name="nouvelle" prepared={prepared} testSpeed={speed}
      live={{ done, stopped, onRetry: retry, onFinish: () => setFinished(true) }} />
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
  const [req, setReq] = useState<LiveRequest>({ statement: "", mode: "exercise", level: "lycée", stops: "guide" });
  const set = <K extends keyof LiveRequest>(k: K, v: LiveRequest[K]) => setReq((r) => ({ ...r, [k]: v }));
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
        <button type="submit" className="live-go" data-action="live-start" disabled={!req.statement.trim()}>Lancer la leçon</button>
      </form>
    </main>
  );
}
