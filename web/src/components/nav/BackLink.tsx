"use client";
// P1: « ← Retour » on every page but the lesson and the home page (one component). It goes to
// the previous page of the site seen in this tab (history.back: the lesson finds its state), or
// to the home page when the page was reached directly. `PageTrail` (root layout) keeps the trail.
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type MouseEvent } from "react";

import { backTarget, loadTrail, recordPage, sitePath, type BackTarget } from "@/lib/nav/back";

import "./nav.css";

const here = (): string => `${window.location.pathname}${window.location.search}`;

function referrerPath(): string {
  try {
    const r = new URL(document.referrer);
    return r.origin === window.location.origin ? `${r.pathname}${r.search}` : "";
  } catch {
    return "";
  }
}

/** Writes each page shown in the trail of this tab (sessionStorage). */
export function PageTrail() {
  const path = usePathname();
  useEffect(() => {
    recordPage(window.sessionStorage, here());
  }, [path]);
  return null;
}

const HOME: BackTarget = { href: "/", label: "Retour à l'accueil", history: false };

export function BackLink({ className = "" }: { className?: string }) {
  const [target, setTarget] = useState<BackTarget>(HOME);
  useEffect(() => {
    let on = true;
    // read in the browser only, after the first render (the server knows no trail)
    void Promise.resolve().then(() => {
      let trail = null;
      try {
        trail = loadTrail(window.sessionStorage);
      } catch {
        trail = null;
      }
      if (on) setTarget(backTarget(trail, here(), sitePath(referrerPath()) ?? ""));
    });
    return () => {
      on = false;
    };
  }, []);
  const go = (e: MouseEvent<HTMLAnchorElement>) => {
    if (!target.history || window.history.length <= 1 || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    window.history.back();
  };
  return (
    <Link className={`back-link ${className}`.trim()} href={target.href} onClick={go} prefetch={false}
      data-action="back" data-href={target.href} aria-label={target.label}>
      <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M15 5l-7 7 7 7" />
      </svg>
      <span>{target.label}</span>
    </Link>
  );
}

/** The left of a page header: « ← Retour » then the logo (to the home page). */
export function HeaderStart() {
  return (
    <div className="header-start">
      <BackLink />
      <Link className="home-logo" href="/" aria-label="Griboard, retour à l'accueil">
        Griboard
        <svg width="150" height="10" viewBox="0 0 150 10" aria-hidden="true">
          <path d="M2 6 Q70 1 148 5" stroke="#0E8C96" strokeWidth="4" fill="none" strokeLinecap="round" />
        </svg>
      </Link>
    </div>
  );
}
