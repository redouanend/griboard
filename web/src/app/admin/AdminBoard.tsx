"use client";
// B0h: the full admin page (read only; the API checks ADMIN_EMAILS): revenue, subscribers, cost
// and cost per minute counted, margin, then the students (sort by a column, search).
import { useEffect, useMemo, useState } from "react";

import { COLUMNS, creditLines, day, eur, fetchBoard, FOLLOW_WINDOWS, percent, rolesOf, startsLine, searchRows, sortRows, tokens, usd, type Board, type SortKey, type Windows } from "@/lib/admin/admin";

const three = (w: Windows, show: (v: number) => string) => `${show(w.jour)} · ${show(w.mois)} · ${show(w.total)}`;
const perMinute = (v: number | null) => (v === null ? "—" : usd(v, 4));

export function AdminBoard() {
  const [board, setBoard] = useState<Board | null>(null);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState<{ key: SortKey; up: boolean }>({ key: "inscrit", up: false });
  useEffect(() => {
    let on = true;
    void fetchBoard().then((a) => {
      if (!on) return;
      if (a.ok) setBoard(a.board);
      else setError(a.message);
    });
    return () => {
      on = false;
    };
  }, []);
  const rows = useMemo(() => (board ? sortRows(searchRows(board.eleves, query), sort.key, sort.up) : []), [board, query, sort]);
  if (error) return <p className="connexion-card" role="alert" data-testid="admin-refused">{error}</p>;
  if (!board) return <p className="connexion-card">Chargement…</p>;
  const ca = board.chiffre_affaires;
  const cost = board.cout;
  return (
    <section className="connexion-card admin-card admin-board" data-testid="admin-board">
      <h1>Admin · {new Date(board.jour).toLocaleDateString("fr-FR")}</h1>
      <p className="admin-hint">Jour et mois de Paris. Chaque case : jour · mois · total.</p>
      <div className="admin-tiles">
        {creditLines(board.credit_epuise).length > 0 && (
          <div data-testid="admin-credit" role="alert">
            <span>Fournisseur de voix</span>
            {creditLines(board.credit_epuise).map((line) => (
              <b key={line} className="admin-alert">{line}</b>
            ))}
            <small>voix coupée 10 min après le refus, puis un nouvel essai</small>
          </div>
        )}
        <div data-testid="admin-revenue">
          <span>Chiffre d&apos;affaires net</span>
          <b>{three(ca.net, eur)}</b>
          <small>recettes {three(ca.recettes, eur)} · remboursements {three(ca.remboursements, eur)}</small>
        </div>
        <div data-testid="admin-subscribers">
          <span>Abonnés actifs</span>
          <b>{board.abonnes.total}</b>
          <small>{Object.entries(board.abonnes.par_offre).map(([k, n]) => `${ca.par_offre[k]?.nom ?? k} ${n}`).join(" · ") || "aucun"}</small>
        </div>
        <div data-testid="admin-cost">
          <span>Coût (modèles et voix)</span>
          <b>{three(cost.usd, (v) => usd(v))}</b>
          <small>hors leçons {three(cost.hors_lecons_usd, (v) => usd(v))}{cost.admin_usd && <> · dont admin {three(cost.admin_usd, (v) => usd(v))}</>} · plafond du jour {usd(cost.plafond_jour_usd)}</small>
        </div>
        <div data-testid="admin-per-minute">
          <span>Coût par minute décomptée</span>
          <b>{perMinute(cost.par_minute_usd.jour)} · {perMinute(cost.par_minute_usd.mois)} · {perMinute(cost.par_minute_usd.total)}</b>
          <small>minutes décomptées {three(cost.minutes, (v) => v.toFixed(1))}</small>
        </div>
        <div data-testid="admin-margin">
          <span>Marge totale</span>
          <b>{eur(board.marge_eur)}</b>
          <small>
            après Stripe ({eur(ca.frais_stripe_eur)}), cotisations {Math.round(board.reglages.cotisations * 1000) / 10} %, coût à {board.reglages.eur_par_usd} €/$
          </small>
        </div>
      </div>
      {board.suivi && <FollowedCosts follow={board.suivi} />}
      <h2>Par offre</h2>
      <table className="admin-table" data-testid="admin-per-offer">
        <thead><tr><th align="left">Offre</th><th align="right">Jour</th><th align="right">Mois</th><th align="right">Total</th></tr></thead>
        <tbody>
          {Object.entries(ca.par_offre).map(([k, v]) => (
            <tr key={k} data-offer={k}><td>{v.nom}</td><td align="right">{eur(v.jour)}</td><td align="right">{eur(v.mois)}</td><td align="right">{eur(v.total)}</td></tr>
          ))}
          {Object.keys(ca.par_offre).length === 0 && <tr><td colSpan={4}>Aucun paiement.</td></tr>}
        </tbody>
      </table>
      <h2>Élèves ({rows.length}/{board.eleves.length})</h2>
      <input type="search" className="admin-search" placeholder="Chercher un e-mail, un prénom, une offre…" aria-label="Chercher un élève" data-testid="admin-search" value={query} onChange={(e) => setQuery(e.target.value)} />
      <div className="admin-scroll">
        <table className="admin-table" data-testid="admin-students">
          <thead>
            <tr>
              {COLUMNS.map((c) => (
                <th key={c.key} align={c.numeric ? "right" : "left"} aria-sort={sort.key === c.key ? (sort.up ? "ascending" : "descending") : "none"}>
                  <button type="button" data-sort={c.key} onClick={() => setSort({ key: c.key, up: sort.key === c.key ? !sort.up : !c.numeric })}>
                    {c.label}{sort.key === c.key ? (sort.up ? " ↑" : " ↓") : ""}
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} data-student={r.email}>
                <td>{r.email}{r.admin && <small className="admin-badge" data-field="admin"> admin</small>}</td>
                <td>{r.prenom || "—"}</td>
                <td>{day(r.inscrit)}</td>
                <td>{day(r.visite)}</td>
                <td data-field="offre">{r.offre_nom}{r.resiliation && <small className="admin-cancel" data-field="resiliation"> résiliation prévue</small>}</td>
                <td>{day(r.fin)}</td>
                <td align="right">{r.minutes_total} <small>(mois {r.minutes_mois})</small></td>
                <td align="right">{r.minutes_restantes}</td>
                <td align="right">{three(r.cout_usd, (v) => usd(v))}</td>
                <td align="right" data-field="ca">{eur(r.ca_eur)}</td>
                <td align="right" data-field="marge" className={r.marge_eur < 0 ? "admin-loss" : ""}>{eur(r.marge_eur)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

/** P1: the costs followed, today and over the last 7 days (read from the journals). */
function FollowedCosts({ follow }: { follow: NonNullable<Board["suivi"]> }) {
  const windows = FOLLOW_WINDOWS.map((w) => ({ ...w, f: follow[w.key] }));
  const roles = rolesOf({ jour: follow.jour, semaine: follow.semaine });
  const alert = windows.filter((w) => w.f.alerte_escalade);
  return (
    <>
      <h2>Coûts suivis</h2>
      {alert.length > 0 && (
        <p className="admin-alert" role="alert" data-testid="admin-escalation-alert">
          Escalade vers Sonnet au-dessus de {percent(follow.seuil_escalade)} : {alert.map((w) => `${w.label.toLowerCase()} ${percent(w.f.part_escalade)}`).join(" · ")}.
        </p>
      )}
      <table className="admin-table" data-testid="admin-follow">
        <thead><tr><th align="left">Mesure</th>{windows.map((w) => <th key={w.key} align="right">{w.label}</th>)}</tr></thead>
        <tbody>
          <tr data-row="escalade">
            <td>Étapes passées à Sonnet</td>
            {windows.map((w) => <td key={w.key} align="right" className={w.f.alerte_escalade ? "admin-loss" : ""}>{percent(w.f.part_escalade)} <small>({w.f.etapes_escaladees}/{w.f.etapes})</small></td>)}
          </tr>
          <tr data-row="cache">
            <td>Phrases de voix servies par le cache</td>
            {windows.map((w) => <td key={w.key} align="right">{percent(w.f.part_cache_voix)} <small>({w.f.phrases_cache}/{w.f.phrases_voix})</small></td>)}
          </tr>
          <tr data-row="minute">
            <td>Coût moyen d&apos;une minute de leçon</td>
            {windows.map((w) => <td key={w.key} align="right">{w.f.cout_minute_usd === null ? "—" : usd(w.f.cout_minute_usd, 4)} <small>({w.f.lecons} leçons, {w.f.minutes_lecon.toFixed(1)} min)</small></td>)}
          </tr>
          <tr data-row="departs">
            <td>Départs refusés (temps perdu)</td>
            {windows.map((w) => <td key={w.key} align="right">{startsLine(w.f)}</td>)}
          </tr>
          <tr data-row="stt">
            <td>Reconnaissance vocale (minutes envoyées)</td>
            {windows.map((w) => <td key={w.key} align="right">{w.f.stt_minutes_envoyees === undefined ? "—" : `${w.f.stt_minutes_envoyees.toFixed(2)} min`} <small>({usd(w.f.jetons_par_role.stt?.cout_usd ?? 0)})</small></td>)}
          </tr>
          <tr data-row="hors-contrat">
            <td>Champs hors contrat (décisions, jugements)</td>
            {windows.map((w) => <td key={w.key} align="right">{w.f.hors_contrat}</td>)}
          </tr>
          {roles.map((r) => (
            <tr key={r} data-role={r}>
              <td>Jetons · {r}</td>
              {windows.map((w) => {
                const t = w.f.jetons_par_role[r];
                return <td key={w.key} align="right">{t ? <>{tokens(t.total)} <small>(entrée {tokens(t.entree)}, cache {tokens(t.cache)}, sortie {tokens(t.sortie)} · {usd(t.cout_usd)})</small></> : "—"}</td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}
