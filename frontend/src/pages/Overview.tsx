import { type FormEvent, useState } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router";
import { call, type LatestScan, type Project } from "../lib/api";
import { useChange, useFormat, useLatestScan, useProject } from "../lib/hooks";
import { Badge, Button, Card, Confirm, Dialog, Empty, ErrorMessage, Field, Input, Provenance, Select, Textarea } from "../components/ui";
import { Markdown } from "../components/Markdown";

const STATUSES = ["planning", "active", "paused", "completed"];

function EditProject({ project, onClose }: { project: Project; onClose: () => void }) {
  const { t } = useTranslation();
  const save = useChange((body: object) => call("PATCH", `/projects/${project.id}`, body), onClose);
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    save.mutate(Object.fromEntries(new FormData(event.currentTarget)));
  };
  return (
    <Dialog title={t("projects.edit")} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4">
        <Field label={t("fields.name")}>
          {(p) => <Input {...p} name="name" defaultValue={project.name} required pattern=".*\S.*" maxLength={200} />}
        </Field>
        <Field label={t("fields.status")}>
          {(p) => (
            <Select {...p} name="status" defaultValue={project.status}>
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {t(`values.${s}`)}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field label={t("fields.description")}>{(p) => <Textarea {...p} name="description" defaultValue={project.description} />}</Field>
        <Field label={t("fields.current_focus")} hint={t("overview.focusHint")}>
          {(p) => <Textarea {...p} name="current_focus" defaultValue={project.current_focus} />}
        </Field>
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

function RepositoryCard({ project }: { project: Project }) {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const [removing, setRemoving] = useState(false);
  const base = `/projects/${project.id}`;
  const link = useChange(
    async (path: string) => {
      await call("PUT", `${base}/repository`, { path });
      await call("POST", `${base}/scans`).catch(() => undefined);
    },
    () => setOpen(false),
  );
  const archive = useChange(() => call("POST", `${base}/${project.archived_at ? "unarchive" : "archive"}`));
  // Leave the page first, so that nothing asks for the deleted project again.
  const remove = useChange(async () => {
    await call("DELETE", base);
    await navigate("/projects");
  });
  const form = !project.repository || open;
  return (
    <Card title={t("overview.repository")}>
      {project.repository && <p className="font-mono text-sm break-all">{project.repository.root_path}</p>}
      {!project.repository && <p className="mb-3 text-sm text-muted-foreground">{t("overview.noRepository")}</p>}
      {form ? (
        <form
          className="mt-3 space-y-3"
          onSubmit={(event) => {
            event.preventDefault();
            link.mutate(String(new FormData(event.currentTarget).get("path")));
          }}
        >
          <Field label={t("projects.path")} hint={t("projects.pathHint")}>
            {(p) => <Input {...p} name="path" required spellCheck={false} autoComplete="off" className="font-mono" />}
          </Field>
          <ErrorMessage error={link.error} />
          <div className="flex gap-2">
            <Button type="submit" variant="primary" busy={link.isPending}>
              {t("overview.link")}
            </Button>
            {open && <Button onClick={() => setOpen(false)}>{t("common.cancel")}</Button>}
          </div>
        </form>
      ) : (
        <Button className="mt-3" onClick={() => setOpen(true)}>
          {t("overview.change")}
        </Button>
      )}
      <div className="mt-4 flex flex-wrap gap-2 border-t pt-4">
        <Button busy={archive.isPending} onClick={() => archive.mutate(undefined)}>
          {t(project.archived_at ? "projects.unarchive" : "projects.archive")}
        </Button>
        <Button variant="destructive" onClick={() => setRemoving(true)}>
          {t("projects.remove")}
        </Button>
      </div>
      <ErrorMessage error={archive.error} />
      {removing && (
        <Confirm
          title={t("projects.removeTitle", { name: project.name })}
          body={t("projects.removeBody")}
          action={t("projects.remove")}
          busy={remove.isPending}
          error={remove.error}
          onConfirm={() => remove.mutate(undefined)}
          onClose={() => setRemoving(false)}
        />
      )}
    </Card>
  );
}

function Facts({ latest }: { latest: LatestScan }) {
  const { t } = useTranslation();
  const format = useFormat();
  const snap = latest.snapshot;
  if (!snap || !latest.scan) return null;
  const row = "flex flex-wrap items-baseline justify-between gap-x-4 gap-y-0.5 py-1.5";
  return (
    <>
      <Card title={t("overview.stack")}>
        {snap.stack.length + snap.runtimes.length === 0 && <p className="text-muted-foreground">{t("overview.nothing")}</p>}
        <ul className="divide-y">
          {[...snap.runtimes, ...snap.stack].map((f) => (
            <li key={`${f.name}${f.version ?? ""}${f.sources[0]}`} className={row}>
              <span className="font-medium">
                {f.name} {f.version && <code className="font-mono text-xs">{f.version}</code>}
              </span>
              <Provenance kind={f.confidence} source={f.sources[0]} />
            </li>
          ))}
        </ul>
      </Card>
      <Card title={t("overview.languages")}>
        {snap.languages.length === 0 && <p className="text-muted-foreground">{t("overview.nothing")}</p>}
        <ul className="divide-y">
          {snap.languages.slice(0, 10).map((l) => (
            <li key={l.name} className={row}>
              <span className="font-medium">{l.name}</span>
              <span className="text-sm text-muted-foreground tabular-nums">
                {format.number(l.percent)}% · {t("common.files", { count: l.files })}
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-3 text-sm text-muted-foreground">
          {t("overview.counts", { files: format.number(snap.counts.files), size: format.size(snap.counts.bytes) })}{" "}
          {t("overview.excluded", { secret: snap.counts.sensitive, links: snap.counts.links })}
        </p>
      </Card>
      <Card title={t("overview.directories")}>
        {snap.directories.length === 0 && <p className="text-muted-foreground">{t("overview.nothing")}</p>}
        <ul className="divide-y">
          {snap.directories.slice(0, 12).map((d) => (
            <li key={d.path} className={row}>
              <span>
                <code className="font-mono text-sm">{d.path}/</code>{" "}
                <span className="text-sm text-muted-foreground">{t("common.files", { count: d.files })}</span>
              </span>
              {d.role && (
                <span className="flex items-center gap-2">
                  <Badge>{t(`roles.${d.role}`)}</Badge>
                  <Provenance kind="inferred" />
                </span>
              )}
            </li>
          ))}
        </ul>
      </Card>
      <Card title={t("overview.commands")}>
        {snap.commands.length === 0 && <p className="text-muted-foreground">{t("overview.nothing")}</p>}
        <ul className="divide-y">
          {snap.commands.slice(0, 15).map((c, i) => (
            <li key={i} className={row}>
              <code className="font-mono text-sm break-all">{c.command}</code>
              <Provenance kind={c.confidence} source={c.source} />
            </li>
          ))}
        </ul>
      </Card>
      <Card title={t("overview.documents")}>
        {snap.documents.length === 0 && <p className="text-muted-foreground">{t("overview.nothing")}</p>}
        <ul className="space-y-1 font-mono text-sm break-all">
          {snap.documents.slice(0, 15).map((d) => (
            <li key={d}>{d}</li>
          ))}
        </ul>
      </Card>
      <Card title={t("overview.tests")}>
        {snap.tests.length === 0 && <p className="text-muted-foreground">{t("overview.nothing")}</p>}
        <ul className="divide-y">
          {snap.tests.slice(0, 15).map((x) => (
            <li key={x.path} className={row}>
              <code className="font-mono text-sm break-all">{x.path}</code>
              <Provenance kind="inferred" />
            </li>
          ))}
        </ul>
      </Card>
      {snap.warnings.length > 0 && (
        <Card title={t("overview.warnings")}>
          <ul className="space-y-1 text-sm">
            {snap.warnings.map((w) => (
              <li key={w.code + w.path}>{t(`warnings.${w.code}`, { path: w.path })}</li>
            ))}
          </ul>
        </Card>
      )}
    </>
  );
}

export function Overview() {
  const { t } = useTranslation();
  const project = useProject();
  const latest = useLatestScan(project);
  const [editing, setEditing] = useState(false);
  const readme = latest.data?.snapshot?.readme;
  return (
    <div className="grid items-start gap-4 lg:grid-cols-2">
      <Card title={t("overview.about")} actions={<Button onClick={() => setEditing(true)}>{t("common.edit")}</Button>}>
        {project.description ? <Markdown>{project.description}</Markdown> : <p className="text-muted-foreground">{t("overview.noDescription")}</p>}
        <h3 className="mt-4 font-semibold">{t("fields.current_focus")}</h3>
        {project.current_focus ? <Markdown>{project.current_focus}</Markdown> : <p className="text-muted-foreground">{t("overview.focusHint")}</p>}
        {readme?.excerpt && (
          <div className="mt-4 border-t pt-4">
            <p className="mb-2">{readme.excerpt}</p>
            <Provenance kind="verified" source={readme.path} />
          </div>
        )}
      </Card>
      <RepositoryCard project={project} />
      {latest.data?.scan ? (
        <Facts latest={latest.data} />
      ) : (
        project.repository &&
        latest.data && (
          <Card className="lg:col-span-2">
            <Empty title={t("scan.never")}>{t("overview.scanHint")}</Empty>
          </Card>
        )
      )}
      {editing && <EditProject project={project} onClose={() => setEditing(false)} />}
    </div>
  );
}
