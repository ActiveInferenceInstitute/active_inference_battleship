/**
 * Per-test timeout for the slow subprocess tests, scaled by
 * `BATTLESHIP_TEST_TIMEOUT_SCALE` (default 1) so a loaded host can give them
 * more time without changing the defaults or skipping a test.
 */
export function slow(
  milliseconds: number,
  env: Record<string, string | undefined> = process.env,
): number {
  const raw = env["BATTLESHIP_TEST_TIMEOUT_SCALE"];
  if (raw === undefined || raw === "") return milliseconds;
  const scale = Number(raw);
  if (!Number.isFinite(scale) || scale < 1) {
    throw new Error(
      `BATTLESHIP_TEST_TIMEOUT_SCALE must be a number >= 1, got ${JSON.stringify(raw)}`,
    );
  }
  return Math.round(milliseconds * scale);
}
