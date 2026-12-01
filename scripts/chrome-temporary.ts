import { mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

/**
 * Chrome binds its process-singleton socket at
 * `$TMPDIR/org.chromium.Chromium.XXXXXX/SingletonSocket` and aborts at launch
 * ("Socket path too long") when that path does not fit `sockaddr_un.sun_path`.
 * A deep GitVault TMPDIR exceeds it, so the browser process alone receives a
 * short per-run directory. Profiles, receipts and every other task file keep
 * their GitVault locations.
 */
export const SINGLETON_SOCKET_SUFFIX = "/org.chromium.Chromium.XXXXXX/SingletonSocket";
const RUN_PREFIX = "bsr-";

/** Longest socket path, excluding its NUL terminator (`sun_path` is 104 bytes on macOS, 108 on Linux). */
export function socketPathLimit(platform: NodeJS.Platform = process.platform): number {
  return (platform === "darwin" ? 104 : 108) - 1;
}

/** Bytes of the longest singleton socket path Chrome would bind for a run directory under `base`. */
export function singletonSocketBytes(base: string): number {
  return Buffer.byteLength(join(base, `${RUN_PREFIX}XXXXXX`)) + SINGLETON_SOCKET_SUFFIX.length;
}

export type ChromeTemporary = {
  /** Fresh private directory that Chrome receives as TMPDIR. */
  readonly directory: string;
  /** Browser-process environment: `base` with only TMPDIR replaced. */
  readonly env: Record<string, string>;
  /** Remove the directory; idempotent, and also run at process exit. */
  remove(): void;
};

/**
 * Create the browser's per-run temporary directory under the first candidate
 * whose singleton socket path fits: the task's GitVault TMPDIR, then the
 * process temporary directory, then `/tmp`. No candidate fitting is an error.
 */
export function chromeTemporary(
  base: Record<string, string>,
  candidates: readonly string[] = [base["TMPDIR"] ?? "", tmpdir(), "/tmp"],
  limit = socketPathLimit(),
): ChromeTemporary {
  const usable = candidates.filter((candidate) => candidate !== "");
  const parent = usable.find((candidate) => singletonSocketBytes(candidate) <= limit);
  if (parent === undefined)
    throw new Error(
      `Chrome's singleton socket path would exceed ${limit} bytes under every temporary directory (${usable.join(", ")}); set TMPDIR to a shorter directory`,
    );
  mkdirSync(parent, { recursive: true });
  const directory = mkdtempSync(join(parent, RUN_PREFIX));
  let removed = false;
  const remove = () => {
    if (removed) return;
    removed = true;
    process.off("exit", remove);
    rmSync(directory, { recursive: true, force: true });
  };
  process.on("exit", remove);
  return { directory, env: { ...base, TMPDIR: directory }, remove };
}
