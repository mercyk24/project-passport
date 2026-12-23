import { Pencil, Plus, Trash2 } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { call, get, type Page } from "../lib/api";
import { useChange, useFormat, useProject } from "../lib/hooks";
import { Await, Badge, Button, Card, Confirm, Dialog, Empty, ErrorMessage, Field, IconButton, Input, Provenance, Select, Textarea } from "./ui";
import { Markdown } from "./Markdown";

export interface FieldSpec {
  name: string;
  type: "text" | "long" | "choice" | "date" | "link";
  options?: readonly string[];
  /** Collection that a link field points to. */
  from?: string;
  initial?: string;
}
export interface RecordSpec {
  collection: "tasks" | "issues" | "decisions" | "notes" | "milestones";
  fields: FieldSpec[];
  /** Statuses hidden until the user asks for all records. */
  closed?: readonly string[];
}
type Row = { id: number; title: string } & Record<string, string | number | null>;

const useRows = (project: number, collection: string, enabled = true) =>
  useQuery({
    queryKey: ["project", project, collection],
    queryFn: () => get<Page<Row>>(`/projects/${project}/${collection}?limit=200`),
    enabled,
  });

export function Records({ spec }: { spec: RecordSpec }) {
  const { t } = useTranslation();
  const format = useFormat();
  const project = useProject();
  const { collection, fields } = spec;
  const base = `/projects/${project.id}/${collection}`;
  const query = useRows(project.id, collection);
  const [editing, setEditing] = useState<Row | "new" | null>(null);
  const [removing, setRemoving] = useState<Row | null>(null);
  const [all, setAll] = useState(false);
  const status = fields.find((f) => f.name === "status");
  const setStatus = useChange((input: { id: number; status: string }) => call("PATCH", `${base}/${input.id}`, { status: input.status }));
  const remove = useChange((id: number) => call("DELETE", `${base}/${id}`), () => setRemoving(null));
  const link = fields.find((f) => f.type === "link");
  const linked = useRows(project.id, link?.from ?? "", link !== undefined);

  return (
    <Card
      title={t(`records.${collection}.title`)}
      actions={
        <>
          {spec.closed && (
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" className="size-4 accent-primary" checked={all} onChange={(e) => setAll(e.target.checked)} />
              {t("records.showClosed")}
            </label>
          )}
          <Button onClick={() => setEditing("new")}>
            <Plus aria-hidden className="size-4" />
            {t(`records.${collection}.add`)}
          </Button>
        </>
      }
    >
      <ErrorMessage error={setStatus.error} />
      <Await query={query}>
        {(page) => {
          const rows = page.items.filter((r) => all || !spec.closed?.includes(String(r.status)));
          if (!page.total) return <Empty title={t(`records.${collection}.empty`)}>{t(`records.${collection}.emptyHint`)}</Empty>;
          return (
            <>
              {!rows.length && <p className="py-4 text-muted-foreground">{t("records.allClosed")}</p>}
              <ul className="divide-y">
                {rows.map((row) => (
                  <li key={row.id} className="flex flex-wrap items-start gap-x-3 gap-y-2 py-3 first:pt-0 last:pb-0">
                    <div className="min-w-0 flex-1 basis-60">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="font-medium break-words">{row.title}</h3>
                        {["kind", "priority", "severity"].map((name) => row[name] && <Badge key={name}>{t(`values.${row[name]}`)}</Badge>)}
                        {(row.due_date || row.decided_on) && (
                          <span className="text-sm text-muted-foreground">
                            {t(row.due_date ? "records.due" : "records.decided", { date: format.day(String(row.due_date ?? row.decided_on)) })}
                          </span>
                        )}
                        {link && row[link.name] && (
                          <span className="text-sm text-muted-foreground">
                            {t(`fields.${link.name}`)}: {linked.data?.items.find((r) => r.id === row[link.name])?.title}
                          </span>
                        )}
                        {row.origin === "ai" && <Provenance kind="ai" />}
                      </div>
                      {fields
                        .filter((f) => f.type === "long" && String(row[f.name] ?? "").trim())
                        .map((f) => (
                          <div key={f.name} className="mt-1 text-sm">
                            {f.name !== "description" && f.name !== "body" && <p className="font-medium text-muted-foreground">{t(`fields.${f.name}`)}</p>}
                            <Markdown>{String(row[f.name])}</Markdown>
                          </div>
                        ))}
                    </div>
                    <div className="flex items-center gap-1">
                      {status && (
                        <Select
                          aria-label={t("records.statusOf", { title: row.title })}
                          className="w-auto"
                          value={String(row.status)}
                          disabled={setStatus.isPending}
                          onChange={(e) => setStatus.mutate({ id: row.id, status: e.target.value })}
                        >
                          {status.options?.map((o) => (
                            <option key={o} value={o}>
                              {t(`values.${o}`)}
                            </option>
                          ))}
                        </Select>
                      )}
                      <IconButton label={t("records.edit", { title: row.title })} onClick={() => setEditing(row)}>
                        <Pencil aria-hidden className="size-4" />
                      </IconButton>
                      <IconButton label={t("records.delete", { title: row.title })} onClick={() => setRemoving(row)}>
                        <Trash2 aria-hidden className="size-4" />
                      </IconButton>
                    </div>
                  </li>
                ))}
              </ul>
              {page.total > page.items.length && <p className="mt-3 text-sm text-muted-foreground">{t("records.limited", { count: page.items.length })}</p>}
            </>
          );
        }}
      </Await>
      {editing && <Editor spec={spec} row={editing === "new" ? null : editing} base={base} onClose={() => setEditing(null)} />}
      {removing && (
        <Confirm
          title={t("records.deleteTitle")}
          body={t("records.deleteBody", { title: removing.title })}
          action={t("common.delete")}
          busy={remove.isPending}
          error={remove.error}
          onConfirm={() => remove.mutate(removing.id)}
          onClose={() => {
            remove.reset();
            setRemoving(null);
          }}
        />
      )}
    </Card>
  );
}

function Editor({ spec, row, base, onClose }: { spec: RecordSpec; row: Row | null; base: string; onClose: () => void }) {
  const { t } = useTranslation();
  const project = useProject();
  const link = spec.fields.find((f) => f.type === "link");
  const choices = useRows(project.id, link?.from ?? "", link !== undefined);
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(spec.fields.map((f) => [f.name, String((row ? row[f.name] : f.initial) ?? "")])),
  );
  const save = useChange((body: object) => (row ? call("PATCH", `${base}/${row.id}`, body) : call("POST", base, body)), onClose);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const body = Object.fromEntries(
      spec.fields.map((f) => {
        const value = values[f.name] ?? "";
        if (f.type === "date") return [f.name, value || null];
        if (f.type === "link") return [f.name, value ? Number(value) : null];
        return [f.name, value];
      }),
    );
    save.mutate(body);
  };
  return (
    <Dialog title={t(`records.${spec.collection}.${row ? "edit" : "add"}`)} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        {spec.fields.map((f) => (
          <Field key={f.name} label={t(`fields.${f.name}`)}>
            {(props) => {
              const common = {
                ...props,
                name: f.name,
                value: values[f.name] ?? "",
                onChange: (e: { target: { value: string } }) => setValues((v) => ({ ...v, [f.name]: e.target.value })),
              };
              if (f.type === "long") return <Textarea {...common} maxLength={50_000} />;
              if (f.type === "date") return <Input {...common} type="date" />;
              if (f.type === "text") return <Input {...common} required pattern=".*\S.*" maxLength={300} />;
              return (
                <Select {...common}>
                  {f.type === "link" && <option value="">{t("common.none")}</option>}
                  {f.type === "link"
                    ? choices.data?.items.map((r) => (
                        <option key={r.id} value={r.id}>
                          {r.title}
                        </option>
                      ))
                    : f.options?.map((o) => (
                        <option key={o} value={o}>
                          {t(`values.${o}`)}
                        </option>
                      ))}
                </Select>
              );
            }}
          </Field>
        ))}
        <ErrorMessage error={save.error} />
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>{t("common.cancel")}</Button>
          <Button type="submit" variant="primary" busy={save.isPending}>
            {t("common.save")}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
