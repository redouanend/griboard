// C1: the menu « ⋯ » of the top-right pill of a notebook lesson (sound, subtitles, history,
// report, full screen, settings, « Explique-moi autrement », « Passer », « Passer à Major »).
import { expect, type Page } from "@playwright/test";

/** Opens the menu « ⋯ » (if it is closed) so that a test can click one of its commands. */
export async function openMore(page: Page): Promise<void> {
  const menu = page.getByTestId("more-menu");
  if (!(await menu.isVisible())) await page.locator('[data-action="more"]').click();
  await expect(menu).toBeVisible();
}
