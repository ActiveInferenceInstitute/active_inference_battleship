import { expect, test } from "bun:test";
import { slow } from "./timeout";

test("slow keeps the default timeout unless a scale is set", () => {
  expect(slow(30_000, {})).toBe(30_000);
  expect(slow(30_000, { BATTLESHIP_TEST_TIMEOUT_SCALE: "" })).toBe(30_000);
  expect(slow(30_000, { BATTLESHIP_TEST_TIMEOUT_SCALE: "4" })).toBe(120_000);
  expect(slow(60_000, { BATTLESHIP_TEST_TIMEOUT_SCALE: "1.5" })).toBe(90_000);
});

test("slow refuses scales that would shorten or disable a timeout", () => {
  for (const value of ["0", "0.5", "-2", "fast", "Infinity"]) {
    expect(() => slow(30_000, { BATTLESHIP_TEST_TIMEOUT_SCALE: value })).toThrow();
  }
});
