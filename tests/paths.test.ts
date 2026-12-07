import { describe, expect, test } from "bun:test";
import { mkdtempSync, realpathSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { projectRoot, vaultRoot } from "../scripts/paths";

const project = realpathSync(projectRoot);

describe("vaultRoot", () => {
  test("VAULT_ROOT names an ancestor of the project", () => {
    const parent = dirname(project);
    expect(vaultRoot({ VAULT_ROOT: parent })).toBe(parent);
    expect(vaultRoot({ VAULT_ROOT: project })).toBe(project);
  });

  test("VAULT_ROOT outside the project is refused", () => {
    const outside = mkdtempSync(join(tmpdir(), "vault-outside-"));
    try {
      expect(() => vaultRoot({ VAULT_ROOT: outside })).toThrow(/must contain the project/);
    } finally {
      rmSync(outside, { recursive: true, force: true });
    }
  });

  test("a missing VAULT_ROOT is refused", () => {
    expect(() => vaultRoot({ VAULT_ROOT: join(project, "no-such-vault") })).toThrow(
      /does not exist/,
    );
  });
});
