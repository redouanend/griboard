"use client";
// A3: the stars given at the end of the lessons: the average of the last 7 days and the last
// ratings with their lesson (admins only, checked by the API).
import { useEffect, useState } from "react";

import { apiPath } from "@/lib/api";

interface Rating {
  le: string;
  eleve: string;
  etoiles: number;
  commentaire: string;
  lecon: string;
  tableau: string;
}
interface Ratings {
  moyenne_7j: number | null;
  nombre_7j: number;
  dernieres: Rating[];
}

export const starsText = (n: number) => "★".repeat(n) + "☆".repeat(Math.max(0, 5 - n));

export function AdminRatings() {
  const [data, setData] = useState<Ratings | null>(null);
  useEffect(() => {
    void fetch(apiPath("admin/notes"), { credentials: "same-origin", cache: "no-store" })
      .then(async (res) => res.ok && setData((await res.json()) as Ratings))
      .catch(() => {});
  }, []);
  if (!data) return null;
  return (
    <section className="connexion-card admin-card" data-testid="admin-ratings" style={{ width: "min(760px, 100%)", textAlign: "left" }}>
      <h2>Notes des leçons</h2>
      <p data-testid="admin-ratings-week">
        {data.moyenne_7j === null
          ? "Aucune note ces 7 derniers jours."
          : `Moyenne sur 7 jours : ${data.moyenne_7j.toLocaleString("fr-FR")} / 5 (${data.nombre_7j} note${data.nombre_7j > 1 ? "s" : ""})`}
      </p>
      <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
        <tbody>
          {data.dernieres.map((r) => (
            <tr key={r.lecon} data-rating={r.etoiles} style={{ borderTop: "1px solid #eee7da", verticalAlign: "top" }}>
              <td style={{ whiteSpace: "nowrap", paddingRight: 8 }}>{new Date(r.le).toLocaleString("fr-FR")}<br /><small>{r.eleve || "compte effacé"}</small></td>
              <td style={{ whiteSpace: "nowrap", paddingRight: 8, color: "#c98a12" }} aria-label={`${r.etoiles} sur 5`}>{starsText(r.etoiles)}</td>
              <td><b>{r.tableau || "Leçon"}</b> <small>{r.lecon}</small>{r.commentaire && <><br /><span style={{ whiteSpace: "pre-wrap" }}>{r.commentaire}</span></>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
