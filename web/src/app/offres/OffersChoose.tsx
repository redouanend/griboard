"use client";
// SEO1: « Choisir mon offre » on the page /offres opens the window « Passer à Major » (the
// payment, the CGV box and the account stay there, one place).
import { useState } from "react";

import { MajorDialog } from "@/components/offers/MajorDialog";

export function OffersChoose() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" className="offres-choose" data-action="offres-choose" aria-haspopup="dialog" onClick={() => setOpen(true)}>
        Choisir mon offre
      </button>
      {open && <MajorDialog onClose={() => setOpen(false)} />}
    </>
  );
}
