"use client";
// SEC2: the accounts of one real address (no `+tag`, no Gmail dots) created before SEC2, the
// oldest first. Never merged by the code: the admin decides. Hidden when there is none.
import { useEffect, useState } from "react";

import { apiPath } from "@/lib/api";

interface Account {
  email: string;
  cree: string | null;
  derniere_connexion: string | null;
  offre: string;
  cle: boolean;
}

interface Group {
  adresse: string;
  comptes: Account[];
}

function day(iso: string | null): string {
  return iso ? new Date(iso).toLocaleDateString("fr-FR") : "";
}

export function AdminDuplicates() {
  const [list, setList] = useState<Group[] | null>(null);
  useEffect(() => {
    void fetch(apiPath("admin/doublons"), { credentials: "same-origin", cache: "no-store" })
      .then(async (res) => res.ok && setList(((await res.json()) as { doublons: Group[] }).doublons))
      .catch(() => {});
  }, []);
  if (!list || list.length === 0) return null;
  return (
    <section className="connexion-card admin-card" data-testid="admin-duplicates">
      <h2>Comptes en double ({list.length})</h2>
      <p className="admin-hint">Une même adresse réelle (sans « +… », et sans les points pour Gmail), plusieurs comptes créés avant le 16/12. Rien n&apos;est fusionné : la nouvelle connexion va sur le plus ancien, chaque autre compte se connecte encore avec sa propre adresse.</p>
      <div className="admin-scroll">
        <table className="admin-table">
          <tbody>
            {list.map((g) => (
              <tr key={g.adresse}>
                <td><b>{g.adresse}</b></td>
                <td>
                  {g.comptes.map((a) => (
                    <div key={a.email}>
                      {a.email} <small>· créé le {day(a.cree)} · vu le {day(a.derniere_connexion)}{a.offre && ` · ${a.offre}`}{a.cle ? " · principal" : ""}</small>
                    </div>
                  ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
