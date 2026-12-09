"use client";
// B0a: who is there (null until the API answers), kept up to date by `refreshMe`.
import { useEffect, useState } from "react";

import { currentMe, onMe, type Me } from "@/lib/compte/account";

export function useMe(): Me | null {
  const [me, setMe] = useState<Me | null>(null);
  useEffect(() => {
    let on = true;
    void currentMe().then((m) => {
      if (on) setMe(m);
    });
    const off = onMe((m) => {
      if (on) setMe(m);
    });
    return () => {
      on = false;
      off();
    };
  }, []);
  return me;
}
