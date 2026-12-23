import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Link } from "react-router";
import { type Dashboard as Data, get, type OpenItem } from "../lib/api";
import { useFormat, useTitle } from "../lib/hooks";
import { Await, Badge, buttonClass, Card, Empty } from "../components/ui";

function Items({ title, items, total, empty }: { title: string; items: OpenItem[]; total: number; empty: string }) {
  const { t } = useTranslation();
  const format = useFormat();
  return (
    <Card title={`${title} (${format.number(total)})`}>
      {items.length === 0 && <p className="text-muted-foreground">{empty}</p>}
      <ul className="divide-y">
        {items.map((item) => (
          <li key={item.id} className="py-2 first:pt-0 last:pb-0">
            <Link to={`/projects/${item.project_id}/tasks`} className="font-medium break-words hover:underline">
              {item.title}
            </Link>
            <p className="flex flex-wrap gap-2 text-sm text-muted-foreground">
              {item.project_name}
              <Badge>{t(`values.${item.status}`)}</Badge>
              <Badge>{t(`values.${item.level}`)}</Badge>
            </p>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function Dashboard() {
  const { t } = useTranslation();
  const format = useFormat();
  useTitle(t("nav.dashboard"));
  const query = useQuery({ queryKey: ["dashboard"], queryFn: () => get<Data>("/dashboard") });
  return (
    <>
      <h1 className="mb-6 text-2xl font-semibold">{t("nav.dashboard")}</h1>
      <Await query={query}>
        {(data) =>
          data.projects === 0 ? (
            <Card>
              <Empty title={t("dashboard.empty")}>
                <p className="mb-4">{t("dashboard.emptyHint")}</p>
                <Link to="/projects?new=1" className={buttonClass("primary")}>
                  {t("projects.add")}
                </Link>
              </Empty>
            </Card>
          ) : (
            <div className="grid gap-4 lg:grid-cols-2">
              <Card
                className="lg:col-span-2"
                title={`${t("dashboard.recent")} (${format.number(data.projects)})`}
                actions={
                  <Link to="/projects" className={buttonClass()}>
                    {t("dashboard.all")}
                  </Link>
                }
              >
                <ul className="grid gap-x-6 sm:grid-cols-2">
                  {data.recent_projects.map((p) => (
                    <li key={p.id} className="border-t py-3">
                      <Link to={`/projects/${p.id}`} className="font-medium hover:underline">
                        {p.name}
                      </Link>
                      <p className="truncate text-sm text-muted-foreground">
                        {p.current_focus || t("dashboard.updated", { date: format.date(p.updated_at) })}
                      </p>
                    </li>
                  ))}
                </ul>
              </Card>
              <Items title={t("dashboard.tasks")} items={data.tasks} total={data.open_tasks} empty={t("dashboard.noTasks")} />
              <Items title={t("dashboard.issues")} items={data.issues} total={data.open_issues} empty={t("dashboard.noIssues")} />
            </div>
          )
        }
      </Await>
    </>
  );
}
