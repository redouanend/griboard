"use client";
// SEO1: the tab of a lesson says the title of its board (« La loi d'Ohm · Griboard »), written
// again when the title changes (another notion asked in the middle of the lesson).
import { useEffect } from "react";

import { tabTitle } from "./site";

export function useTabTitle(title: string | null | undefined): void {
  const t = (title ?? "").trim();
  useEffect(() => {
    if (t) document.title = tabTitle(t);
  }, [t]);
}
