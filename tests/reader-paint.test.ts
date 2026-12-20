import { describe, expect, test } from "bun:test";
import { join } from "node:path";
import { projectRoot } from "../scripts/paths";
import { paintValidatorPython } from "../scripts/reader-paint";

describe("reader paint validator interpreter", () => {
  test("uses the explicit TEMPLATE_PYTHON that rendering uses", () => {
    expect(
      paintValidatorPython({
        TEMPLATE_ROOT: "/template",
        TEMPLATE_PYTHON: "/selected/python/bin/python",
      }),
    ).toBe("/selected/python/bin/python");
  });

  test("falls back to the selected template checkout's environment", () => {
    expect(paintValidatorPython({ TEMPLATE_ROOT: "/template" })).toBe("/template/.venv/bin/python");
  });

  test("falls back to the sibling template checkout", () => {
    expect(paintValidatorPython({})).toBe(join(projectRoot, "../template/.venv/bin/python"));
  });
});
