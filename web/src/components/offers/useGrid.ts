"use client";
// B0h: the grid of the offers (prices, minutes) served by the API (`GET /offres`, one source):
// the default copy first, then the API's answer.
import { useEffect, useState } from "react";

import { DEFAULT_GRID, fetchGrid, type Grid } from "@/lib/offers/offers";

export function useGrid(): Grid {
  const [grid, setGrid] = useState<Grid>(DEFAULT_GRID);
  useEffect(() => {
    let on = true;
    void fetchGrid().then((g) => on && setGrid(g));
    return () => {
      on = false;
    };
  }, []);
  return grid;
}
