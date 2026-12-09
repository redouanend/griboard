"use client";
// S14: the single field of the home page (a text, a file or a link) with the three modes in
// bubbles over it. The mode is guessed while the student types or when a file is dropped
// (lib/home/mode.ts), its bubble lights up, a click changes it. « Allons au tableau » starts
// the lesson straight on the board, by the same start as the form of /lecon/nouvelle (which
// stays for the developer mode): no choice of « Interactif / Exposé » nor of a length here.
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { modeOf, MODES, type Mode } from "@/lib/home/mode";
import { markDelay } from "@/lib/lesson/gribou";
import { CARD_TAIL } from "@/lib/lesson/tutor-choice";
import { FILE_ACCEPT, linkKind, liveQuery, sendLink, uploadFile, type LiveRequest } from "@/lib/lesson/live";

const PAGES_CODES = new Set(["pages_max", "taille", "pages"]);
const devTail = () => (new URLSearchParams(window.location.search).get("dev") === "1" ? "&dev=1" : "");

export function HomeForm() {
  const router = useRouter();
  const [text, setText] = useState("");
  const [chosen, setChosen] = useState<Mode | null>(null); // a bubble clicked: no more guessing
  const [file, setFile] = useState<File | null>(null);
  const [pages, setPages] = useState("");
  const [askPages, setAskPages] = useState(false);
  const [linkOpen, setLinkOpen] = useState(false);
  const [link, setLink] = useState("");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const [dragging, setDragging] = useState(false);

  // a link may also be pasted in the field itself
  const typed = linkKind(text) ? text.trim() : "";
  const url = file ? "" : linkKind(link) ? link.trim() : typed;
  const mode = modeOf({ text: typed ? "" : text, fileName: file?.name, link: !!url }, chosen);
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
    } else if (!text.trim()) setChosen(null);
  };
  const takeLink = (value: string) => {
    setLink(value);
    setError("");
    if (value.trim()) {
      setFile(null); // a file or a link, not both
      setAskPages(false);
    }
  };

  const start = async (e: FormEvent) => {
    e.preventDefault();
    if (!ready || sending) return;
    markDelay("click"); // the start is measured from here (?dev=1)
    const req: LiveRequest = { statement: text, mode, level: "", stops: "guide", deroule: "interactif" };
    if (!file && !url) {
      router.push(`/lecon/nouvelle?${liveQuery(req)}${CARD_TAIL}${devTail()}`);
      return;
    }
    setSending(true);
    const out = file ? await uploadFile(file, pages) : await sendLink(url);
    if ("error" in out) {
      setSending(false);
      setError(out.error);
      if (file && PAGES_CODES.has(out.code)) setAskPages(true);
      return;
    }
    router.push(`/lecon/nouvelle?${liveQuery({ ...req, lecture: out.id })}${CARD_TAIL}${devTail()}`);
  };

  return (
    <form className="home-form" data-testid="home-form" onSubmit={start}>
      <div className="home-modes" data-visite="modes" role="group" aria-label="Mode" data-mode={mode} data-guessed={chosen ? "0" : "1"}>
        {MODES.map((m) => (
          <button key={m.value} type="button" className="home-bubble" data-mode={m.value} aria-pressed={mode === m.value}
            onClick={() => setChosen(m.value)}>
            {m.label}
          </button>
        ))}
      </div>
      <div className={`home-card${dragging ? " dragging" : ""}`} data-testid="home-drop"
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); takeFile(e.dataTransfer.files?.[0]); }}>
        <label htmlFor="home-ask" className="sr-only">Ta demande</label>
        <textarea id="home-ask" name="enonce" rows={3} maxLength={20000} value={text}
          placeholder="Un exercice, une notion, une photo de ton cours…"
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
        <div className="home-row">
          <div className="home-sources">
            <label className="home-pill" data-visite="fichier">
              Fichier
              <input type="file" name="fichier" accept={FILE_ACCEPT} data-action="file-pick" hidden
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
      <p className="home-hint">Le mode s&apos;allume tout seul pendant que tu écris ; un clic le change.</p>
    </form>
  );
}
