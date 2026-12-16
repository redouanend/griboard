"use client";
// P2: the small window of the time pill (the pill is clicked, or Enter / Space on it): the
// balance and its lessons, the rule of the minutes, « Avoir plus de minutes » (/offres) and
// « Mon compte ». Closed by Escape, a click elsewhere or a navigation; a light focus trap.
import Link from "next/link";
import { useEffect, useRef, type RefObject } from "react";

import type { PillWindow } from "@/lib/offers/pillWindow";

export function TimeWindow({ content, onClose, anchor }: { content: PillWindow; onClose: () => void; anchor: RefObject<HTMLElement | null> }) {
  const box = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    const first = box.current?.querySelector<HTMLElement>("a, button");
    first?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        onClose();
        anchor.current?.focus();
        return;
      }
      if (e.key !== "Tab" || !box.current) return;
      const items = Array.from(box.current.querySelectorAll<HTMLElement>("a, button"));
      if (!items.length) return;
      const [head, tail] = [items[0], items[items.length - 1]];
      if (e.shiftKey && document.activeElement === head) {
        e.preventDefault();
        tail.focus();
      } else if (!e.shiftKey && document.activeElement === tail) {
        e.preventDefault();
        head.focus();
      }
    };
    const onDown = (e: PointerEvent) => {
      const t = e.target as Node;
      if (box.current?.contains(t) || anchor.current?.contains(t)) return;
      onClose();
    };
    const onNav = () => onClose();
    window.addEventListener("keydown", onKey, true);
    document.addEventListener("pointerdown", onDown, true);
    window.addEventListener("popstate", onNav);
    return () => {
      window.removeEventListener("keydown", onKey, true);
      document.removeEventListener("pointerdown", onDown, true);
      window.removeEventListener("popstate", onNav);
    };
  }, [onClose, anchor]);
  return (
    <div className="time-window" ref={box} id="time-window" role="dialog" aria-modal="false" aria-labelledby="time-window-title" data-testid="time-window">
      <p className="time-window-balance" id="time-window-title">
        <strong>{content.balance}</strong>
        {content.lessons && <span> · {content.lessons}</span>}
      </p>
      <ul className="time-window-rules">
        {content.rules.map((r) => <li key={r}>{r}</li>)}
      </ul>
      <div className="time-window-actions">
        <Link href="/offres" className="time-window-more" data-action="time-window-offres" onClick={onClose}>Avoir plus de minutes</Link>
        <Link href="/compte" className="time-window-account" data-action="time-window-compte" onClick={onClose}>Mon compte</Link>
      </div>
    </div>
  );
}
