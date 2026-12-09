"use client";
// B0e: the reports of « Signaler un problème » (the last 100), for the admins only (API check).
import { useEffect, useState } from "react";

import { apiPath } from "@/lib/api";
import { CATEGORIES } from "@/lib/signalement/signalement";

interface Report {
  le: string;
  eleve: string;
  categorie: string;
  texte: string;
  lecon: string;
  tableau: string;
  etape: string;
  page: string;
}

const label = (c: string) => CATEGORIES.find((x) => x.value === c)?.label ?? c;

export function AdminReports() {
  const [list, setList] = useState<Report[] | null>(null);
  useEffect(() => {
    void fetch(apiPath("admin/signalements"), { credentials: "same-origin", cache: "no-store" })
      .then(async (res) => res.ok && setList(((await res.json()) as { signalements: Report[] }).signalements))
      .catch(() => {});
  }, []);
  if (!list) return null;
  return (
    <section className="connexion-card admin-card" data-testid="admin-reports" style={{ width: "min(760px, 100%)", textAlign: "left" }}>
      <h2>Signalements ({list.length})</h2>
      {list.length === 0 && <p>Aucun signalement.</p>}
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
        <tbody>
          {list.map((r, i) => (
            <tr key={`${r.le}-${i}`} data-report={r.categorie} style={{ borderTop: "1px solid #eee7da", verticalAlign: "top" }}>
              <td style={{ whiteSpace: "nowrap", paddingRight: 8 }}>{new Date(r.le).toLocaleString("fr-FR")}<br /><small>{r.eleve}</small></td>
              <td style={{ paddingRight: 8 }}><b>{label(r.categorie)}</b><br /><small>{[r.tableau, r.lecon, r.etape && `étape ${r.etape}`].filter(Boolean).join(" · ")}</small></td>
              <td style={{ whiteSpace: "pre-wrap" }}>{r.texte}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
