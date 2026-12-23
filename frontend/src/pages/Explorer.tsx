import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { File, Folder } from "lucide-react";
import { useTranslation } from "react-i18next";
import { useSearchParams } from "react-router";
import { get, type TreeEntry } from "../lib/api";
import { useFormat, useLatestScan, useProject } from "../lib/hooks";
import { Await, Card, Empty } from "../components/ui";

export function Explorer() {
  const { t } = useTranslation();
  const format = useFormat();
  const project = useProject();
  const [params, setParams] = useSearchParams();
  const path = params.get("path") ?? "";
  const latest = useLatestScan(project);
  const scanned = Boolean(latest.data?.scan);
  const query = useQuery({
    queryKey: ["project", project.id, "tree", path],
    queryFn: () => get<{ items: TreeEntry[] }>(`/projects/${project.id}/tree?path=${encodeURIComponent(path)}`),
    enabled: scanned,
    placeholderData: keepPreviousData,
  });
  if (!project.repository || (latest.data && !scanned)) {
    return (
      <Card>
        <Empty title={t("explorer.empty")}>{t("explorer.emptyHint")}</Empty>
      </Card>
    );
  }
  const parts = path.split("/").filter(Boolean);
  const open = (next: string) => setParams(next ? { path: next } : {});
  return (
    <Card>
      <nav aria-label={t("explorer.location")} className="mb-3 flex flex-wrap items-center gap-1 font-mono text-sm">
        <button type="button" className="rounded px-1 py-1 text-primary underline" onClick={() => open("")}>
          {t("explorer.root")}
        </button>
        {parts.map((part, i) => (
          <span key={i}>
            /{" "}
            {i === parts.length - 1 ? (
              <span aria-current="location">{part}</span>
            ) : (
              <button type="button" className="rounded px-1 py-1 text-primary underline" onClick={() => open(parts.slice(0, i + 1).join("/"))}>
                {part}
              </button>
            )}
          </span>
        ))}
      </nav>
      <Await query={query}>
        {({ items }) =>
          items.length === 0 ? (
            <Empty title={t("explorer.noFiles")} />
          ) : (
            <table className="w-full table-fixed text-sm">
              <thead>
                <tr className="border-b text-left">
                  <th className="py-2 font-medium">{t("fields.name")}</th>
                  <th className="hidden w-36 py-2 font-medium sm:table-cell">{t("explorer.contents")}</th>
                  <th className="w-24 py-2 text-right font-medium">{t("explorer.size")}</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.type + item.path} className="border-b last:border-0">
                    <td className="py-1.5">
                      {item.type === "folder" ? (
                        <button type="button" onClick={() => open(item.path)} className="flex max-w-full items-center gap-2 rounded py-1 text-left font-medium hover:underline">
                          <Folder aria-hidden className="size-4 shrink-0 text-primary" />
                          <span className="break-all">{item.name}</span>
                        </button>
                      ) : (
                        <span className="flex items-center gap-2 py-1">
                          <File aria-hidden className="size-4 shrink-0 text-muted-foreground" />
                          <span className="break-all">{item.name}</span>
                        </span>
                      )}
                    </td>
                    <td className="hidden text-muted-foreground sm:table-cell">{item.type === "folder" ? t("common.files", { count: item.files }) : item.language}</td>
                    <td className="text-right text-muted-foreground tabular-nums">{format.size(item.size)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )
        }
      </Await>
      <p className="mt-4 text-sm text-muted-foreground">{t("explorer.note")}</p>
    </Card>
  );
}
