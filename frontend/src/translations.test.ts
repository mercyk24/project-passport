import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import en from "./locales/en.json";
import vi from "./locales/vi.json";

type Tree = { [key: string]: string | Tree };
const flat = (tree: Tree, prefix = ""): Record<string, string> =>
  Object.assign({}, ...Object.entries(tree).map(([k, v]) => (typeof v === "string" ? { [prefix + k]: v } : flat(v, `${prefix}${k}.`))));
const english = flat(en);
const vietnamese = flat(vi);
// Vietnamese has one plural form, so it has no "_one" keys.
const base = (table: object) => [...new Set(Object.keys(table).map((k) => k.replace(/_(one|other)$/, "")))].sort();
const slots = (text: string) => [...text.matchAll(/\{\{(\w+)\}\}/g)].map((m) => m[1]).sort();
const sources = (readdirSync("src", { recursive: true }) as string[])
  .filter((f) => /\.tsx?$/.test(f) && !f.includes(".test."))
  .map((f) => ({ file: f, text: readFileSync(join("src", f), "utf8") }));

describe("translations", () => {
  it("have the same keys", () => expect(base(vietnamese)).toEqual(base(english)));

  it("use the same placeholders", () => {
    for (const [key, text] of Object.entries(vietnamese)) expect(slots(text), key).toEqual(slots(english[key]!));
  });

  it("define every key the code uses", () => {
    const known = base(english);
    for (const { file, text } of sources) {
      for (const [, key] of text.matchAll(/\bt\(\s*"([\w.]+)"/g)) expect(known, `${file}: ${key}`).toContain(key);
      for (const [, prefix] of text.matchAll(/\bt\(\s*`([\w.]+\.)\$\{/g))
        expect(known.some((k) => k.startsWith(prefix!)), `${file}: ${prefix}`).toBe(true);
    }
  });

  it("cover every error code the server can send", () => {
    const folder = "../backend/project_passport";
    const python = (readdirSync(folder, { recursive: true }) as string[]).filter((f) => f.endsWith(".py"));
    const codes = new Set<string>();
    for (const file of python) {
      const text = readFileSync(join(folder, file), "utf8");
      for (const m of text.matchAll(/(?:AppError|_error)\(\s*"(\w+)"/g)) codes.add(m[1]!);
      for (const m of text.matchAll(/return "(\w+)", 4\d\d/g)) codes.add(m[1]!);
    }
    expect(codes.size).toBeGreaterThan(25);
    for (const code of codes) expect(english, code).toHaveProperty([`errors.${code}`]);
  });

  it("leave no visible text in the components", () => {
    const allowed = new Set(["Project Passport", "Tiếng Việt", "English", "ZIP", "Markdown"]);
    for (const { file, text } of sources.filter((s) => s.file.endsWith(".tsx"))) {
      for (const [, words] of text.matchAll(/^\s*([A-Z][a-z]+(?: [A-Za-z]+)*)\s*$/gm)) expect(allowed, `${file}: ${words}`).toContain(words);
      for (const [, words] of text.matchAll(/(?:aria-label|title|placeholder|label)="([^"]+)"/g)) expect.fail(`${file}: ${words}`);
    }
  });
});
