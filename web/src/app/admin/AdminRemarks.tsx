"use client";
// BETA1: the remarks of the beta (the « Remarque » button of the lesson), the most recent
// first, with the lesson, the step and the moment, and the replay of the lesson when the
// student shared it. For the admins only (API check).
import { useEffect, useState } from "react";

import { apiPath } from "@/lib/api";

interface Remark {
  le: string;
  eleve: string;
  texte: string;
  lecon: string;
  tableau: string;
  etape: string;
  temps: number | null;
  partie: string;
  moment: number | null;
  tuteur: string;
  mode: string;
  navigateur: string;
  ecran: string;
  replay: string;
}

export function moment(s: number | null): string {
  if (s === null || s < 0) return "";
  const n = Math.round(s);
  return n >= 60 ? `${Math.floor(n / 60)} min ${String(n % 60).padStart(2, "0")} s` : `${n} s`;
}

export function AdminRemarks() {
  const [list, setList] = useState<Remark[] | null>(null);
  useEffect(() => {
    void fetch(apiPath("admin/remarques"), { credentials: "same-origin", cache: "no-store" })
      .then(async (res) => res.ok && setList(((await res.json()) as { remarques: Remark[] }).remarques))
      .catch(() => {});
  }, []);
  if (!list) return null;
  return (
    <section className="connexion-card admin-card" data-testid="admin-remarks">
      <h2>Remarques de la bêta ({list.length})</h2>
      <p className="admin-hint">Écrites pendant les leçons (bouton « Remarque »), la plus récente en haut. Un récapitulatif part chaque jour à ADMIN_EMAILS s&apos;il y en a eu.</p>
      {list.length === 0 && <p>Aucune remarque.</p>}
      <div className="admin-scroll">
        <table className="admin-table">
          <tbody>
            {list.map((r, i) => (
              <tr key={`${r.le}-${i}`} data-remark={r.lecon}>
                <td style={{ whiteSpace: "nowrap" }}>{new Date(r.le).toLocaleString("fr-FR")}<br /><small>{r.eleve}</small></td>
                <td>
                  <b>{r.tableau || r.lecon || "sans leçon"}</b>
                  <br /><small>{[
                    r.lecon && `leçon ${r.lecon}`,
                    r.etape && `étape ${r.etape}`,
                    r.temps !== null && (r.partie === "beat" || !r.partie) ? `temps ${r.temps + 1}` : r.partie,
                    r.moment !== null && `à ${moment(r.moment)}`,
                  ].filter(Boolean).join(" · ")}</small>
                  <br /><small>{[r.tuteur, r.mode, r.navigateur, r.ecran].filter(Boolean).join(" · ")}</small>
                  {r.replay && <><br /><a href={r.replay} data-action="remark-replay">Revoir la leçon</a></>}
                </td>
                <td style={{ whiteSpace: "pre-wrap" }}>{r.texte}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
