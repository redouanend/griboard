export const SPEEDS = [0.5, 0.75, 1, 1.25, 1.5, 2]; // player speeds offered to the student

// S13u: the base pace is faster: the new 1× is ≈ 1.15 × the old one. The tutor's voice gets it
// at synthesis (Speechify's SSML rate « +15% », config/voix.toml `debit_speechify`); the writing,
// the pauses between beats and the passages follow the same pace through the player's clock.
// The speeds offered stay true ratios to this new 1×; a saved speed is kept as it is.
export const BASE_PACE = 1.15;

/** French label of a speed: 1.25 -> "1,25×". */
export function speedLabel(s: number): string {
  return `${s.toString().replace(".", ",")}×`;
}
