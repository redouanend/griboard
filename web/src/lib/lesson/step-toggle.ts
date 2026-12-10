// R17 (trial of 10/12, feedback 90): the step-by-step mode, visible: a « Pas à pas » button in
// the top bar, beside « Je participe / J'écoute », pressed while the mode is on. It and the box
// of the settings set the same value (`stepMode`). In a notebook (cahier), it is hidden when
// the bar of the mode is.

/** The « Pas à pas » button is shown in the top bar. */
export function stepToggleShown(s: { cahier: boolean; modeBar: boolean }): boolean {
  return !s.cahier || s.modeBar;
}
