"use client";
// A3: the page of the recap of a lesson. The recap kept with the lesson is shown at once (no
// call); else it is made now (one short call, ≈ 10 s) behind a waiting screen that says what
// is being prepared. The essential in 4 points, the quiz (corrected at once with a sentence
// of explanation, a missed question asked again at the end), the 5 memory cards (« Mélanger »).
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import {
  loadRecap,
  quizDone,
  quizNext,
  quizPick,
  quizRetry,
  quizStart,
  RECAP_STAGES,
  recapStage,
  shuffled,
  type Recap,
} from "@/lib/fin/fin";
import { GribouFigure } from "@/lib/lesson/GribouFigure";

import "./fin.css";

type View = { kind: "wait" } | { kind: "error"; message: string; retry: boolean } | { kind: "ready"; title: string; recap: Recap };

export function RecapView({ lesson }: { lesson: string }) {
  const [view, setView] = useState<View>({ kind: "wait" });
  const [attempt, setAttempt] = useState(0);
  const [waited, setWaited] = useState(0);
  useEffect(() => {
    let gone = false;
    const t0 = Date.now();
    const tick = window.setInterval(() => setWaited(Date.now() - t0), 500);
    void (async () => {
      let out = await loadRecap(lesson, false);
      if (!out.ok && out.status === 404) out = await loadRecap(lesson, true);
      if (gone) return;
      if (out.ok) setView({ kind: "ready", title: out.title, recap: out.recap });
      else setView({ kind: "error", message: out.message, retry: out.status !== 404 && out.status !== 410 });
    })().finally(() => window.clearInterval(tick));
    return () => {
      gone = true;
      window.clearInterval(tick);
    };
  }, [lesson, attempt]);
  const router = useRouter();
  const back = () => {
    if (window.history.length > 1) router.back();
    else router.push("/tableaux");
  };
  return (
    <div className="recap-page">
      <main className="recap-main" data-testid="recap" data-state={view.kind}>
        <button type="button" className="recap-back" data-action="recap-back" onClick={back}>← Revenir au tableau</button>
        {view.kind === "wait" && <Waiting ms={waited} />}
        {view.kind === "error" && (
          <section className="recap-section" role="alert" data-testid="recap-error">
            <p>{view.message}</p>
            {view.retry && (
              <button type="button" className="recap-retry" data-action="recap-retry" onClick={() => {
                setView({ kind: "wait" });
                setWaited(0);
                setAttempt((a) => a + 1);
              }}>Réessayer</button>
            )}
          </section>
        )}
        {view.kind === "ready" && <Ready title={view.title} recap={view.recap} />}
      </main>
    </div>
  );
}

function Waiting({ ms }: { ms: number }) {
  const now = recapStage(ms);
  return (
    <section className="recap-section recap-wait" data-testid="recap-wait" aria-live="polite">
      <GribouFigure mood="" pose="think" />
      <h1>Ton récap arrive</h1>
      <p>Encore quelques secondes…</p>
      <ol>
        {RECAP_STAGES.map((s, i) => (
          <li key={s} data-state={i < now ? "done" : i === now ? "now" : "next"}>{i < now ? "✓ " : ""}{s}</li>
        ))}
      </ol>
    </section>
  );
}

function Ready({ title, recap }: { title: string; recap: Recap }) {
  return (
    <>
      <div className="recap-head">
        <GribouFigure mood="happy" pose="clap" />
        <h1>Ton récap</h1>
      </div>
      {title && <p className="recap-sub" data-testid="recap-title">{title}</p>}
      <section className="recap-section recap-postit" data-testid="recap-essentiel">
        <h2>L&apos;essentiel</h2>
        <ul className="recap-points">
          {recap.essentiel.map((p, i) => <li key={i}>{p}</li>)}
        </ul>
      </section>
      <Quiz recap={recap} />
      <Cards recap={recap} />
    </>
  );
}

function Quiz({ recap }: { recap: Recap }) {
  const [state, setState] = useState(() => quizStart(recap.quiz.length));
  const total = recap.quiz.length;
  if (quizDone(state)) {
    return (
      <section className="recap-section" data-testid="quiz" data-done="1">
        <h2>Quiz</h2>
        <div className="quiz-done">
          {/* Gribou congratulates */}
          <GribouFigure mood="happy" pose={state.right === total ? "clap" : ""} />
          <p data-testid="quiz-score">
            {state.right === total ? "Sans faute : Gribou applaudit !" : `${state.right} sur ${total} du premier coup.`}
            {state.missed.length > 0 && " Et tu as repris celles qui coinçaient : bravo."}
          </p>
        </div>
        <button type="button" className="quiz-next" data-action="quiz-again" onClick={() => setState(quizStart(total))}>Refaire le quiz</button>
      </section>
    );
  }
  const index = state.order[state.at];
  const q = recap.quiz[index];
  const answered = state.picked !== null;
  const good = answered && state.picked === q.bonne;
  return (
    <section className="recap-section" data-testid="quiz" data-question={index}>
      <h2>Quiz</h2>
      <p className="quiz-count">Question {Math.min(state.at + 1, total)}{state.at < total ? ` sur ${total}` : ""}</p>
      {quizRetry(state) && <p className="quiz-retry" data-testid="quiz-retry">On réessaie celle-ci.</p>}
      <p className="quiz-q">{q.question}</p>
      <div className="quiz-choices">
        {q.choix.map((c, i) => {
          const mark = !answered ? undefined : i === q.bonne ? "right" : i === state.picked ? "wrong" : undefined;
          return (
            <button key={i} type="button" className="quiz-choice" data-choice={i} data-state={mark} disabled={answered}
              onClick={() => setState((s) => quizPick(s, recap.quiz, i))}>{c}</button>
          );
        })}
      </div>
      {answered && (
        <div className="quiz-feedback" role="status" data-testid="quiz-feedback" data-good={good ? "1" : "0"}>
          <p><b>{good ? "Juste !" : "Pas tout à fait."}</b>{q.explication}</p>
          <button type="button" className="quiz-next" data-action="quiz-next" onClick={() => setState(quizNext)}>
            {state.at + 1 < state.order.length ? "Question suivante" : "Voir mon résultat"}
          </button>
        </div>
      )}
    </section>
  );
}

function Cards({ recap }: { recap: Recap }) {
  const start = useMemo(() => recap.cartes.map((_, i) => i), [recap]);
  const [order, setOrder] = useState(start);
  const [flipped, setFlipped] = useState<Set<number>>(new Set());
  return (
    <section className="recap-section" data-testid="cards">
      <h2>Cartes mémoire</h2>
      <div className="cards">
        {order.map((i) => {
          const verso = flipped.has(i);
          const c = recap.cartes[i];
          return (
            <button key={i} type="button" className="memory-card" data-card={i} data-side={verso ? "verso" : "recto"}
              aria-label={verso ? `Réponse : ${c.verso}` : `Carte : ${c.recto} (touche pour la retourner)`}
              onClick={() => setFlipped((f) => {
                const out = new Set(f);
                if (out.has(i)) out.delete(i);
                else out.add(i);
                return out;
              })}>
              {verso ? c.verso : c.recto}
              <small>{verso ? "Réponse" : "Touche pour retourner"}</small>
            </button>
          );
        })}
      </div>
      <button type="button" className="cards-shuffle" data-action="cards-shuffle" onClick={() => {
        setOrder((o) => shuffled(o));
        setFlipped(new Set());
      }}>Mélanger</button>
    </section>
  );
}
