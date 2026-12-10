"use client";
// E1: the page « Mon examen »: the notions of the course (or of the chapter), each with its
// state, one board per notion written only when it is opened, and the mock exam last. Made
// once from the home page (POST /examen, 0 or 1 short call), then kept in « Mes tableaux ».
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { boardUrl, createExam, examHref, MOCK, MOCK_TITLE, prepareExam, STATE_LABELS, type ExamPage, type Rank } from "@/lib/examen/exam";
import { loadExam, saveExam } from "@/lib/examen/keep";
import { useTabTitle } from "@/lib/seo/useTabTitle";

import "@/components/tableaux/tableaux.css";
import "./examen.css";

export const GONE_PAGE = "Cette page d'examen n'est plus disponible. Tu peux en préparer une nouvelle depuis l'accueil.";
export const GONE_COURSE = "Ton cours n'est plus chargé : les tableaux s'écrivent sans lui. Dépose-le à nouveau pour qu'ils suivent ton cours.";

export function ExamView() {
  const params = useSearchParams();
  const router = useRouter();
  const id = params.get("id") ?? "";
  const lecture = params.get("lecture") ?? "";
  const demande = params.get("demande") ?? "";
  const [page, setPage] = useState<ExamPage | null>(null);
  const [error, setError] = useState("");
  const [gone, setGone] = useState(false);
  const made = useRef(false);
  useTabTitle(page ? `Mon examen : ${page.title}` : "Mon examen");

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

  // a page kept: read again from « Mes tableaux » (the state of each notion with it)
  useEffect(() => {
    if (!id) return;
    let on = true;
    void loadExam(id).then((found) => {
      if (!on) return;
      if (found) setPage(found);
      else setPage((p) => (p?.id === id ? p : null));
    });
    return () => {
      on = false;
    };
  }, [id]);
  const [missing, setMissing] = useState(false);
  useEffect(() => {
    if (!id) return;
    const t = setTimeout(() => setMissing(true), 4000);
    return () => clearTimeout(t);
  }, [id]);

  // E2 (feedback 63): the text of each notion prepared on the API as soon as the page opens
  // (no model); a course no longer there: the boards are written without it
  const notionsKey = page ? page.notions.join("\n") : "";
  useEffect(() => {
    if (!page?.lecture) return;
    let on = true;
    void prepareExam({ lecture: page.lecture, notions: notionsKey.split("\n") }).then((out) => on && setGone(out === "gone"));
    return () => {
      on = false;
    };
  }, [page?.lecture, notionsKey]);

  if (!id && !lecture && !demande.trim()) {
    return <Empty text="Dis-moi ton examen sur l'accueil (« mon examen de maths sur les dérivées ») ou dépose ton cours." />;
  }
  if (error) return <Empty text={error} />;
  if (!page) {
    if (id && missing) return <Empty text={GONE_PAGE} />;
    return (
      <p className="boards-note exam-wait" aria-busy="true" data-testid="exam-wait">
        {id ? "" : "Je prépare ta page d'examen…"}
      </p>
    );
  }
  const open = (rank: Rank) => window.location.assign(boardUrl(page, rank, gone));
  const seen = page.states.filter((s) => s === "v").length;
  const opened = page.states.some((s) => s !== "-");
  return (
    <>
      <h1>Mon examen</h1>
      <p className="exam-subject" data-testid="exam-title">{page.title}</p>
      <p className="boards-note">
        {page.notions.length} notions importantes{page.lecture ? " de ton cours" : " du chapitre"}. Choisis-en une :
        son tableau s&apos;écrit quand tu l&apos;ouvres. Seuls les tableaux ouverts comptent dans ton temps.
      </p>
      {gone && page.lecture && <p className="exam-gone" role="status" data-testid="exam-gone">{GONE_COURSE}</p>}
      <ol className="exam-list" data-testid="exam-notions">
        {page.notions.map((n, i) => (
          <li key={`${i}-${n}`}>
            <button type="button" className="exam-notion" data-state={page.states[i]} data-testid="exam-notion" onClick={() => open(i)}>
              <span className="exam-check" aria-hidden="true">{page.states[i] === "v" ? "✓" : ""}</span>
              <span className="exam-name">{n}</span>
              <span className="exam-state">{STATE_LABELS[page.states[i]]}{page.states[i] === "e" && <Resume />}</span>
            </button>
          </li>
        ))}
      </ol>
      <button type="button" className="exam-notion exam-mock" data-state={page.states[page.notions.length]} data-testid="exam-mock" onClick={() => open(MOCK)}>
        <span className="exam-check" aria-hidden="true">{page.states[page.notions.length] === "v" ? "✓" : ""}</span>
        <span className="exam-name">
          {MOCK_TITLE} au tableau
          <small>3 à 5 questions type examen sur tout {page.lecture ? "le cours" : "le chapitre"}, corrigées en direct</small>
        </span>
        <span className="exam-state">{STATE_LABELS[page.states[page.notions.length]]}{page.states[page.notions.length] === "e" && <Resume />}</span>
      </button>
      <p className="boards-note" data-testid="exam-count">
        {seen || opened ? `${seen} sur ${page.notions.length + 1} vus` : "Aucun tableau ouvert pour l'instant"} ·{" "}
        <Link href="/tableaux">Mes tableaux</Link>
      </p>
    </>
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
