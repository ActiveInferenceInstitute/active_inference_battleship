import { existsSync, mkdirSync, realpathSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, isAbsolute, join, relative, resolve, sep } from "node:path";

export const projectRoot = resolve(import.meta.dir, "..");

/** Select scratch storage independently of source and dependency checkouts. */
export function cacheRoot(environment: NodeJS.ProcessEnv = process.env): string {
  const selected = environment["BATTLESHIP_CACHE"] ?? join(tmpdir(), "active-inference-battleship");
  if (!isAbsolute(selected)) throw new Error("BATTLESHIP_CACHE must be absolute");
  let parent = resolve(selected);
  while (!existsSync(parent)) parent = dirname(parent);
  const root = resolve(realpathSync(parent), relative(parent, selected));
  const path = relative(realpathSync(projectRoot), root);
  if (!path.startsWith(`..${sep}`) && path !== ".." && !isAbsolute(path))
    throw new Error("BATTLESHIP_CACHE must be outside the project");
  mkdirSync(root, { recursive: true, mode: 0o700 });
  if (realpathSync(root) !== root) throw new Error("Use the canonical cache path");
  return root;
}

export function gnnPython(upstream: string): string {
  return process.env["GNN_PYTHON"] ?? join(upstream, ".venv/bin/python");
}

export function externalEnvironment(): Record<string, string> {
  const root = cacheRoot();
  const temporary = process.env["TMPDIR"] ?? join(root, "tmp");
  mkdirSync(temporary, { recursive: true, mode: 0o700 });
  return {
    ...process.env,
    BATTLESHIP_CACHE: root,
    TMPDIR: realpathSync(temporary),
    BUN_INSTALL_CACHE_DIR: process.env["BUN_INSTALL_CACHE_DIR"] ?? join(root, "bun"),
    UV_CACHE_DIR: process.env["UV_CACHE_DIR"] ?? join(root, "uv"),
    UV_LINK_MODE: "copy",
    PYTHONDONTWRITEBYTECODE: "1",
  };
}
