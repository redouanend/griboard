export const SPEEDS = [0.5, 0.75, 1, 1.25, 1.5, 2]; // player speeds offered to the student

/** French label of a speed: 1.25 -> "1,25×". */
export function speedLabel(s: number): string {
  return `${s.toString().replace(".", ",")}×`;
}
