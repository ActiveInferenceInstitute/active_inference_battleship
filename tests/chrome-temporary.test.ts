import { afterAll, beforeAll, describe, expect, test } from "bun:test";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import {
  chromeTemporary,
  SINGLETON_SOCKET_SUFFIX,
  singletonSocketBytes,
  socketPathLimit,
} from "../scripts/chrome-temporary";

let root = "";
let deep = "";
let fitting = "";
beforeAll(() => {
  root = mkdtempSync(join(tmpdir(), "chrome-temporary-test-"));
  // A real directory whose socket path cannot fit, like a deep GitVault TMPDIR.
  deep = join(root, "a".repeat(60), "b".repeat(60));
  mkdirSync(deep, { recursive: true });
  fitting = mkdtempSync("/tmp/ct-");
});
afterAll(() => {
  rmSync(root, { recursive: true, force: true });
  rmSync(fitting, { recursive: true, force: true });
});

describe("Chrome's per-run temporary directory", () => {
  test("measures the socket path Chrome binds against the platform limit", () => {
    expect(socketPathLimit("linux")).toBe(107);
    expect(socketPathLimit("darwin")).toBe(103);
    expect(SINGLETON_SOCKET_SUFFIX).toBe("/org.chromium.Chromium.XXXXXX/SingletonSocket");
    expect(singletonSocketBytes("/tmp")).toBe("/tmp/bsr-XXXXXX".length + 45);
    expect(singletonSocketBytes(deep)).toBeGreaterThan(socketPathLimit("linux"));
    expect(singletonSocketBytes(fitting)).toBeLessThanOrEqual(socketPathLimit());
  });

  test("keeps a fitting TMPDIR and replaces only TMPDIR for the browser", () => {
    const base = { TMPDIR: fitting, XDG_CACHE_HOME: join(deep, "cache"), KEEP: "value" };
    const browser = chromeTemporary(base);
    try {
      expect(dirname(browser.directory)).toBe(fitting);
      expect(statSync(browser.directory).isDirectory()).toBe(true);
      expect(browser.env).toEqual({ ...base, TMPDIR: browser.directory });
      expect(base.TMPDIR).toBe(fitting);
    } finally {
      browser.remove();
    }
    expect(existsSync(browser.directory)).toBe(false);
    expect(readdirSync(fitting)).toEqual([]);
  });

  test("falls back from a deep TMPDIR to the next fitting directory and removes it once", () => {
    const base = { TMPDIR: deep, XDG_CACHE_HOME: join(deep, "cache") };
    const browser = chromeTemporary(base, [deep, fitting]);
    expect(dirname(browser.directory)).toBe(fitting);
    expect(browser.env["TMPDIR"]).toBe(browser.directory);
    expect(browser.env["XDG_CACHE_HOME"]).toBe(join(deep, "cache"));
    expect(readdirSync(deep)).toEqual([]);
    browser.remove();
    expect(existsSync(browser.directory)).toBe(false);
    expect(() => browser.remove()).not.toThrow();
  });

  test("rejects when no candidate fits instead of launching a failing browser", () => {
    expect(() => chromeTemporary({ TMPDIR: deep }, [deep])).toThrow(
      "set TMPDIR to a shorter directory",
    );
    expect(readdirSync(deep)).toEqual([]);
  });
});
