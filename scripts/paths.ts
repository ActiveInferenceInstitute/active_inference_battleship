import { existsSync, realpathSync } from "node:fs";
import { dirname, isAbsolute, join, relative, resolve } from "node:path";

export const projectRoot = resolve(import.meta.dir, "..");

/**
 * The GitVault root that holds caches, runtimes and the canonical upstream
 * checkout. `VAULT_ROOT`, when set, names it explicitly and must contain the
 * project; otherwise the nearest ancestor holding `vault.toml` and `Username/`
 * is used.
 */
export function vaultRoot(environment: NodeJS.ProcessEnv = process.env): string {
  const project = realpathSync(projectRoot);
  const declared = environment["VAULT_ROOT"];
  if (declared) {
    if (!existsSync(declared)) throw new Error(`VAULT_ROOT does not exist: ${declared}`);
    const root = realpathSync(declared);
    const inside = relative(root, project);
    if (inside.startsWith("..") || isAbsolute(inside))
      throw new Error(`VAULT_ROOT (${root}) must contain the project (${project})`);
    return root;
  }
  let current = project;
  while (dirname(current) !== current) {
    if (existsSync(join(current, "vault.toml")) && existsSync(join(current, "Username")))
      return current;
    current = dirname(current);
  }
  throw new Error(
    "Project must reside on the mounted GitVault volume (an ancestor holding vault.toml and Username/), or set VAULT_ROOT to an ancestor directory of the project",
  );
}

/** Interpreter that runs the pinned parser; the importer and its contract tests resolve it identically. */
export function gnnPython(upstream: string): string {
  return process.env["GNN_PYTHON"] ?? join(upstream, ".venv/bin/python");
}

export function externalEnvironment(): Record<string, string> {
  const root = vaultRoot();
  return {
    ...process.env,
    TMPDIR: join(root, "Local/cache/active-inference-battleship/tmp"),
    BUN_INSTALL_CACHE_DIR: join(root, "Local/cache/active-inference-battleship/bun"),
    UV_CACHE_DIR: join(root, "Local/cache/active-inference-battleship/uv"),
    UV_PYTHON_INSTALL_DIR: join(root, "Local/runtimes/uv-python"),
    UV_LINK_MODE: "copy",
    PYTHONDONTWRITEBYTECODE: "1",
  };
}
