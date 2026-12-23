import { useQuery } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { useEffect, useRef } from "react";
import { useTranslation } from "react-i18next";
import { NavLink, Outlet, useLocation, useParams } from "react-router";
import { get, type Project } from "../lib/api";
import { useFormat, useLatestScan, useScan, useTitle } from "../lib/hooks";
import { Await, Badge, Button, cn, ErrorMessage } from "../components/ui";

const tabs = ["", "explorer", "git", "documents", "tasks", "decisions", "handover"];

function ScanBar({ project }: { project: Project }) {
  const { t } = useTranslation();
  const format = useFormat();
  const latest = useLatestScan(project);
  const scan = useScan(project);
  if (!project.repository) return null;
  const data = latest.data;
  return (
    <div className="mb-4 space-y-2">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted-foreground">
        <span role="status" className={cn(data?.stale && "font-medium text-inferred")}>
          {scan.isPending
            ? t("scan.running")
            : data?.scan
              ? `${t("scan.last", { date: format.dateTime(data.scan.started_at) })} ${
                  data.stale ? t("scan.stale") : data.scan.head_commit ? t("scan.commit", { sha: data.scan.head_commit.slice(0, 8) }) : t("scan.noCommits")
                }`
              : data && t("scan.never")}
        </span>
        <Button busy={scan.isPending} onClick={() => scan.mutate()}>
          {!scan.isPending && <RefreshCw aria-hidden className="size-4" />}
          {t(data?.scan ? "scan.again" : "scan.start")}
        </Button>
      </div>
      <ErrorMessage error={scan.error ?? latest.error ?? data?.repository_error} />
      {data?.scan?.status === "incomplete" && <p className="text-sm text-inferred">{t("scan.incomplete")}</p>}
    </div>
  );
}

/** Keeps the open section visible when the row of tabs is wider than the screen. */
function Tabs({ project }: { project: Project }) {
  const { t } = useTranslation();
  const { pathname } = useLocation();
  const row = useRef<HTMLElement>(null);
  useEffect(() => {
    const tab = row.current?.querySelector<HTMLElement>("[aria-current]");
    if (row.current && tab) row.current.scrollLeft = tab.offsetLeft - (row.current.clientWidth - tab.offsetWidth) / 2;
  }, [pathname]);
  return (
    <nav ref={row} aria-label={t("nav.project")} className="relative mb-6 flex gap-1 overflow-x-auto border-b">
      {tabs.map((tab) => (
        <NavLink
          key={tab}
          to={tab ? `/projects/${project.id}/${tab}` : `/projects/${project.id}`}
          end
          className={({ isActive }) =>
            cn("border-b-2 border-transparent px-3 py-2 text-sm whitespace-nowrap -outline-offset-2 hover:bg-muted", isActive && "border-primary font-semibold")
          }
        >
          {t(`tabs.${tab || "overview"}`)}
        </NavLink>
      ))}
    </nav>
  );
}

export function ProjectLayout() {
  const { t } = useTranslation();
  const { id } = useParams();
  const query = useQuery({ queryKey: ["project", Number(id)], queryFn: () => get<Project>(`/projects/${id}`) });
  useTitle(query.data?.name);
  return (
    <Await query={query}>
      {(project) => (
        <div key={project.id}>
          <div className="mb-2 flex flex-wrap items-center gap-3">
            <h1 className="min-w-0 text-2xl font-semibold break-words">{project.name}</h1>
            <Badge>{t(`values.${project.status}`)}</Badge>
            {project.archived_at && <Badge>{t("projects.archived")}</Badge>}
          </div>
          <ScanBar project={project} />
          <Tabs project={project} />
          <Outlet context={project} />
        </div>
      )}
    </Await>
  );
}
