export type Language = "en" | "vi";

export interface Project {
  id: number;
  name: string;
  description: string;
  status: string;
  current_focus: string;
  archived_at: string | null;
  created_at: string;
  updated_at: string;
  repository: { root_path: string; created_at: string } | null;
}
export interface Page<T> {
  items: T[];
  total: number;
}
export interface Fact {
  name: string;
  confidence: "verified" | "inferred";
  sources: string[];
  category?: string;
  version?: string;
}
export interface Snapshot {
  counts: { files: number; bytes: number; sensitive: number; links: number };
  languages: { name: string; files: number; percent: number }[];
  stack: Fact[];
  runtimes: Fact[];
  metadata: { name: string | null; description: string | null; version: string | null; source: string }[];
  commands: { purpose: string; command: string; folder: string; confidence: Fact["confidence"]; source: string }[];
  readme: { path: string; title: string | null; excerpt: string | null } | null;
  documents: string[];
  tests: { path: string }[];
  directories: { path: string; files: number; role: string | null }[];
  warnings: { code: string; path: string }[];
}
export interface Scan {
  id: number;
  status: string;
  started_at: string;
  head_commit: string | null;
  branch: string | null;
  file_count: number;
  excluded_count: number;
  total_bytes: number;
}
export interface LatestScan {
  scan: Scan | null;
  snapshot: Snapshot | null;
  stale: boolean;
  current_commit: string | null;
  repository_error: string | null;
}
export interface Commit {
  sha: string;
  date: string;
  author: string;
  subject: string;
  tags: string[];
  files: number;
  added: number;
  deleted: number;
}
export interface GitSummary {
  commits: number;
  limited: boolean;
  first_commit: string | null;
  last_commit: string | null;
  weeks: { week: string; commits: number }[];
  contributors: { name: string; commits: number; last_commit: string }[];
  contributor_count: number;
  changed_files: { path: string; commits: number; added: number; deleted: number }[];
  changed_files_commits: number;
}
export interface TreeEntry {
  name: string;
  path: string;
  type: "file" | "folder";
  size: number;
  files?: number;
  language?: string | null;
}
export interface DocumentState {
  kind: string;
  exists: boolean;
  generated_at: string | null;
  edited: boolean;
  outdated: boolean;
}
export interface Settings {
  language: Language | null;
  theme: "system" | "light" | "dark";
  ai_enabled: boolean;
  ai_base_url: string;
  ai_model: string;
  ai_allow_remote: boolean;
}
export interface AiStatus {
  state: "disabled" | "unavailable" | "ready";
  error: string | null;
  models: { name: string; cloud: boolean }[];
}
export interface OpenItem {
  id: number;
  title: string;
  status: string;
  level: string;
  project_id: number;
  project_name: string;
}
export interface Dashboard {
  projects: number;
  open_tasks: number;
  open_issues: number;
  recent_projects: Project[];
  tasks: OpenItem[];
  issues: OpenItem[];
}
export interface HandoverPreview {
  markdown: string;
  files: { name: string; bytes: number }[];
  redactions: number;
  approximate_tokens: number;
  has_scan: boolean;
  stale: boolean;
}
export interface HandoverExport {
  id: number;
  format: string;
  language: string;
  head_commit: string | null;
  size_bytes: number;
  created_at: string;
}

export class ApiError extends Error {
  code: string;
  params: Record<string, unknown>;
  constructor(code: string, params: Record<string, unknown> = {}) {
    super(code);
    this.code = code;
    this.params = params;
  }
}

async function request(method: string, path: string, body?: unknown): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("server_unreachable");
  }
  if (response.ok) return response;
  const data = await response.json().catch(() => null);
  throw new ApiError(data?.error?.code ?? "request_failed", data?.error?.params);
}

export async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await request(method, path, body);
  return response.status === 204 ? (undefined as T) : ((await response.json()) as T);
}

export const get = <T,>(path: string) => call<T>("GET", path);

/** Saves a generated file, using the name chosen by the server. */
export async function download(method: string, path: string, body?: unknown): Promise<void> {
  const response = await request(method, path, body);
  const encoded = /filename\*=UTF-8''([^;]+)/.exec(response.headers.get("Content-Disposition") ?? "")?.[1];
  const url = URL.createObjectURL(await response.blob());
  const link = document.createElement("a");
  link.href = url;
  link.download = encoded ? decodeURIComponent(encoded) : "download";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
