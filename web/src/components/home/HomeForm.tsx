"use client";
// S14: the single field of the home page (a text, a file or a link) with the three modes in
// bubbles over it. The mode is guessed while the student types or when a file is dropped
// (lib/home/mode.ts), its bubble lights up, a click changes it. « Allons au tableau » starts
// the lesson straight on the board, by the same start as the form of /lecon/nouvelle (which
// stays for the developer mode): no choice of « Interactif / Exposé » nor of a length here.
// B0e: an account from the first click: without one, « Allons au tableau » keeps the request
// (lib/compte/pending.ts) and opens the account window; the lesson starts at the return.
// A3: a document dragged anywhere on the home page is taken, as with « Fichier » (lib/home/drop.ts).
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { createPortal } from "react-dom";

import { AccountDialog } from "@/components/compte/AccountDialog";
import { currentMe, returnMessage, whenNamed } from "@/lib/compte/account";
import { keepFile, keepRequest, RESUME_PARAM, takeFile as takeKeptFile, takeRequest } from "@/lib/compte/pending";

import { examHref } from "@/lib/examen/exam";
import { watchFileDrops } from "@/lib/home/drop";
import { modeOf, MODES, type Mode } from "@/lib/home/mode";
import { filePageCount } from "@/lib/home/pages";
import { markDelay } from "@/lib/lesson/gribou";
import { warmHello } from "@/lib/lesson/hello";
import { checkName } from "@/lib/lesson/names";
import { loadSettings } from "@/lib/lesson/settings";
import { CARD_TAIL } from "@/lib/lesson/tutor-choice";
import { FILE_ACCEPT, linkKind, liveQuery, sendLink, uploadFile, type LiveRequest } from "@/lib/lesson/live";
import { useBoards } from "@/lib/tableaux/useBoards";

const PAGES_CODES = new Set(["pages_max", "taille", "pages"]);
const devTail = () => (new URLSearchParams(window.location.search).get("dev") === "1" ? "&dev=1" : "");

/** B3: « Un cours »: the courses already sent, to take up (the most recent first). */
function HomeCourses() {
  const courses = (useBoards() ?? []).filter((b) => b.mode === "exam").slice(0, 3);
  if (!courses.length) return null;
  return (
    <div className="home-courses" data-testid="home-courses">
      <span>Reprendre un cours :</span>
      {courses.map((b) => (
        <Link key={b.id} href={examHref(b.id)} data-action="home-course">{b.title.replace(/^Mon (cours|examen) : /, "")}</Link>
      ))}
    </div>
  );
}

export function HomeForm() {
  const router = useRouter();
  const [text, setText] = useState("");
  const [chosen, setChosen] = useState<Mode | null>(null); // a bubble clicked: no more guessing
  const [file, setFile] = useState<File | null>(null);
  const [pages, setPages] = useState("");
  const [filePages, setFilePages] = useState<{ file: File; pages: number | null } | null>(null); // R22
  const [askPages, setAskPages] = useState(false);
  const [linkOpen, setLinkOpen] = useState(false);
  const [link, setLink] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [account, setAccount] = useState(false); // B0e: the account window (no account yet)

  // a link may also be pasted in the field itself
  const typed = linkKind(text) ? text.trim() : "";
  const url = file ? "" : linkKind(link) ? link.trim() : typed;
  const counted = file && filePages?.file === file ? filePages.pages : null;
  const mode = modeOf({ text: typed ? "" : text, fileName: file?.name, pages: counted, link: !!url }, chosen);
  const ready = !!file || !!url || !!text.trim();

  const takeText = (value: string) => {
    setText(value);
    setError("");
    if (!value.trim() && !file && !link.trim()) setChosen(null); // emptied: guessed again
  };
  const takeFile = (f: File | null | undefined) => {
    setFile(f ?? null);
    setError("");
    setAskPages(false);
    setPages("");
    if (f) {
      setLink(""); // a file or a link, not both
      setLinkOpen(false);
      // R22 (B3): a course of several pages opens « Un cours » (pages counted here, no call)
      void filePageCount(f).then((n) => setFilePages({ file: f, pages: n }));
    } else if (!text.trim()) setChosen(null);
  };
  // A3: dropped anywhere on the page: exactly what the « Fichier » button does
  // R42: the student starts writing a request: the greeting of the loading screen is made now
  // (said within its 1.5 s once the lesson is asked), once per visit
  const warmed = useRef(false);
  const warmStart = () => {
    if (warmed.current) return;
    warmed.current = true;
    void Promise.resolve(loadSettings(window.localStorage)).then(async (s) => {
      if (!s.voice) return;
      const named = checkName(s.name).name;
      const me = named ? null : await currentMe().catch(() => null);
      await warmHello(s.tutor, named || checkName(me?.eleve?.nom ?? "").name);
    });
  };
  const takeFileNow = useRef(takeFile);
  useEffect(() => {
    takeFileNow.current = takeFile;
  });
  useEffect(() => watchFileDrops({ shown: setDragging, file: (f) => takeFileNow.current(f) }), []);

  const takeLink = (value: string) => {
    setLink(value);
    setError("");
    if (value.trim()) {
      setFile(null); // a file or a link, not both
      setAskPages(false);
    }
  };

  // R6 (test of 10/12, point 50): back on the home page (back button, « Nouvelle leçon », the
  // Griboard link, the browser), the bar is empty and no document stays attached: nothing of
  // the request before is kept (React state kept by the router, the browser's back cache)
  const clear = () => {
    setText("");
    setChosen(null);
    setFile(null);
    setPages("");
    setAskPages(false);
    setLink("");
    setLinkOpen(false);
    setError("");
    setSending(false);
    setDragging(false);
  };
  useEffect(() => {
    const shown = (e: PageTransitionEvent) => {
      if (e.persisted) clear();
    };
    window.addEventListener("pageshow", shown);
    return () => window.removeEventListener("pageshow", shown);
  }, []);

  interface Ask {
    text: string;
    mode: Mode;
    file: File | null;
    url: string;
    pages: string;
  }
  const go = async (ask: Ask) => {
    markDelay("click"); // the start is measured from here (?dev=1)
    const req: LiveRequest = { statement: ask.text, mode: ask.mode, level: "", stops: "guide", deroule: loadSettings(window.localStorage).deroule }; // P1: the mode chosen (account page, lesson bar)
    if (ask.mode === "exam") return goExam(ask); // E1: the page « Mon examen » first
    if (!ask.file && !ask.url) {
      router.push(`/lecon/nouvelle?${liveQuery(req)}${CARD_TAIL}${devTail()}`);
      clear();
      return;
    }
    setSending(true);
    // D1: the typed request goes with the file (a long course is read around its notion)
    const out = ask.file ? await uploadFile(ask.file, ask.pages, fetch, ask.text) : await sendLink(ask.url);
    if ("error" in out) {
      setSending(false);
      setError(out.error);
      if (ask.file && PAGES_CODES.has(out.code)) setAskPages(true);
      return;
    }
    router.push(`/lecon/nouvelle?${liveQuery({ ...req, lecture: out.id })}${CARD_TAIL}${devTail()}`);
    clear();
  };

  /** E1: « Un examen », B3: « Un cours »: the page of the course, at once (the course sent, nothing read). */
  const goExam = async (ask: Ask) => {
    const q = new URLSearchParams();
    if (ask.file || ask.url) {
      setSending(true);
      const out = ask.file ? await uploadFile(ask.file, ask.pages, fetch, ask.text, true) : await sendLink(ask.url);
      if ("error" in out) {
        setSending(false);
        setError(out.error);
        if (ask.file && PAGES_CODES.has(out.code)) setAskPages(true);
        return;
      }
      q.set("lecture", out.id);
    }
    if (ask.text.trim()) q.set("demande", ask.text.trim().slice(0, 2000));
    router.push(`/examen?${q.toString()}`);
    clear();
  };

  const start = async (e: FormEvent) => {
    e.preventDefault();
    if (!ready || sending) return;
    const me = await currentMe();
    if (me.comptes && !me.connecte) {
      // B0e: kept during the sign-in (Google leaves this page), the lesson starts at the return
      keepRequest(window.localStorage, { text, mode: chosen, link: file ? "" : link, pages, file: !!file });
      if (file) await keepFile(file);
      setAccount(true);
      return;
    }
    await go({ text, mode, file, url, pages });
  };

  // B0e: back from the sign-in: the request kept; signed in, the lesson starts
  const resumed = useRef(false);
  useEffect(() => {
    if (resumed.current) return;
    resumed.current = true;
    const params = new URLSearchParams(window.location.search);
    if (params.get(RESUME_PARAM) !== "1") return;
    const kept = takeRequest(window.localStorage);
    window.history.replaceState(null, "", window.location.pathname + devTail().replace("&", "?"));
    if (!kept) return;
    void (async () => {
      const kf = kept.file ? await takeKeptFile() : null;
      const me = await currentMe();
      setText(kept.text);
      setChosen(kept.mode);
      setFile(kf);
      setPages(kept.pages);
      if (kept.link) {
        setLink(kept.link);
        setLinkOpen(true);
      }
      if (!me.connecte) {
        setError(returnMessage(params.get("compte")) || "Connecte-toi pour aller au tableau.");
        return;
      }
      // B0g: a new account says its first name first (FirstNameGate): the lesson greets with it
      if (me.eleve?.prenom_a_demander || me.eleve?.cgu_a_accepter) await whenNamed(); // D2: the new CGU too
      const keptUrl = kf ? "" : linkKind(kept.link) ? kept.link.trim() : linkKind(kept.text) ? kept.text.trim() : "";
      const keptPages = kf ? await filePageCount(kf) : null; // R22
      if (kf) setFilePages({ file: kf, pages: keptPages });
      const keptMode = modeOf({ text: linkKind(kept.text) ? "" : kept.text, fileName: kf?.name, pages: keptPages, link: !!keptUrl }, kept.mode);
      await go({ text: kept.text, mode: keptMode, file: kf, url: keptUrl, pages: kept.pages });
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, at the return of a sign-in
  }, []);

  return (
    <form className="home-form" data-testid="home-form" onSubmit={start} onFocus={warmStart}>
      <div className="home-modes" data-visite="modes" role="group" aria-label="Mode" data-mode={mode} data-guessed={chosen ? "0" : "1"}>
        {MODES.map((m) => (
          <button key={m.value} type="button" className="home-bubble" data-mode={m.value} aria-pressed={mode === m.value}
            onClick={() => setChosen(m.value)}>
            {m.label}
          </button>
        ))}
      </div>
      <div className={`home-card${dragging ? " dragging" : ""}`} data-testid="home-drop">
        <label htmlFor="home-ask" className="sr-only">Ta demande</label>
        <textarea id="home-ask" name="enonce" rows={3} maxLength={20000} value={text} autoComplete="off"
          placeholder={mode === "exam" ? "Dépose ton cours (PDF, diapos, notes) ou écris le chapitre…" : "Un exercice, une notion, une photo de ton cours…"}
          onChange={(e) => takeText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              e.currentTarget.form?.requestSubmit();
            }
          }} />
        {file && (
          <p className="home-file" data-testid="home-file">
            <span>{file.name || "Document"}</span>
            <button type="button" className="home-link-btn" data-action="file-clear" onClick={() => takeFile(null)}>Retirer</button>
          </p>
        )}
        {file && askPages && (
          <label className="home-extra">
            Pages à lire <span>(par exemple 5-8)</span>
            <input name="pages" data-testid="home-pages" maxLength={60} value={pages} onChange={(e) => setPages(e.target.value)} />
          </label>
        )}
        {linkOpen && (
          <label className="home-extra">
            <span className="sr-only">Lien</span>
            <input name="lien" type="url" inputMode="url" data-testid="home-link" maxLength={2000} placeholder="https://…"
              aria-label="Lien (page web, document, vidéo)" value={link} onChange={(e) => takeLink(e.target.value)} />
          </label>
        )}
        {linkOpen && link.trim() && !linkKind(link) && <p className="home-note">Colle un lien complet, qui commence par https://</p>}
        {error && <p className="home-error" role="alert" data-testid="home-error">{error}</p>}
        {mode === "exam" && <HomeCourses />}
        <div className="home-row">
          <div className="home-sources">
            <label className="home-pill" data-visite="fichier">
              Fichier
              <input type="file" name="fichier" accept={FILE_ACCEPT} data-action="file-pick" hidden autoComplete="off"
                onChange={(e) => { takeFile(e.target.files?.[0]); e.target.value = ""; }} />
            </label>
            <button type="button" className="home-pill" data-action="link-open" data-visite="lien" aria-expanded={linkOpen}
              onClick={() => { setLinkOpen(!linkOpen); if (linkOpen) setLink(""); }}>
              Lien
            </button>
          </div>
          <button type="submit" className="home-go" data-action="home-start" disabled={!ready || sending}>
            {sending ? "Envoi…" : "Allons au tableau"}
          </button>
        </div>
      </div>
      {/* A3: the veil over the whole page while a document is dragged (said by the live region) */}
      <p className="sr-only" aria-live="polite" data-testid="home-drop-said">{dragging ? "Dépose ton document ici" : ""}</p>
      {dragging && createPortal(
        <div className="home-drop-veil" role="presentation" data-testid="home-drop-veil">
          <div className="home-drop-frame" aria-hidden="true">Dépose ton document ici</div>
        </div>,
        document.body,
      )}
      {account && <AccountDialog reason="depart" next={`/?${RESUME_PARAM}=1`} onClose={() => setAccount(false)} />}
    </form>
  );
}
