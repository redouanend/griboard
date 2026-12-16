"use client";
// P2 (Redouane's mock-up of 15/12, docs/design/offres-maquette.png): the page /offres in
// columns. « Choisis ton rythme », a switch Mensuel / Trimestriel / Annuel (Annuel first, its
// saving read in the grid), three columns (Essentiel, Plus « Conseillé », Intensif): the price
// per month, what is billed, « N min de tableau par mois · environ X leçons », the ticks, « Choisir … ».
// The Pass révision in a green band, then the free rule, the VAT and the CGV. Prices, minutes
// and names come from the grid of the API (`GET /offres`). Paying is unchanged (B0c): a small
// window with the CGV box, then the Stripe Checkout of the same lookup key.
import Link from "next/link";
import { useEffect, useRef, useState } from "react";

import { AccountDialog } from "@/components/compte/AccountDialog";
import { useCheckout } from "@/components/offers/useCheckout";
import { useGrid } from "@/components/offers/useGrid";
import { columnsOf, DEFAULT_PERIODE, discountOf, euros, freeRuleOf, INCLUDED, passOf, PERIODES, type Periode } from "@/lib/offers/offers";
import { VAT_LINE, type OfferId } from "@/lib/paiement/paiement";

interface Picked {
  id: OfferId;
  name: string;
  price: string;
  detail: string;
}

export function OffersBoard() {
  const grid = useGrid();
  const [period, setPeriod] = useState<Periode>(DEFAULT_PERIODE);
  const [picked, setPicked] = useState<Picked | null>(null);
  const columns = columnsOf(grid, period);
  const pass = passOf(grid);
  return (
    <>
      <h1>Choisis ton rythme</h1>
      <p className="offres-lead">Sans engagement. Tu peux changer ou arrêter quand tu veux.</p>
      <div className="offres-switch-wrap">
        <div className="offres-switch" role="group" aria-label="Facturation" data-testid="offres-periods">
          {PERIODES.map((p) => {
            const off = discountOf(grid, p.id);
            return (
              <button key={p.id} type="button" data-action="offres-period" data-period={p.id} aria-pressed={period === p.id} onClick={() => setPeriod(p.id)}>
                {p.label}
                {off > 0 && (
                  <em className="offres-off" data-testid={`offres-off-${p.id}`} title={`Jusqu'à ${off} % de moins qu'en mensuel`}>
                    −{off} %
                  </em>
                )}
              </button>
            );
          })}
        </div>
      </div>
      <ul className="offres-grid">
        {columns.map((c) => (
          <li key={c.id} className={c.featured ? "featured" : undefined} data-offre={c.offre} data-offer={c.id}>
            {c.featured && <span className="offres-badge">Conseillé</span>}
            <h2>{c.name}</h2>
            <p className="offres-phrase">{c.phrase}</p>
            <p className="offres-price">
              <strong>{euros(c.cents)}</strong> <small>/ mois</small>
            </p>
            <p className="offres-billed">{c.billed}</p>
            <p className="offres-minutes">
              <b>{Math.round(c.minutes)} min</b> de tableau par mois · environ {c.lessons} leçons
            </p>
            <ul className="offres-ticks">
              {INCLUDED.map((t) => <li key={t}>{t}</li>)}
            </ul>
            <button type="button" className="offres-choose" data-action="offres-choose" aria-haspopup="dialog" onClick={() => setPicked({ id: c.id, name: c.name, price: `${euros(c.cents)} / mois`, detail: c.billed })}>
              Choisir {c.name}
            </button>
          </li>
        ))}
      </ul>
      <section className="offres-pass" data-testid="offres-pass" data-offer="pass">
        <div>
          <h2>{pass.name}</h2>
          <p>{pass.minutes} min de tableau pendant {pass.jours} jours, payé une fois. Idéal la semaine d&apos;un examen.</p>
        </div>
        <button type="button" data-action="offres-choose" aria-haspopup="dialog" onClick={() => setPicked({ id: "pass", name: pass.name, price: euros(pass.cents), detail: `Payé une fois · ${pass.minutes} min de tableau pendant ${pass.jours} jours` })}>
          Prendre le pass · {euros(pass.cents)}
        </button>
      </section>
      <p className="offres-free" data-testid="offres-free">
        {freeRuleOf(grid)}
        <br />
        {VAT_LINE} · <Link href="/cgv">Conditions générales de vente</Link>
      </p>
      {picked && <OfferCheckout picked={picked} onClose={() => setPicked(null)} />}
    </>
  );
}

/** The CGV box and « Payer », for the offer chosen (then Stripe). */
function OfferCheckout({ picked, onClose }: { picked: Picked; onClose: () => void }) {
  const { terms, setTerms, note, account, setAccount, busy, choose } = useCheckout();
  const close = useRef<HTMLButtonElement | null>(null);
  useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    close.current?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      window.removeEventListener("keydown", onKey);
      before?.focus?.();
    };
  }, [onClose]);
  return (
    <div className="offres-back" onClick={(e) => e.target === e.currentTarget && onClose()}>
      <section className="offres-pay" role="dialog" aria-modal="true" aria-labelledby="offres-pay-title" data-testid="offres-pay" data-offer={picked.id}>
        <button type="button" className="offres-pay-close" ref={close} aria-label="Fermer" onClick={onClose}>×</button>
        <h2 id="offres-pay-title">{picked.name}</h2>
        <p className="offres-pay-price">{picked.price}</p>
        <p className="offres-pay-detail">{picked.detail}</p>
        <label className="offres-pay-terms">
          <input type="checkbox" data-action="offres-cgv" checked={terms} onChange={(e) => setTerms(e.target.checked)} />
          <span>
            J&apos;ai 15 ans ou plus, j&apos;accepte les <a href="/cgv" target="_blank">conditions de vente (CGV)</a> et je demande que
            le service commence tout de suite (rétractation : seulement la part non utilisée).
          </span>
        </label>
        <button type="button" className="offres-pay-go" data-action="offres-pay" disabled={busy} onClick={() => void choose(picked.id)}>
          Payer
        </button>
        <p className="offres-pay-note" role="status" data-testid="offres-pay-note">{note}</p>
      </section>
      {account && <AccountDialog reason="payer" onClose={() => setAccount(false)} />}
    </div>
  );
}
