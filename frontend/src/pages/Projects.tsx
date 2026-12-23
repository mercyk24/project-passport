import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { Link, useNavigate, useSearchParams } from "react-router";
import { call, get, type Page, type Project } from "../lib/api";
import { useChange, useFormat, useTitle } from "../lib/hooks";
import { Await, Badge, Button, Card, Dialog, Empty, ErrorMessage, Field, Input, Textarea } from "../components/ui";

const PAGE = 50;

function CreateProject({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [scanning, setScanning] = useState(false);
  const create = useChange(async (form: FormData) => {
    const path = String(form.get("path") ?? "").trim();
    const project = await call<Project>("POST", "/projects", {
      name: String(form.get("name")),
      description: String(form.get("description") ?? ""),
      repository_path: path || null,
    });
    if (path) {
      setScanning(true);
      // The project exists already. Its page shows any scan problem and offers another try.
      await call("POST", `/projects/${project.id}/scans`).catch(() => undefined);
    }
    void navigate(`/projects/${project.id}`);
  });
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    create.mutate(new FormData(event.currentTarget));
  };
  return (
    <Dialog title={t("projects.add")} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Field label={t("fields.name")}>{(p) => <Input {...p} name="name" required pattern=".*\S.*" maxLength={200} />}</Field>
        <Field label={t("projects.path")} hint={t("projects.pathHint")}>
          {(p) => <Input {...p} name="path" spellCheck={false} autoComplete="off" className="font-mono" />}
        </Field>
        <Field label={t("fields.description")}>{(p) => <Textarea {...p} name="description" rows={3} />}</Field>
        <ErrorMessage error={create.error} />
        <div className="flex items-center justify-end gap-2">
          {scanning && <span role="status">{t("scan.running")}</span>}
          <Button onClick={onClose}>{t("common.cancel")}</Button>
          <Button type="submit" variant="primary" busy={create.isPending}>
            {t("projects.create")}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}

export function Projects() {
  const { t } = useTranslation();
  const format = useFormat();
  useTitle(t("nav.projects"));
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState("");
  const [archived, setArchived] = useState(false);
  const [offset, setOffset] = useState(0);
  const query = useQuery({
    queryKey: ["projects", archived, search, offset],
    queryFn: () => get<Page<Project>>(`/projects?archived=${archived}&q=${encodeURIComponent(search)}&limit=${PAGE}&offset=${offset}`),
    placeholderData: keepPreviousData,
  });
  return (
    <>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">{t("nav.projects")}</h1>
        <Button variant="primary" onClick={() => setParams({ new: "1" })}>
          <Plus aria-hidden className="size-4" />
          {t("projects.add")}
        </Button>
      </div>
      <Card>
        <div className="mb-4 flex flex-wrap items-center gap-4">
          <Input
            type="search"
            aria-label={t("projects.search")}
            placeholder={t("projects.search")}
            className="max-w-xs"
            maxLength={200}
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setOffset(0);
            }}
          />
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="size-4 accent-primary"
              checked={archived}
              onChange={(e) => {
                setArchived(e.target.checked);
                setOffset(0);
              }}
            />
            {t("projects.archivedOnly")}
          </label>
        </div>
        <Await query={query}>
          {(page) =>
            page.total === 0 ? (
              <Empty title={t(search ? "projects.noMatch" : archived ? "projects.noArchived" : "projects.empty")}>
                {!search && !archived && t("dashboard.emptyHint")}
              </Empty>
            ) : (
              <>
                <ul className="divide-y">
                  {page.items.map((p) => (
                    <li key={p.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-3">
                      <div className="min-w-0 flex-1 basis-64">
                        <Link to={`/projects/${p.id}`} className="font-medium break-words hover:underline">
                          {p.name}
                        </Link>
                        <p className="truncate font-mono text-xs text-muted-foreground">{p.repository?.root_path ?? t("projects.noRepository")}</p>
                      </div>
                      <Badge>{t(`values.${p.status}`)}</Badge>
                      <span className="text-sm text-muted-foreground">{format.date(p.updated_at)}</span>
                    </li>
                  ))}
                </ul>
                <Pager offset={offset} size={PAGE} total={page.total} onChange={setOffset} />
              </>
            )
          }
        </Await>
      </Card>
      {params.has("new") && <CreateProject onClose={() => setParams({})} />}
    </>
  );
}

export function Pager({ offset, size, total, onChange }: { offset: number; size: number; total: number; onChange: (offset: number) => void }) {
  const { t } = useTranslation();
  const format = useFormat();
  if (total <= size) return null;
  return (
    <div className="mt-3 flex items-center justify-between gap-3 text-sm">
      <span>
        {t("common.range", { from: format.number(offset + 1), to: format.number(Math.min(offset + size, total)), total: format.number(total) })}
      </span>
      <div className="flex gap-2">
        <Button disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - size))}>
          {t("common.previous")}
        </Button>
        <Button disabled={offset + size >= total} onClick={() => onChange(offset + size)}>
          {t("common.next")}
        </Button>
      </div>
    </div>
  );
}
