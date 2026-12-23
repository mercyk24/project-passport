import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { type Commit, get, type GitSummary, type Page } from "../lib/api";
import { useFormat, useProject } from "../lib/hooks";
import { Await, Badge, Card, Empty, Select } from "../components/ui";
import { WeeklyCommits } from "../components/WeeklyCommits";
import { Pager } from "./Projects";

const PAGE = 30;
interface Branch {
  name: string;
  date: string;
  current: boolean;
}

export function GitActivity() {
  const { t } = useTranslation();
  const format = useFormat();
  const project = useProject();
  const base = `/projects/${project.id}/git`;
  const key = ["project", project.id, "git"];
  const [branch, setBranch] = useState("");
  const [offset, setOffset] = useState(0);
  const enabled = project.repository !== null;
  const summary = useQuery({ queryKey: [...key, "summary"], queryFn: () => get<GitSummary>(`${base}/summary`), enabled });
  const branches = useQuery({ queryKey: [...key, "branches"], queryFn: () => get<Page<Branch>>(`${base}/branches`), enabled });
  const commits = useQuery({
    queryKey: [...key, "commits", branch, offset],
    queryFn: () => get<Page<Commit>>(`${base}/commits?limit=${PAGE}&offset=${offset}${branch ? `&branch=${encodeURIComponent(branch)}` : ""}`),
    placeholderData: keepPreviousData,
    enabled,
  });
  if (!enabled) {
    return (
      <Card>
        <Empty title={t("git.noRepository")}>{t("overview.noRepository")}</Empty>
      </Card>
    );
  }
  return (
    <Await query={summary}>
      {(data) =>
        data.commits === 0 ? (
          <Card>
            <Empty title={t("git.empty")}>{t("git.emptyHint")}</Empty>
          </Card>
        ) : (
          <div className="grid items-start gap-4 lg:grid-cols-2">
            <Card title={t("git.frequency")} className="lg:col-span-2">
              <p className="mb-4 text-sm text-muted-foreground">
                {t("git.summary", {
                  commits: format.number(data.commits),
                  people: format.number(data.contributor_count),
                  first: data.first_commit && format.date(data.first_commit),
                  last: data.last_commit && format.date(data.last_commit),
                })}{" "}
                {data.limited && t("git.limited")}
              </p>
              <WeeklyCommits weeks={data.weeks} />
            </Card>
            <Card title={t("git.contributors")}>
              <ul className="divide-y">
                {data.contributors.slice(0, 15).map((c, i) => (
                  <li key={i} className="flex justify-between gap-4 py-1.5">
                    <span className="min-w-0 break-words">{c.name}</span>
                    <span className="shrink-0 text-sm text-muted-foreground tabular-nums">{t("git.commitCount", { count: c.commits })}</span>
                  </li>
                ))}
              </ul>
            </Card>
            <Card title={t("git.changedFiles")}>
              <p className="mb-2 text-sm text-muted-foreground">{t("git.changedNote", { count: data.changed_files_commits })}</p>
              <ul className="divide-y">
                {data.changed_files.slice(0, 12).map((f) => (
                  <li key={f.path} className="flex justify-between gap-4 py-1.5 text-sm">
                    <code className="min-w-0 font-mono break-all">{f.path}</code>
                    <span className="shrink-0 text-muted-foreground tabular-nums">{t("git.commitCount", { count: f.commits })}</span>
                  </li>
                ))}
              </ul>
            </Card>
            <Card
              title={t("git.history")}
              className="lg:col-span-2"
              actions={
                <Select
                  aria-label={t("git.branch")}
                  className="max-w-64"
                  value={branch}
                  onChange={(e) => {
                    setBranch(e.target.value);
                    setOffset(0);
                  }}
                >
                  <option value="">{t("git.currentBranch")}</option>
                  {branches.data?.items.map((b) => (
                    <option key={b.name} value={b.name}>
                      {b.name}
                    </option>
                  ))}
                </Select>
              }
            >
              <Await query={commits}>
                {(page) => (
                  <>
                    <ul className="divide-y">
                      {page.items.map((c) => (
                        <li key={c.sha} className="py-2">
                          <p className="font-medium break-words">
                            {c.subject}{" "}
                            {c.tags.map((tag) => (
                              <Badge key={tag}>{tag}</Badge>
                            ))}
                          </p>
                          <p className="flex flex-wrap gap-x-3 text-sm text-muted-foreground">
                            <code className="font-mono">{c.sha.slice(0, 8)}</code>
                            <span>{c.author}</span>
                            <span>{format.dateTime(c.date)}</span>
                            {c.files > 0 && (
                              <span className="tabular-nums">
                                {t("common.files", { count: c.files })}, +{format.number(c.added)} −{format.number(c.deleted)}
                              </span>
                            )}
                          </p>
                        </li>
                      ))}
                    </ul>
                    <Pager offset={offset} size={PAGE} total={page.total} onChange={setOffset} />
                  </>
                )}
              </Await>
            </Card>
          </div>
        )
      }
    </Await>
  );
}
