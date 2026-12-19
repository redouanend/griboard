"use client";
// BETA1: « Remarque », to note remarks during the lesson without hiding the board. A small
// button in a free corner; a click (or R when no field has the focus) opens a small bubble
// beside it, the focus inside; nothing else moves and the lesson goes on (no pause). Enter
// sends (Shift+Enter: a new line), Escape closes without sending, a click elsewhere closes and
// keeps the draft; once sent, « ✓ Noté » for 1.5 s. While the bubble is open the lesson's
// microphone and shortcuts do not react (`onOpen`). Shown when the API says so (GET /beta).
import { useEffect, useLayoutEffect, useRef, useState } from "react";

import {
  bubbleKey, bubbleStep, CLOSED, NOTED, NOTED_MS, opensBubble, placeBubble, placeButton, readBeta, REMARK_MAX, sendRemark,
  type Box, type Bubble, type BubbleEvent, type RemarkWhere,
} from "@/lib/remarques/remarques";

import "./remarques.css";

const BUBBLE_MAX_PX = 220; // the bubble grows with the text up to this height, then scrolls
const BUBBLE_W = 320;
const SUBTITLE_BAND = 132; // px from the bottom: the subtitle's band (lecon.css, `.subtitle`)
const SUBTITLE_BAND_COMPACT = 104;
const PLACE_MS = 500; // the button follows the playback pill (its width changes)
/** What the bubble never covers: what is written on the board, the subtitles, the controls,
 * Gribou, the « Tourne ton téléphone » screen. */
const OBSTACLES = ".lesson-frame [data-el], .subtitle .pill, .gribou-subtitle, [data-cover], .chrome-pill, .gribou, .zoom-ctl, .rotate > *";

function boxOf(el: Element): Box {
  const r = el.getBoundingClientRect();
  return { left: r.left, top: r.top, width: r.width, height: r.height };
}

/** Where a subtitle may come during the next beats (centred, 78 % of the width at most, just
 * above the bottom controls; up to 2 lines on a phone), kept free even when none is shown. */
function subtitleBand(): Box {
  const w = window.innerWidth;
  const h = window.innerHeight;
  const compact = !!document.querySelector('.lesson[data-compact="1"]');
  const band = compact ? SUBTITLE_BAND_COMPACT : SUBTITLE_BAND;
  return { left: w * 0.11, top: h - band, width: w * 0.78, height: band };
}

function obstacles(): Box[] {
  const shown = [...document.querySelectorAll(OBSTACLES)].map(boxOf).filter((b) => b.width > 0 && b.height > 0);
  return document.querySelector(".lesson-frame") ? [...shown, subtitleBand()] : shown;
}

function PencilIcon() {
  return (
    <svg width="15" height="15" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 20h4L19 9l-4-4L4 16v4z" />
      <path d="M13.5 6.5l4 4" />
    </svg>
  );
}

export function RemarkButton({ where, onOpen, enabled }: {
  where: () => RemarkWhere; // read at the moment the remark is sent
  onOpen?: (open: boolean) => void;
  enabled?: boolean; // forced (tests); else GET /beta
}) {
  const [shown, setShown] = useState(enabled ?? false);
  const [bubble, setBubble] = useState<Bubble>(CLOSED);
  const [busy, setBusy] = useState(false);
  const [noted, setNoted] = useState(false);
  const [error, setError] = useState("");
  const wrap = useRef<HTMLDivElement>(null);
  const field = useRef<HTMLTextAreaElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const bubbleRef = useRef<HTMLDivElement>(null);
  const [at, setAt] = useState<{ left: number; top: number } | null>(null);
  const [bubbleAt, setBubbleAt] = useState<{ left: number; top: number } | null>(null);
  const go = (e: BubbleEvent) => setBubble((b) => bubbleStep(b, e));

  useEffect(() => {
    if (enabled !== undefined) return;
    let alive = true;
    void readBeta().then((on) => alive && setShown(on));
    return () => {
      alive = false;
    };
  }, [enabled]);

  // the button: just left of the playback pill, in the bottom band of the controls
  useEffect(() => {
    if (!shown) return;
    const place = () => {
      const pill = document.querySelector(".lesson .bottom-right");
      const anchor = pill ? boxOf(pill) : null;
      const b = buttonRef.current;
      const size = b ? { width: b.offsetWidth, height: b.offsetHeight } : { width: 100, height: 28 };
      const bar = document.querySelector(".lesson .lesson-controls");
      const arrow = document.querySelector(".lesson .step-next");
      const next = placeButton(anchor && anchor.width > 0 ? anchor : null, size, { width: window.innerWidth, height: window.innerHeight }, bar ? boxOf(bar) : null, arrow ? boxOf(arrow) : null);
      setAt((now) => (now && now.left === next.left && now.top === next.top ? now : next));
    };
    place();
    const timer = window.setInterval(place, PLACE_MS);
    window.addEventListener("resize", place);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("resize", place);
    };
  }, [shown]);

  useEffect(() => onOpen?.(bubble.open), [bubble.open]); // eslint-disable-line react-hooks/exhaustive-deps -- told on change only

  // R opens it (no field focused, no window open); a click elsewhere closes it (draft kept)
  useEffect(() => {
    if (!shown) return;
    const key = (e: KeyboardEvent) => {
      if (bubble.open || !opensBubble(e) || document.querySelector('[role="dialog"][aria-modal="true"]')) return;
      e.preventDefault();
      e.stopPropagation(); // never a « typed » interruption of the lesson
      setError("");
      go({ kind: "open" });
    };
    const down = (e: PointerEvent) => {
      if (bubble.open && !wrap.current?.contains(e.target as Node)) go({ kind: "outside" });
    };
    document.addEventListener("keydown", key, true);
    document.addEventListener("pointerdown", down, true);
    return () => {
      document.removeEventListener("keydown", key, true);
      document.removeEventListener("pointerdown", down, true);
    };
  }, [shown, bubble.open]);

  useEffect(() => {
    if (!noted) return;
    const t = window.setTimeout(() => setNoted(false), NOTED_MS);
    return () => window.clearTimeout(t);
  }, [noted]);

  // the focus in the field at the opening; the field grows with its text
  const placed = bubbleAt !== null; // a hidden field cannot take the focus: once placed
  useEffect(() => {
    if (bubble.open && placed) field.current?.focus({ preventScroll: true });
  }, [bubble.open, placed]);
  const height = useRef(0);
  useLayoutEffect(() => {
    const f = field.current;
    if (!f) {
      height.current = 0;
      return setBubbleAt(null);
    }
    f.style.height = "auto";
    f.style.height = `${Math.min(BUBBLE_MAX_PX, f.scrollHeight)}px`;
    // placed at the opening, and again only when it grows (it never jumps while typing)
    const h = bubbleRef.current?.offsetHeight ?? 0;
    if (h === height.current || !buttonRef.current) return;
    height.current = h;
    const view = { width: window.innerWidth, height: window.innerHeight };
    setBubbleAt(placeBubble(boxOf(buttonRef.current), { width: BUBBLE_W, height: h }, view, obstacles()));
  }, [bubble.draft, bubble.open, error]);

  if (!shown) return null;

  const send = async () => {
    const text = bubble.draft.trim();
    if (!text || busy) return;
    setBusy(true);
    setError("");
    const out = await sendRemark(text, where());
    setBusy(false);
    if (out.ok) {
      go({ kind: "sent" });
      setNoted(true);
    } else setError(out.message);
  };
  const onKey = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    e.stopPropagation(); // the lesson's shortcuts never see what is typed here
    const a = bubbleKey(e.nativeEvent);
    if (a === "send") {
      e.preventDefault();
      void send();
    } else if (a === "close") {
      e.preventDefault();
      setError("");
      go({ kind: "escape" });
      wrap.current?.querySelector<HTMLElement>('[data-action="remark"]')?.focus({ preventScroll: true });
    }
  };

  return (
    <div ref={wrap} className="remark" data-testid="remark" data-open={bubble.open ? "1" : "0"}>
      <button ref={buttonRef} type="button" className="remark-btn" style={at ? { left: at.left, top: at.top } : { right: 12, bottom: 12 }} data-action="remark" aria-expanded={bubble.open} aria-controls="remark-bubble"
        title="Noter une remarque pour l'équipe (R) : la leçon continue" onClick={() => { setError(""); go(bubble.open ? { kind: "outside" } : { kind: "open" }); }}>
        <PencilIcon /><span>Remarque</span>
      </button>
      {noted && <span className="remark-noted" role="status" data-testid="remark-noted"
        style={at ? { left: at.left, top: at.top - 30 } : { right: 12, bottom: 46 }}>{NOTED}</span>}
      {bubble.open && (
        <div ref={bubbleRef} id="remark-bubble" className="remark-bubble" data-testid="remark-bubble"
          style={bubbleAt ? { left: bubbleAt.left, top: bubbleAt.top } : { visibility: "hidden", left: 0, top: 0 }}>
          <textarea ref={field} rows={3} maxLength={REMARK_MAX} value={bubble.draft} data-field="remark-text"
            aria-label="Ta remarque (Entrée pour envoyer, Maj+Entrée pour aller à la ligne, Échap pour fermer)"
            placeholder="Ta remarque… (Entrée : envoyer)" disabled={busy}
            onChange={(e) => go({ kind: "type", text: e.target.value })} onKeyDown={onKey} />
          {error && <p className="remark-error" role="alert" data-testid="remark-error">{error}</p>}
        </div>
      )}
    </div>
  );
}
