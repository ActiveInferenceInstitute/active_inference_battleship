import { expect, test } from "bun:test";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { externalEnvironment, projectRoot } from "../scripts/paths";

type Pin = { repository: string; tag: string; commit: string };

// scripts/import-model.ts runs its whole pipeline at module top level, so every
// test here spawns it as a subprocess instead of importing it. Pin variants are
// injected through the GNN_PIN environment override, leaving the repository
// working tree untouched.

async function modelCheck(env: Record<string, string> = externalEnvironment()) {
  const child = Bun.spawn(["bun", "run", "model:check"], {
    cwd: projectRoot,
    env,
    stdout: "pipe",
    stderr: "pipe",
  });
  const [text, errors, code] = await Promise.all([
    new Response(child.stdout).text(),
    new Response(child.stderr).text(),
    child.exited,
  ]);
  return { text, errors, code };
}

async function committedPin(): Promise<Pin> {
  const path = join(projectRoot, "models/gnn.pin.json");
  return JSON.parse(await readFile(path, "utf8")) as Pin;
}

async function withMutatedPin(
  mutant: Record<string, unknown>,
  run: (env: Record<string, string>) => Promise<void>,
) {
  const root = await mkdtemp(join(externalEnvironment()["TMPDIR"] ?? "", "gnn-pin-"));
  try {
    const path = join(root, "gnn.pin.json");
    await writeFile(path, JSON.stringify(mutant));
    await run({ ...externalEnvironment(), GNN_PIN: path });
  } finally {
    await rm(root, { recursive: true });
  }
}

test("re-derives the compiled model from the pinned parser and keeps it current", async () => {
  const { text, errors, code } = await modelCheck();
  if (code !== 0) throw new Error(`model:check failed (${code}): ${errors}`);
  expect(text).toMatch(/GNN model current: [0-9a-f]{64}/);
}, 120_000);

test("rejects pins that violate the schema", async () => {
  const pin = await committedPin();
  const mutants: Array<[string, Record<string, unknown>]> = [
    ["extra-field", { ...pin, note: "drift" }],
    ["short-commit", { ...pin, commit: pin.commit.slice(0, 8) }],
    ["empty-tag", { ...pin, tag: "" }],
    ["foreign-repository", { ...pin, repository: "ActiveInferenceInstitute/Not-The-Pinned-Parser" }],
  ];
  for (const [name, mutant] of mutants) {
    await withMutatedPin(mutant, async (env) => {
      const { errors, code } = await modelCheck(env);
      if (code === 0) throw new Error(`The ${name} pin was accepted: ${errors}`);
    });
  }
}, 60_000);

test("fails closed when the pinned commit is missing from the upstream checkout", async () => {
  const pin = await committedPin();
  await withMutatedPin({ ...pin, commit: "0".repeat(40) }, async (env) => {
    const { errors, code } = await modelCheck(env);
    if (code === 0) throw new Error("A missing pinned commit was accepted");
    expect(errors).toContain("rev-parse");
  });
}, 30_000);

test("fails closed when the pinned tag does not resolve to the pinned commit", async () => {
  const pin = await committedPin();
  await withMutatedPin({ ...pin, tag: "v5.0.2" }, async (env) => {
    const { text, errors, code } = await modelCheck(env);
    if (code === 0) throw new Error("A mismatched pin tag was accepted");
    expect(`${text}${errors}`).toContain("v5.0.2");
  });
}, 30_000);
