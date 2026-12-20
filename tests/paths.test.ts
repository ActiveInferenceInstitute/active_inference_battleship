import { describe, expect, test } from "bun:test";
import { mkdtempSync, realpathSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { cacheRoot, projectRoot } from "../scripts/paths";

describe("portable cache location", () => {
  test("a dedicated directory outside the checkout is accepted", () => {
    const outside = mkdtempSync(join(tmpdir(), "cache-outside-"));
    try {
      expect(cacheRoot({ BATTLESHIP_CACHE: outside })).toBe(realpathSync(outside));
    } finally {
      rmSync(outside, { recursive: true, force: true });
    }
  });

  test("relative and source directory overrides are refused", () => {
    expect(() => cacheRoot({ BATTLESHIP_CACHE: "." })).toThrow(/absolute/);
    expect(() => cacheRoot({ BATTLESHIP_CACHE: projectRoot })).toThrow(/outside/);
  });
});
