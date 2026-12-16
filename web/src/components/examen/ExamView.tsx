"use client";
// E1: the page « Mon examen »; B3: a course (« Un cours » on the home page). Its plan in
// chapters and notions, each with its state (« À voir », « En cours » with « Reprendre »,
// « Vue »), the progress of each chapter and of the course, the notion proposed next on a
// yellow post-it, the small exercise after a notion seen (the 1st question of its recap's quiz,
// A3), and the plan changed by the student (rename, move, remove, add a notion by a sentence).
// One board per notion, written only when it is opened, and the mock exam last. Made once from
// the home page (POST /examen, 0 or 1 short call), then kept on the API with the account.
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";

import {
  boardUrl,
  changePlan,
  createExam,
  examHref,
  exerciseDone,
  MOCK,
  MOCK_TITLE,
  notionsOf,
  prepareExam,
  progress,
  rankKey,
  STATE_LABELS,
  type Chapter,
  type ExamPage,
  type Notion,
  type PlanChange,
  type Rank,
} from "@/lib/examen/exam";
import { loadExam, saveExam } from "@/lib/examen/keep";
import { loadRecap, type QuizItem } from "@/lib/fin/fin";
import { useTabTitle } from "@/lib/seo/useTabTitle";

import "@/components/tableaux/tableaux.css";
import "./examen.css";

export const GONE_PAGE = "Ce cours n'est plus disponible. Tu peux en déposer un nouveau depuis l'accueil.";
export const GONE_COURSE = "Ton cours n'est plus chargé : les tableaux s'écrivent sans lui. Dépose-le à nouveau pour qu'ils suivent ton cours.";

export function ExamView() {
  const params = useSearchParams();
  const router = useRouter();
  const id = params.get("id") ?? "";
  const lecture = params.get("lecture") ?? "";
  const demande = params.get("demande") ?? "";
  const resume = params.get("reprendre") ?? ""; // A2: « Reprendre » of a reminder: the notion's board
  const [page, setPage] = useState<ExamPage | null>(null);
  const [error, setError] = useState("");
  const [gone, setGone] = useState(false);
  const [editing, setEditing] = useState(false);
  const [planError, setPlanError] = useState("");
  const [busy, setBusy] = useState(false);
  const made = useRef(false);
  useTabTitle(page ? `Mon cours : ${page.title}` : "Mon cours");

  // made now (from the home page): one POST, then the address of the page kept
  useEffect(() => {
    if (id || made.current || (!lecture && !demande.trim())) return;
    made.current = true;
    void createExam(lecture, demande).then(async (out) => {
      if ("error" in out) return setError(out.error);
      await saveExam(out.page);
      setPage(out.page);
      router.replace(examHref(out.page.id));
    });
  }, [id, lecture, demande, router]);

  // a course kept: read again (from the API; a page made before B3 from « Mes tableaux »)
  useEffect(() => {
    if (!id) return;
    let on = true;
    void loadExam(id).then((found) => {
      if (!on) return;
      if (found) {
        setPage(found);
        void saveExam(found);
      } else setPage((p) => (p?.id === id ? p : null));
    });
    return () => {
      on = false;
    };
  }, [id]);
  // A2: the reminder « Reprends où tu t'étais arrêté » opens the board of its notion at once
  // (its lesson taken up, never written again); an unknown notion: the page stays
  const resumed = useRef(false);
  useEffect(() => {
    if (!page || !resume || resumed.current || page.id !== id) return;
    if (rankKey(page, resume) === null) return;
    resumed.current = true;
    window.location.replace(boardUrl(page, resume));
  }, [page, resume, id]);

  const [missing, setMissing] = useState(false);
  useEffect(() => {
    if (!id) return;
    const t = setTimeout(() => setMissing(true), 4000);
    return () => clearTimeout(t);
  }, [id]);

  // E2 (feedback 63): the text of each notion prepared on the API as soon as the page opens
  // (no model); a course no longer there: the boards are written without it
  const notionsKey = page ? notionsOf(page).map((n) => n.title).join("\n") : "";
  useEffect(() => {
    if (!page?.lecture) return;
    let on = true;
    void prepareExam({ lecture: page.lecture, notions: notionsKey.split("\n") }).then((out) => on && setGone(out === "gone"));
    return () => {
      on = false;
    };
  }, [page?.lecture, notionsKey]);

  if (!id && !lecture && !demande.trim()) {
    return <Empty text="Dépose ton cours sur l'accueil (PDF, diapos, notes) ou dis-moi le chapitre (« les dérivées »)." />;
  }
  if (error) return <Empty text={error} />;
  if (!page) {
    if (id && missing) return <Empty text={GONE_PAGE} />;
    return (
      <p className="boards-note exam-wait" aria-busy="true" data-testid="exam-wait">
        {id ? "" : "Je prépare le plan de ton cours…"}
      </p>
    );
  }
  const open = (rank: Rank) => window.location.assign(boardUrl(page, rank, gone));
  const all = notionsOf(page);
  const { seen, total } = progress(all);
  const next = all.find((n) => n.id === page.next) ?? null;
  const exercise = all.find((n) => n.id === page.exercise && n.session) ?? null;

  const change = async (c: PlanChange) => {
    if (busy) return false;
    setBusy(true);
    setPlanError("");
    const out = await changePlan(page.id, c);
    setBusy(false);
    if ("error" in out) {
      setPlanError(out.error);
      return false;
    }
    setPage(out.page);
    void saveExam(out.page);
    return true;
  };
  const answered = async (notion: string) => {
    const out = await exerciseDone(page.id, notion);
    setPage((p) => out ?? (p ? { ...p, exercise: null } : p));
  };

  return (
    <>
      <div className="space-head">
        <div>
          <h1>Mon cours</h1>
          <p className="exam-subject" data-testid="exam-title">{page.title}</p>
        </div>
        {page.synced && (
          <button type="button" className="space-edit" data-testid="plan-edit" aria-pressed={editing} onClick={() => { setEditing((e) => !e); setPlanError(""); }}>
            {editing ? "C'est bon" : "Modifier le plan"}
          </button>
        )}
      </div>
      <Progress seen={seen} total={total} label="de ton cours" testid="space-progress" />
      {gone && page.lecture && <p className="exam-gone" role="status" data-testid="exam-gone">{GONE_COURSE}</p>}
      {!editing && exercise && <ExerciseCard key={exercise.id} notion={exercise} onDone={() => void answered(exercise.id)} />}
      {!editing && <NextNote next={next} onOpen={open} />}
      {planError && <p className="exam-gone" role="alert" data-testid="plan-error">{planError}</p>}
      <div className="space-chapters" data-testid="exam-notions">
        {page.chapters.map((c, ci) => (
          <ChapterBlock key={c.id} chapter={c} index={ci} chapters={page.chapters} editing={editing} busy={busy} onOpen={open} onChange={change} />
        ))}
      </div>
      {editing && <NewChapter onAdd={(titre) => change({ op: "chapitre", titre })} busy={busy} />}
      <button type="button" className="exam-notion exam-mock" data-state={page.mock.state} data-testid="exam-mock" onClick={() => open(MOCK)}>
        <span className="exam-check" aria-hidden="true">{page.mock.state === "v" ? "✓" : ""}</span>
        <span className="exam-name">
          {MOCK_TITLE} au tableau
          <small>3 à 5 questions type examen sur tout {page.lecture ? "le cours" : "le chapitre"}, corrigées en direct</small>
        </span>
        <span className="exam-state">{STATE_LABELS[page.mock.state]}{page.mock.state === "e" && <Resume />}</span>
      </button>
      <p className="boards-note" data-testid="exam-count">
        {seen || all.some((n) => n.state !== "-") || page.mock.state !== "-" ? `${seen} sur ${total} notions vues` : "Aucun tableau ouvert pour l'instant"} ·{" "}
        Seuls les tableaux ouverts comptent dans ton temps · <Link href="/tableaux">Mes tableaux</Link>
      </p>
    </>
  );
}

function Progress({ seen, total, label, testid }: { seen: number; total: number; label: string; testid: string }) {
  const pct = total ? Math.round((100 * seen) / total) : 0;
  return (
    <div className="space-progress" data-testid={testid} role="progressbar" aria-valuemin={0} aria-valuemax={total} aria-valuenow={seen}
      aria-label={`${seen} notions vues sur ${total} ${label}`}>
      <span className="space-bar" aria-hidden="true"><span style={{ width: `${pct}%` }} /></span>
      <span className="space-count">{seen} sur {total} vues</span>
    </div>
  );
}

/** The notion proposed next, on our yellow post-it. */
function NextNote({ next, onOpen }: { next: Notion | null; onOpen: (rank: Rank) => void }) {
  return (
    <aside className="space-next" data-testid="space-next">
      <p className="space-next-label">{next ? (next.state === "e" ? "On reprend" : "À voir ensuite") : "Tout est vu !"}</p>
      {next ? (
        <>
          <p className="space-next-name">{next.title}</p>
          <button type="button" className="boards-start" data-action="space-next" onClick={() => onOpen(next.id)}>
            {next.state === "e" ? "Reprendre" : "Commencer"}
          </button>
        </>
      ) : (
        <>
          <p className="space-next-name">Place à l&apos;examen blanc</p>
          <button type="button" className="boards-start" data-action="space-mock" onClick={() => onOpen(MOCK)}>Commencer</button>
        </>
      )}
    </aside>
  );
}

function ChapterBlock({ chapter, index, chapters, editing, busy, onOpen, onChange }: {
  chapter: Chapter;
  index: number;
  chapters: Chapter[];
  editing: boolean;
  busy: boolean;
  onOpen: (rank: Rank) => void;
  onChange: (c: PlanChange) => Promise<boolean>;
}) {
  const { seen, total } = progress(chapter.notions);
  const many = chapters.length > 1;
  const move = (n: Notion, i: number, step: -1 | 1) => {
    const j = i + step;
    if (j >= 0 && j < chapter.notions.length) return onChange({ op: "deplacer", cible: n.id, position: j });
    const other = chapters[index + step];
    if (!other) return;
    // past the edge of its chapter: at the end of the one before, or the start of the one after
    void onChange({ op: "deplacer", cible: n.id, chapitre: other.id, position: step < 0 ? other.notions.length : 0 });
  };
  const last = chapters.length - 1;
  return (
    <section className="space-chapter" data-testid="space-chapter" data-chapter={chapter.id}>
      <div className="space-chapter-head">
        {editing ? (
          <Rename key={chapter.title} value={chapter.title} label="Nom du chapitre" busy={busy} onSave={(titre) => onChange({ op: "renommer", cible: chapter.id, titre })} />
        ) : (
          <h2>{chapter.title}</h2>
        )}
        {!editing && <span className="space-chapter-count" data-testid="chapter-progress">{seen} sur {total} vues</span>}
        {editing && many && (
          <span className="space-tools">
            <button type="button" aria-label={`Monter le chapitre ${chapter.title}`} disabled={busy || index === 0} onClick={() => void onChange({ op: "deplacer", cible: chapter.id, position: index - 1 })}>↑</button>
            <button type="button" aria-label={`Descendre le chapitre ${chapter.title}`} disabled={busy || index === last} onClick={() => void onChange({ op: "deplacer", cible: chapter.id, position: index + 1 })}>↓</button>
            <button type="button" data-action="chapter-remove" disabled={busy} onClick={() => void onChange({ op: "retirer", cible: chapter.id })}>Retirer</button>
          </span>
        )}
      </div>
      <ol className="exam-list">
        {chapter.notions.map((n, i) => (
          <li key={n.id}>
            {editing ? (
              <div className="space-notion-edit" data-testid="notion-edit" data-notion={n.id}>
                <Rename key={n.title} value={n.title} label="Nom de la notion" busy={busy} onSave={(titre) => onChange({ op: "renommer", cible: n.id, titre })} />
                <span className="space-tools">
                  <button type="button" data-action="notion-up" aria-label={`Monter ${n.title}`} disabled={busy || (i === 0 && index === 0)} onClick={() => void move(n, i, -1)}>↑</button>
                  <button type="button" data-action="notion-down" aria-label={`Descendre ${n.title}`} disabled={busy || (i === chapter.notions.length - 1 && index === last)} onClick={() => void move(n, i, 1)}>↓</button>
                  <button type="button" data-action="notion-remove" disabled={busy} onClick={() => void onChange({ op: "retirer", cible: n.id })}>Retirer</button>
                </span>
              </div>
            ) : (
              <button type="button" className="exam-notion" data-state={n.state} data-notion={n.id} data-testid="exam-notion" onClick={() => onOpen(n.id)}>
                <span className="exam-check" aria-hidden="true">{n.state === "v" ? "✓" : ""}</span>
                <span className="exam-name">{n.title}</span>
                <span className="exam-state">{STATE_LABELS[n.state]}{n.state === "e" && <Resume />}</span>
              </button>
            )}
          </li>
        ))}
      </ol>
      {editing && <AddNotion busy={busy} onAdd={(phrase) => onChange({ op: "ajouter", phrase, chapitre: chapter.id })} />}
    </section>
  );
}

function Rename({ value, label, busy, onSave }: { value: string; label: string; busy: boolean; onSave: (v: string) => Promise<boolean> }) {
  const [text, setText] = useState(value); // a new name from the API: a new input (`key`)
  const save = () => {
    if (text.trim() && text.trim() !== value) void onSave(text.trim());
    else setText(value);
  };
  return (
    <input className="space-rename" aria-label={label} value={text} maxLength={80} disabled={busy} data-action="rename"
      onChange={(e) => setText(e.target.value)} onBlur={save}
      onKeyDown={(e) => {
        if (e.key === "Enter") e.currentTarget.blur();
        if (e.key === "Escape") setText(value);
      }} />
  );
}

function AddNotion({ busy, onAdd }: { busy: boolean; onAdd: (phrase: string) => Promise<boolean> }) {
  const [text, setText] = useState("");
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (text.trim() && (await onAdd(text.trim()))) setText("");
  };
  return (
    <form className="space-add" onSubmit={submit}>
      <input aria-label="Ajoute une notion en une phrase" placeholder="Ajoute une notion en une phrase (« il manque la loi normale »)" maxLength={400}
        value={text} onChange={(e) => setText(e.target.value)} data-testid="notion-add-text" />
      <button type="submit" disabled={busy || !text.trim()} data-action="notion-add">Ajouter</button>
    </form>
  );
}

function NewChapter({ busy, onAdd }: { busy: boolean; onAdd: (titre: string) => Promise<boolean> }) {
  const [text, setText] = useState("");
  return (
    <form className="space-add" onSubmit={async (e) => { e.preventDefault(); if (text.trim() && (await onAdd(text.trim()))) setText(""); }}>
      <input aria-label="Nouveau chapitre" placeholder="Nouveau chapitre" maxLength={80} value={text} onChange={(e) => setText(e.target.value)} data-testid="chapter-add-text" />
      <button type="submit" disabled={busy || !text.trim()} data-action="chapter-add">Ajouter le chapitre</button>
    </form>
  );
}

/** B3: after a notion seen, a small exercise: the 1st question of the quiz of its recap (A3:
 * kept with the lesson, made once). Answered or skipped: not proposed again. */
function ExerciseCard({ notion, onDone }: { notion: Notion; onDone: () => void }) {
  const [item, setItem] = useState<QuizItem | null>(null);
  const [picked, setPicked] = useState<number | null>(null);
  useEffect(() => {
    let on = true;
    void loadRecap(notion.session, true).then((out) => on && out.ok && setItem(out.recap.quiz[0] ?? null));
    return () => {
      on = false;
    };
  }, [notion.session]);
  if (!item) return null;
  const right = picked === item.bonne;
  return (
    <section className="space-exercise" data-testid="space-exercise" aria-label={`Petit exercice sur ${notion.title}`}>
      <p className="space-exercise-title">Petit exercice sur « {notion.title} »</p>
      <p className="quiz-q">{item.question}</p>
      <div className="space-exercise-choices">
        {item.choix.map((c, i) => (
          <button key={i} type="button" data-choice={i} disabled={picked !== null}
            data-state={picked === null ? "" : i === item.bonne ? "bonne" : i === picked ? "fausse" : ""}
            onClick={() => setPicked(i)}>
            {c}
          </button>
        ))}
      </div>
      {picked !== null && (
        <p className="space-exercise-said" role="status" data-testid="exercise-said">
          <strong>{right ? "Bien vu !" : "Pas tout à fait."}</strong> {item.explication}
        </p>
      )}
      <button type="button" className="text-btn" data-action="exercise-done" onClick={onDone}>{picked === null ? "Plus tard" : "Continuer"}</button>
    </section>
  );
}

/** V1: a board begun but not finished is taken up where it was (its lesson, never written
 * again: `boardUrl` keeps its session). */
function Resume() {
  return (
    <span className="exam-resume" data-testid="exam-resume">
      Reprendre
    </span>
  );
}

function Empty({ text }: { text: string }) {
  return (
    <div className="boards-empty" data-testid="exam-empty">
      <p>{text}</p>
      <Link className="boards-start" href="/">
        Retour à l&apos;accueil
      </Link>
    </div>
  );
}
