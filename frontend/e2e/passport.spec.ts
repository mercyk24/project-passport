import { execFileSync } from "node:child_process";
import { mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

const folder = process.env.PASSPORT_E2E_DIR!;
const repo = join(folder, "Dự án trà");
let projectUrl = "";

const git = (...args: string[]) =>
  execFileSync("git", ["-c", "user.name=Lan", "-c", "user.email=lan@example.invalid", "-c", "core.autocrlf=false", ...args], {
    cwd: repo,
    env: { ...process.env, GIT_CONFIG_GLOBAL: "/dev/null" },
  });
const snapshot = () =>
  (readdirSync(repo, { recursive: true }) as string[]).sort().map((f) => {
    const info = statSync(join(repo, f));
    return `${f} ${info.size} ${info.isFile() ? info.mtimeMs : ""}`;
  });

test.describe.configure({ mode: "serial" });

test.beforeAll(() => {
  mkdirSync(join(repo, "src"), { recursive: true });
  writeFileSync(join(repo, "README.md"), "# Tea shop\n\nSells tea online.\n");
  writeFileSync(join(repo, "package.json"), JSON.stringify({ name: "tea", dependencies: { react: "19" }, scripts: { test: "vitest" } }));
  writeFileSync(join(repo, "src", "index.ts"), "export {};\n");
  writeFileSync(join(repo, ".env"), "TOKEN=planted-secret");
  git("init", "-q", "-b", "main");
  git("add", "-A");
  git("commit", "-q", "-m", "First tea");
});

test.beforeEach(({ page }) => {
  const outside: string[] = [];
  page.on("request", (r) => {
    if (!r.url().startsWith("http://localhost:8799") && !/^(blob|data):/.test(r.url())) outside.push(r.url());
  });
  page.on("pageerror", (e) => outside.push(String(e)));
  page.on("console", (m) => {
    if (m.type() === "error" && !m.text().includes("Failed to load resource")) outside.push(m.text());
  });
  problems.set(page, outside);
});
const problems = new WeakMap<Page, string[]>();
test.afterEach(({ page }) => {
  expect(problems.get(page), "no request may leave this machine and no script error may occur").toEqual([]);
});

test("add a repository, scan it and see its facts without changing it", async ({ page }) => {
  const before = snapshot();
  await page.goto("/");
  await page.getByRole("link", { name: "Add project" }).click();
  await page.getByLabel("Name").fill("Tea");
  await page.getByLabel("Repository folder").fill(join(folder, "nowhere"));
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(page.getByRole("alert")).toContainText("does not exist");
  await page.getByLabel("Repository folder").fill(repo);
  await page.getByRole("button", { name: "Create project" }).click();
  await expect(page.getByRole("heading", { name: "Tea", level: 1 })).toBeVisible();
  projectUrl = new URL(page.url()).pathname;
  await expect(page.getByText("React", { exact: true })).toBeVisible();
  await expect(page.getByText("Sells tea online.")).toBeVisible();
  await expect(page.getByText("possible secret files (1)")).toBeVisible();

  await page.getByRole("link", { name: "Files" }).click();
  await expect(page.getByText(".env")).toHaveCount(0);
  await page.getByRole("button", { name: "src" }).click();
  await expect(page.getByText("index.ts")).toBeVisible();
  await page.goBack();
  await expect(page.getByText("package.json")).toBeVisible();

  await page.getByRole("link", { name: "Git activity" }).click();
  await expect(page.getByText("First tea")).toBeVisible();
  await expect(page.getByText("Commits: 1. Contributors: 1.")).toBeVisible();
  expect(snapshot()).toEqual(before);
});

test("record tasks and decisions", async ({ page }) => {
  await page.goto(`${projectUrl}/tasks`);
  await page.getByRole("button", { name: "Add milestone" }).click();
  await page.getByLabel("Title").fill("Launch");
  await page.getByLabel("Due date").fill("2027-02-01");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("Due Feb 1, 2027")).toBeVisible();
  await page.getByRole("button", { name: "Add task" }).click();
  await page.getByLabel("Title").fill("Add payments");
  await page.getByLabel("Milestone").selectOption("Launch");
  await page.getByRole("button", { name: "Save" }).click();
  await page.getByLabel("Status of Add payments").selectOption("in_progress");
  await page.reload();
  await expect(page.getByLabel("Status of Add payments")).toHaveValue("in_progress");

  await page.getByRole("link", { name: "Decisions and notes" }).click();
  await page.getByRole("button", { name: "Add decision" }).click();
  await page.getByLabel("Title").fill("Use SQLite");
  await page.getByLabel("Context").fill("One user");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("heading", { name: "Use SQLite" })).toBeVisible();
});

test("generate, edit, regenerate and export a document", async ({ page }) => {
  await page.goto(`${projectUrl}/documents?doc=ARCHITECTURE`);
  await page.getByRole("button", { name: "Generate", exact: true }).click();
  await expect(page.locator(".markdown")).toContainText("Use SQLite");
  await page.getByRole("button", { name: "Edit" }).click();
  const editor = page.getByLabel("Content of Architecture");
  await editor.fill(`${await editor.inputValue()}\nMy own words.\n`);
  await page.getByRole("button", { name: /^Testing/ }).click();
  await expect(page.getByRole("dialog")).toContainText("have not been saved");
  await page.getByRole("button", { name: "Cancel" }).click();
  await page.getByRole("button", { name: "Save" }).click();
  await page.getByRole("button", { name: "Regenerate" }).click();
  // Clicking Edit at once used to lose the draft when the regeneration finished.
  await page.getByRole("button", { name: "Edit" }).click();
  await editor.fill((await editor.inputValue()).replace("Use SQLite", "Use MySQL"));
  await page.getByRole("button", { name: "Save" }).click();
  await page.getByRole("button", { name: "Regenerate" }).click();
  await page.getByRole("button", { name: "Replace edits" }).click();
  await expect(page.locator(".markdown")).toContainText("Use SQLite");
  await expect(page.locator(".markdown")).toContainText("My own words.");
  const [file] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Download", exact: true }).click()]);
  expect(file.suggestedFilename()).toBe("Tea-ARCHITECTURE.md");
});

test("export a handover package and notice new commits", async ({ page }) => {
  await page.goto(`${projectUrl}/handover`);
  await expect(page.locator(".markdown")).toContainText("Continue task: Add payments");
  const [zip] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Download ZIP" }).click()]);
  expect(zip.suggestedFilename()).toBe("Tea-handover.zip");
  expect(readFileSync(await zip.path()).subarray(0, 2).toString()).toBe("PK");
  await expect(page.getByText("Earlier exports")).toBeVisible();
  git("commit", "-q", "--allow-empty", "-m", "Later");
  await page.reload();
  await expect(page.getByText("New commits exist").first()).toBeVisible();
  await page.getByRole("button", { name: "Scan again" }).click();
  await expect(page.getByText("Matches commit")).toBeVisible();
});

test("Vietnamese covers the interface and generated documents", async ({ page }) => {
  await page.goto(`${projectUrl}/documents?doc=TESTING`);
  await page.getByRole("button", { name: "Tiếng Việt" }).click();
  await expect(page.getByRole("link", { name: "Bàn giao" })).toBeVisible();
  await page.getByRole("button", { name: "Tạo tài liệu" }).click();
  await expect(page.locator(".markdown")).toContainText("Công cụ kiểm thử");
  await page.reload();
  await expect(page.getByRole("button", { name: "Tạo lại" })).toBeVisible();
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.getByRole("link", { name: "Handover" })).toBeVisible();
});

test("AI can be turned on, reports a missing server, and turned off", async ({ page }) => {
  await page.goto("/settings");
  await expect(page.getByLabel("Use AI through Ollama")).not.toBeChecked();
  await page.getByLabel("Use AI through Ollama").click();
  await page.getByLabel("Ollama address").fill("http://127.0.0.1:9");
  await page.getByRole("button", { name: "Save" }).click();
  // Windows takes about 2 s to refuse a connection, and the page asks twice.
  await expect(page.getByText("Cannot reach Ollama")).toBeVisible({ timeout: 15_000 });
  await page.getByLabel("Ollama address").fill("http://example.com");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByRole("alert")).toContainText("outside this computer");
  await page.getByLabel("Use AI through Ollama").click();
  await expect(page.getByLabel("Ollama address")).toHaveCount(0);
});

for (const theme of ["light", "dark"] as const) {
  test(`pages are accessible and fit a phone in the ${theme} theme`, async ({ page }) => {
    await page.goto("/settings");
    await page.getByLabel("Theme").selectOption(theme);
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
    const paths = ["/", "/projects", "/projects?new=1", "/settings", ...["", "/explorer", "/git", "/documents?doc=ARCHITECTURE", "/tasks", "/decisions", "/handover"].map((p) => projectUrl + p)];
    for (const path of paths) {
      await page.setViewportSize({ width: 1280, height: 850 });
      await page.goto(path);
      await expect(page.getByText("Loading…")).toHaveCount(0);
      const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"]).analyze();
      expect(violations.map((v) => `${path} ${v.id}: ${v.nodes.map((n) => n.html).slice(0, 3).join(" ")}`)).toEqual([]);
      if (process.env.PASSPORT_SHOTS) await page.screenshot({ path: join(process.env.PASSPORT_SHOTS, `${theme}${path.replace(/\W+/g, "_")}.png`), fullPage: true });
      await page.setViewportSize({ width: 375, height: 800 });
      const extra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
      expect(extra, `${path} scrolls sideways`).toBeLessThanOrEqual(0);
      if (process.env.PASSPORT_SHOTS && theme === "light") await page.screenshot({ path: join(process.env.PASSPORT_SHOTS, `phone${path.replace(/\W+/g, "_")}.png`) });
    }
  });
}

test("removing a project leaves the repository in place", async ({ page }) => {
  const before = snapshot();
  await page.goto(projectUrl);
  await page.getByRole("button", { name: "Remove from app" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Remove from app" }).click();
  await expect(page.getByText("No projects yet")).toBeVisible();
  expect(snapshot()).toEqual(before);
});
