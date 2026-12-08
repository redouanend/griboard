"use client";
// S14e: « Mes tableaux » in full: the lessons by date (most recent first), filters by subject
// and by mode, search in the titles. The list is the one kept in the browser (no account yet).
import Link from "next/link";
import { useMemo, useState } from "react";

import { MODES, type Mode } from "@/lib/home/mode";
import { BOARD_GONE, dateLabel, filterBoards, STATE_LABELS } from "@/lib/tableaux/store";
import { SUBJECTS, subjectLook, type Subject } from "@/lib/tableaux/subject";
import { useBoards } from "@/lib/tableaux/useBoards";

import { Notebook } from "./Notebook";
import "./tableaux.css";

export function BoardList() {
  const boards = useBoards();
  const [subject, setSubject] = useState<Subject | "">("");
  const [mode, setMode] = useState<Mode | "">("");
  const [search, setSearch] = useState("");
  // only the subjects the student has, in the fixed order of the palette
  const subjects = useMemo(() => SUBJECTS.filter((s) => boards?.some((b) => b.subject === s.id)), [boards]);
  const shown = useMemo(() => filterBoards(boards ?? [], { subject, mode, search }), [boards, subject, mode, search]);
  if (!boards) return <p className="boards-note" aria-busy="true" />;
  if (!boards.length) {
    return (
      <div className="boards-empty" data-testid="boards-empty">
        <p>Tu n&apos;as pas encore de tableau. Lance ta première leçon : elle se rangera ici.</p>
        <Link className="boards-start" href="/">
          Allons au tableau
        </Link>
      </div>
    );
  }
  const now = new Date();
  return (
    <>
      <div className="boards-filters">
        <label className="sr-only" htmlFor="boards-search">
          Chercher un tableau
        </label>
        <input id="boards-search" type="search" placeholder="Chercher un tableau…" maxLength={80} value={search} onChange={(e) => setSearch(e.target.value)} />
        <div className="boards-group" role="group" aria-label="Matière">
          <button type="button" className="boards-chip" data-subject-filter="" aria-pressed={subject === ""} onClick={() => setSubject("")}>
            Toutes les matières
          </button>
          {subjects.map((s) => (
            <button key={s.id} type="button" className="boards-chip" data-subject-filter={s.id} aria-pressed={subject === s.id} onClick={() => setSubject(s.id)}>
              {s.label}
            </button>
          ))}
        </div>
        <span className="boards-sep" aria-hidden="true" />
        <div className="boards-group" role="group" aria-label="Mode">
          <button type="button" className="boards-chip" data-mode-filter="" aria-pressed={mode === ""} onClick={() => setMode("")}>
            Tous les modes
          </button>
          {MODES.map((m) => (
            <button key={m.value} type="button" className="boards-chip" data-mode-filter={m.value} aria-pressed={mode === m.value} onClick={() => setMode(m.value)}>
              {m.label}
            </button>
          ))}
        </div>
      </div>
      <p className="boards-note" aria-live="polite" data-testid="boards-count">
        {shown.length ? "Les plus récents d'abord" : "Aucun tableau ne correspond."} · gardés dans ce navigateur
      </p>
      <div className="boards-grid" data-testid="boards-grid">
        {shown.map((b) => (
          <Notebook key={b.id} board={b} className="boards-card">
            <span className="boards-cover">{b.title}</span>
            <span className="boards-meta">
              <span>
                {subjectLook(b.subject).label} · {MODES.find((m) => m.value === b.mode)?.label}
              </span>
              <span>{dateLabel(b.date, now)}</span>
            </span>
            <span className="boards-state" data-state={b.state}>
              {b.state === "expiree" ? BOARD_GONE : STATE_LABELS[b.state]}
            </span>
          </Notebook>
        ))}
      </div>
    </>
  );
}
