import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, RouterProvider } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { routes } from "./App";
import { Markdown } from "./components/Markdown";
import i18n from "./lib/i18n";

const settings = { language: "en", theme: "light", ai_enabled: false, ai_base_url: "http://127.0.0.1:11434", ai_model: "", ai_allow_remote: false };
const project = { id: 1, name: "Shop", description: "", status: "active", current_focus: "", archived_at: null, created_at: "2026-01-01T00:00:00Z", updated_at: "2026-01-01T00:00:00Z", repository: null };
type Reply = unknown | ((body: unknown) => unknown);
let replies: Record<string, Reply>;
let sent: { method: string; path: string; body: unknown }[];

beforeEach(async () => {
  await i18n.changeLanguage("en");
  sent = [];
  replies = {
    "GET /settings": settings,
    "PATCH /settings": (body: unknown) => Object.assign(settings, body),
    "GET /dashboard": { projects: 0, open_tasks: 0, open_issues: 0, recent_projects: [], tasks: [], issues: [] },
    "GET /projects": { items: [], total: 0 },
    "GET /projects/1": project,
    "GET /health": { version: "0.1.0", git: true },
  };
  vi.stubGlobal("fetch", async (url: string, init: RequestInit) => {
    const path = url.replace("/api/v1", "").split("?")[0]!;
    const body = init.body ? JSON.parse(String(init.body)) : undefined;
    sent.push({ method: init.method!, path, body });
    const reply = replies[`${init.method} ${path}`] ?? { items: [], total: 0 };
    if (reply instanceof Response) return reply.clone();
    return Response.json(typeof reply === "function" ? reply(body) : reply);
  });
});
afterEach(() => {
  vi.unstubAllGlobals();
  Object.assign(settings, { language: "en" });
});

function open(path: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <RouterProvider router={createMemoryRouter(routes, { initialEntries: [path] })} />
    </QueryClientProvider>,
  );
  return userEvent.setup();
}

describe("application", () => {
  it("guides a new user to the first project", async () => {
    open("/");
    expect(await screen.findByText("Add your first project")).toBeTruthy();
  });

  it("switches language at once and saves the choice", async () => {
    const user = open("/");
    await screen.findByText("Add your first project");
    await user.click(screen.getByRole("button", { name: "Tiếng Việt" }));
    expect(await screen.findByText("Thêm dự án đầu tiên")).toBeTruthy();
    expect(document.documentElement.lang).toBe("vi");
    await waitFor(() => expect(sent).toContainEqual({ method: "PATCH", path: "/settings", body: { language: "vi" } }));
  });

  it("explains a rejected folder in the current language", async () => {
    replies["POST /projects"] = Response.json({ error: { code: "repo_not_git", params: {} } }, { status: 400 });
    const user = open("/projects?new=1");
    await user.type(await screen.findByLabelText("Name"), "x");
    await user.type(screen.getByLabelText("Repository folder"), "D:/x");
    await user.click(screen.getByRole("button", { name: "Create project" }));
    expect((await screen.findByRole("alert")).textContent).toContain("not a Git repository");
  });

  it("shows an error with a retry when loading fails", async () => {
    replies["GET /dashboard"] = Response.json({ error: { code: "database_error" } }, { status: 500 });
    const user = open("/");
    await screen.findByRole("alert");
    replies["GET /dashboard"] = { projects: 0, open_tasks: 0, open_issues: 0, recent_projects: [], tasks: [], issues: [] };
    await user.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Add your first project")).toBeTruthy();
  });

  it("creates a task and sends an empty link as null", async () => {
    const user = open("/projects/1/tasks");
    await user.click(await screen.findByRole("button", { name: "Add task" }));
    const dialog = screen.getByRole("dialog");
    await user.type(within(dialog).getByLabelText("Title"), "Pay");
    await user.selectOptions(within(dialog).getByLabelText("Priority"), "high");
    await user.click(within(dialog).getByRole("button", { name: "Save" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(sent.find((s) => s.method === "POST")?.body).toEqual({ title: "Pay", description: "", status: "todo", priority: "high", milestone_id: null });
  });

  it("asks before deleting", async () => {
    replies["GET /projects/1/decisions"] = { items: [{ id: 5, title: "Use SQLite", status: "accepted" }], total: 1 };
    const user = open("/projects/1/decisions");
    await user.click(await screen.findByRole("button", { name: "Delete Use SQLite" }));
    expect(sent.some((s) => s.method === "DELETE")).toBe(false);
    await user.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Delete" }));
    await waitFor(() => expect(sent.some((s) => s.method === "DELETE" && s.path === "/projects/1/decisions/5")).toBe(true));
  });

  it("does not contact AI or offer it while it is off", async () => {
    replies["POST /projects/1/handover/preview"] = { markdown: "# Hi", files: [], redactions: 2, approximate_tokens: 1200, has_scan: false, stale: false };
    open("/projects/1/handover");
    expect(await screen.findByText("2 likely secrets were hidden.")).toBeTruthy();
    expect(screen.queryByText("AI summary")).toBeNull();
    expect(sent.some((s) => s.path.includes("/ai/"))).toBe(false);
  });
});

it("Markdown drops HTML, scripts, unsafe links and remote images", () => {
  const { container } = render(<Markdown>{'<img src=x onerror=alert(1)>\n\n![pic](http://x/y.png)\n\n[a](javascript:alert(1))\n\n<script>alert(1)</script>'}</Markdown>);
  expect(container.querySelector("img, script")).toBeNull();
  expect(container.querySelector("a")?.getAttribute("href") ?? "").not.toContain("javascript");
  expect(container.textContent).toContain("[pic]");
});
