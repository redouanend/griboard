"use client";
// A3 (DECISIONS 11/12 03 h 05, replaces the end card of S14f / C1): the end of a lesson. The
// board zooms out to show itself whole (LessonScreen, `live.overview`) above a band at the
// bottom, on our cream paper: Gribou who congratulates, the big buttons in teal ink (« On
// continue » first, « Ton récap », « Revoir le tableau », « Partager » (B2: the replay of the
// board by a link, for a signed-in student),
// « Quitter » ; B1: « Télécharger »), the stars on a yellow post-it (« Il t'a plu, ce tableau ? », once per lesson),
// then the rest of the old card (next exercise, my exam, the other notions, new lesson, my
// boards, report). Our labels and our drawing (docs/recherche/identite-et-limites.md).
// Not modal: a question can still be asked; « × » or Escape leaves the final board.
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { BoardDownload } from "@/components/export/BoardDownload";
import { ShareReplayDialog } from "@/components/replay/ShareReplay";
import { ReportPanel } from "@/components/signalement/ReportPanel";
import { currentMe, onMe } from "@/lib/compte/account";
import { examHref } from "@/lib/examen/exam";
import { endButtons, recapHref } from "@/lib/fin/fin";
import { GribouFigure } from "@/lib/lesson/GribouFigure";
import { endChoices } from "@/lib/lesson/pin-list";
import type { ReportContext } from "@/lib/signalement/signalement";

import { Stars } from "./Stars";

import "./fin.css";

export interface EndScreenProps {
  lesson: string; // the lesson « au fil » (its stars, its recap); "" : neither
  title: string;
  minutes: number;
  next?: { index: number; title: string } | null;
  total: number;
  exam?: string; // E1: the page « Mon examen » of this board
  notions?: string[]; // D1: the other notions of the course
  offer?: string; // SG2: Gribou's offer of a guided tour (first board only)
  onOffer?: (yes: boolean) => void;
  report: ReportContext; // B0e
  onContinue: () => void;
  onReplay: () => void;
  onClose: () => void;
  onNext: () => void;
  onNotion?: (notion: string) => void;
  onHeight?: (px: number) => void; // the band's height: the board zooms out above it
}

export function EndScreen({
  lesson, title, minutes, next, total, exam, notions = [], offer = "", onOffer, report,
  onContinue, onReplay, onClose, onNext, onNotion, onHeight,
}: EndScreenProps) {
  const [reporting, setReporting] = useState(false);
  const [sharing, setSharing] = useState(false);
  const [signed, setSigned] = useState(false); // B2: a replay is shared from an account
  useEffect(() => {
    let on = true;
    void currentMe().then((me) => on && setSigned(me.connecte));
    const off = onMe((me) => setSigned(me.connecte));
    return () => {
      on = false;
      off();
    };
  }, []);
  const choices = endChoices(!!next);
  const buttons = endButtons({ recap: !!lesson, share: !!lesson && signed, download: true }); // B1: « Télécharger »
  const summary = [title, minutes >= 1 ? `${minutes} min` : ""].filter(Boolean).join(" · ");
  const close = useRef(onClose);
  useEffect(() => {
    close.current = onClose;
  });
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !e.defaultPrevented && !document.querySelector(".end-report, [data-testid='replay-dialog']")) close.current();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
  // the band's height: the board shows itself whole above it
  const band = useRef<HTMLDivElement>(null);
  const height = useRef(onHeight);
  useEffect(() => {
    height.current = onHeight;
  });
  useEffect(() => {
    const el = band.current;
    if (!el) return;
    const tell = () => height.current?.(Math.round(el.getBoundingClientRect().height));
    tell();
    if (typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(tell);
    ro.observe(el);
    return () => {
      ro.disconnect();
      height.current?.(0);
    };
  }, []);
  return (
    <>
      <div ref={band} className="end-screen" role="region" aria-labelledby="end-card-title" data-testid="end-card">
        <button type="button" className="end-card-close" data-action="end-close" aria-label="Fermer" onClick={onClose}>×</button>
        <div className="end-screen-head">
          {/* SG1: Gribou claps (drawn in code; still with reduced motion) */}
          <span className="end-card-gribou" data-testid="end-gribou" data-pose="clap"><GribouFigure mood="happy" pose="clap" /></span>
          <div>
            <h2 id="end-card-title">Bravo, c&apos;est fini !</h2>
            <p className="end-screen-bubble" data-testid="end-bubble">Tu as tenu jusqu&apos;au bout, bien joué.</p>
            {summary && <p className="end-card-lesson" data-testid="end-card-summary">{summary}</p>}
          </div>
          {/* R23: the stars' post-it beside the title, so the whole card fits the screen */}
          {lesson && <Stars lesson={lesson} />}
        </div>
        {offer && (
          <div className="end-card-visite" data-testid="visite-offer" role="group" aria-label="Visite guidée">
            <p>{offer}</p>
            <div>
              <button type="button" className="end-choice primary" data-action="visite-yes" onClick={() => onOffer?.(true)}>Vas-y</button>
              <button type="button" className="end-choice" data-action="visite-no" onClick={() => onOffer?.(false)}>Pas la peine, t&apos;inquiète</button>
            </div>
          </div>
        )}
        <div className="end-big" data-testid="end-big">
          {buttons.map((b) => {
            switch (b) {
              case "continuer":
                return <button key={b} type="button" className="end-big-btn primary" data-action="end-continue" onClick={onContinue}><span aria-hidden="true">→</span>On continue</button>;
              case "recap":
                return <Link key={b} className="end-big-btn" data-action="end-recap" href={recapHref(lesson)} prefetch={false}><span aria-hidden="true">✎</span>Ton récap</Link>;
              case "revoir":
                return <button key={b} type="button" className="end-big-btn" data-action="end-replay" onClick={onReplay}><span aria-hidden="true">↺</span>Revoir le tableau</button>;
              case "telecharger":
                return <BoardDownload key={b} className="end-big-btn" icon="⤓" testid="end-download" />;
              case "partager":
                return <button key={b} type="button" className="end-big-btn" data-action="end-share" onClick={() => setSharing(true)}><span aria-hidden="true">✉</span>Partager</button>;
              case "quitter":
                return <Link key={b} className="end-big-btn" data-action="end-quit" href="/"><span aria-hidden="true">✕</span>Quitter</Link>;
            }
          })}
        </div>
        <div className="end-more">
          {(choices.includes("next") && next) || exam ? (
            <div className="end-card-actions">
              {choices.includes("next") && next && (
                <button type="button" className="end-choice" data-action="next-exercise" data-testid="next-exercise" onClick={onNext}>
                  Exercice suivant <span>{next.title}{total > 1 ? ` (${next.index + 1} sur ${total})` : ""}</span>
                </button>
              )}
              {exam && (
                <button type="button" className="end-choice" data-action="end-exam" onClick={() => window.location.assign(examHref(exam))}>
                  Retour à mon cours
                </button>
              )}
            </div>
          ) : null}
          {notions.length > 0 && (
            <div className="end-card-notions" role="group" aria-label="Une autre notion du cours ?" data-testid="end-notions">
              <p className="end-card-ask">Une autre notion du cours ?</p>
              <div className="end-card-actions">
                {notions.map((n) => (
                  <button key={n} type="button" className="end-choice" data-action="other-notion" onClick={() => onNotion?.(n)}>{n}</button>
                ))}
              </div>
            </div>
          )}
          <div className="end-card-foot">
            <Link className="end-card-boards" data-action="end-new" href="/">Nouvelle leçon</Link>
            <Link className="end-card-boards" data-action="end-boards" href="/tableaux">Mes tableaux</Link>
            <button type="button" className="end-card-boards end-card-report" data-action="end-report" onClick={() => setReporting(true)}>Signaler un problème</button>
          </div>
        </div>
      </div>
      {sharing && lesson && <ShareReplayDialog boardId={lesson} onClose={() => setSharing(false)} />}
      {reporting && (
        <div className="end-report" onClick={(e) => e.target === e.currentTarget && setReporting(false)}>
          <ReportPanel className="report-card" context={report} onClose={() => setReporting(false)} />
        </div>
      )}
    </>
  );
}
