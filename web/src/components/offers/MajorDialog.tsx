"use client";
// S14d: the window « Passer à Major »: four cards (the monthly one put forward), prices and
// minutes of the beta grid (lib/offers/offers.ts), one line of comparison with a private
// teacher, « Je suis étudiant », « Envoyer à mes parents ». NO payment yet (Stripe: B0).
// C2: « Je suis étudiant » adds a fifth card in the same style (« Étudiant »): a box « Je
// certifie être étudiant », « Choisir » usable only once it is ticked (still no payment).
// B0c: « Choisir » / « Passer à Major » open the Stripe Checkout of the offer (an account
// first). « TVA non applicable ».
// B0e: the box « 15 ans et plus, CGV, service tout de suite » before any payment (kept by the
// API with its version and date); links to the CGV and the privacy policy.
// B0h: prices and minutes from the grid of the API (`GET /offres`, one source).
// T1 (DECISIONS 10/12 3 h 30, Redouane's mock-up): a switch Mensuel / Trimestriel / Annuel, then
// three cards (Essentiel, Plus framed, Intensif): an icon, the name, the minutes per month, one
// line, three ticks, the price per month and how it is billed. The Pass révision apart, under
// the cards. The Étudiant offer is gone.
import { useEffect, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";

import { AccountDialog } from "@/components/compte/AccountDialog";
import { useMe } from "@/components/compte/useMe";
import { currentBalance, onBalance, takeBonus, type Bonus } from "@/lib/temps/temps";
import { ASSETS, cardsOf, comparisonOf, euros, INCLUDED, minutesRangeOf, passOf, PERIODES, type OffreKey, type Periode } from "@/lib/offers/offers";
import { checkout, VAT_LINE, withoutPayment, type OfferId } from "@/lib/paiement/paiement";

import { useGrid } from "./useGrid";

export function MajorDialog({ onClose }: { onClose: () => void }) {
  const [period, setPeriod] = useState<Periode>("mensuel");
  const [terms, setTerms] = useState(false); // B0e: the CGV box
  const [note, setNote] = useState("");
  const [account, setAccount] = useState(false); // B0a: an account to pay
  const me = useMe();
  const grid = useGrid();
  const cards = cardsOf(grid, period);
  const pass = passOf(grid);
  const [fewest, most] = minutesRangeOf(grid);
  const COMPARISON = comparisonOf(grid);
  const [bonus, setBonus] = useState<Bonus | null>(null); // B0b: the social bonus (BONUS_RESEAUX)
  useEffect(() => {
    let on = true;
    void currentBalance().then((b) => on && setBonus(b.bonus));
    const off = onBalance((b) => on && setBonus(b.bonus));
    return () => {
      on = false;
      off();
    };
  }, []);
  const claim = async () => {
    const got = await takeBonus();
    setNote(got?.granted ? `Merci ! ${bonus?.minutes ?? 20} minutes ajoutées.` : "Le bonus n'a pas pu être ajouté.");
  };
  const close = useRef<HTMLButtonElement | null>(null);
  useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    close.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.stopPropagation();
      onClose();
    };
    window.addEventListener("keydown", onKey, true);
    return () => {
      window.removeEventListener("keydown", onKey, true);
      before?.focus?.();
    };
  }, [onClose]);
  const [busy, setBusy] = useState(false);
  const choose = async (offer: OfferId) => {
    if (!me?.comptes) {
      setNote("Le paiement n'est pas disponible ici.");
      return;
    }
    if (!me.connecte) {
      setAccount(true);
      return;
    }
    if (!terms) {
      setNote("Coche la case des conditions de vente (CGV) pour continuer.");
      return;
    }
    setBusy(true);
    setNote("");
    const out = await checkout(offer, withoutPayment(window.location));
    if (out.ok) {
      window.location.assign(out.url);
      return;
    }
    setBusy(false);
    setNote(out.message);
  };
  return createPortal(
    <div className="major-back" data-testid="major-dialog" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="major" role="dialog" aria-modal="true" aria-labelledby="major-title">
        <div className="major-head">
          <div>
            <h2 id="major-title">Griboard Major</h2>
            <p>De {fewest} à {most} minutes de tableau par mois, avec ton tuteur, à toute heure.</p>
          </div>
          <button type="button" className="major-close" ref={close} aria-label="Fermer" data-action="major-close" onClick={onClose}>×</button>
        </div>
        <div className="major-periods" role="group" aria-label="Facturation" data-testid="major-periods">
          {PERIODES.map((p) => (
            <button key={p.id} type="button" data-action="major-period" data-period={p.id} aria-pressed={period === p.id} onClick={() => setPeriod(p.id)}>
              {p.label}
            </button>
          ))}
        </div>
        <ul className="major-grid">
          {cards.map((o) => (
            <li key={o.id} className={o.featured ? "featured" : ""} data-offer={o.id} data-offre={o.offre}>
              <OfferIcon offre={o.offre} />
              <span className="major-name">{o.name}</span>
              <span className="major-minutes">{o.minutes} minutes par mois</span>
              <span className="major-phrase">{o.phrase}</span>
              <ul className="major-ticks">
                {INCLUDED.map((t) => <li key={t}>{t}</li>)}
              </ul>
              <span className="major-price">{euros(o.cents)}<small> /mois</small></span>
              <span className="major-billing">{o.billing}</span>
              <button type="button" data-action="major-choose" disabled={busy} onClick={() => void choose(o.id)}>Choisir</button>
            </li>
          ))}
        </ul>
        <div className="major-pass" data-offer="pass" data-testid="major-pass">
          <div>
            <span className="major-name">{pass.name}</span>
            <span className="major-pass-line">{pass.minutes} minutes pendant {pass.jours} jours, payé une fois, sans abonnement</span>
          </div>
          <span className="major-price">{euros(pass.cents)}</span>
          <button type="button" data-action="major-choose" disabled={busy} onClick={() => void choose("pass")}>Choisir</button>
        </div>
        <p className="major-compare" data-testid="major-compare">
          <span><b>Prof particulier</b> ≈ {COMPARISON.teacher} €/h · <b className="major-t">Major</b> ≈ {COMPARISON.major} €/h</span>
          {ASSETS.map((a) => <span key={a} className="major-asset">· {a}</span>)}
        </p>
        {bonus && (
          <p className="major-bonus" data-testid="major-bonus">
            <span>{bonus.minutes} min offertes : suis Gribou</span>
            {bonus.instagram && <a href={bonus.instagram} target="_blank" rel="noopener noreferrer">Instagram</a>}
            {bonus.tiktok && <a href={bonus.tiktok} target="_blank" rel="noopener noreferrer">TikTok</a>}
            <button type="button" data-action="bonus-done" onClick={() => void claim()}>C&apos;est fait</button>
          </p>
        )}
        <label className="major-terms" data-testid="major-terms">
          <input type="checkbox" data-action="major-cgv" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
          <span>
            J&apos;ai 15 ans ou plus, j&apos;accepte les <a href="/cgv" target="_blank">conditions de vente (CGV)</a> et je demande que
            le service commence tout de suite (rétractation : seulement la part non utilisée).
          </span>
        </label>
        <p className="major-vat" data-testid="major-vat">
          {VAT_LINE} · <a href="/cgv" target="_blank" data-legal="cgv">CGV</a> · <a href="/confidentialite" target="_blank" data-legal="confidentialite">Confidentialité</a>
        </p>
        <div className="major-foot">
          {/* no action yet: the page for the parents comes with the payment (bloc J) */}
          <button type="button" className="major-parents" data-action="major-parents">Envoyer à mes parents</button>
        </div>
        <p className="major-note" role="status" data-testid="major-note">{note}</p>
      </section>
      {account && <AccountDialog reason="payer" onClose={() => setAccount(false)} />}
    </div>,
    document.body,
  );
}

/** T1: the icon of a card (drawn with the felt pen, one colour). */
function OfferIcon({ offre }: { offre: OffreKey }) {
  const paths: Record<OffreKey, ReactNode> = {
    // a pencil
    essentiel: <path d="M5 19l1.2-4.4L15.8 5a2 2 0 0 1 2.8 0l.4.4a2 2 0 0 1 0 2.8L9.4 17.8 5 19zM14 6.8l3.2 3.2" />,
    // a curve that rises
    plus: <path d="M4 18l5-5 3.5 3L20 8M15 8h5v5" />,
    // a rocket
    intensif: <path d="M12 3c3.5 2 5 5.5 4.5 10l-2.5 2.5h-4L7.5 13C7 8.5 8.5 5 12 3zM12 9.5v.01M9.5 15.5L7 20l3-1.5M14.5 15.5L17 20l-3-1.5" />,
  };
  return (
    <span className="major-icon" aria-hidden="true">
      <svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
        {paths[offre]}
      </svg>
    </span>
  );
}
