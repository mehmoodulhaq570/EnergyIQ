import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

import { scenarios } from "@/lib/scenarios";

describe("scenarios", () => {
  it("match the backend's scenario fixture", () => {
    const path = resolve(process.cwd(), "../backend/tests/fixtures/scenarios.json");
    const backend = JSON.parse(readFileSync(path, "utf8"));
    expect(scenarios.map((s) => ({ id: s.id, request: s.request }))).toEqual(backend);
  });
});
