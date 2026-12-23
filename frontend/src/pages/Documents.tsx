import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { useBlocker, useSearchParams } from "react-router";
import { ApiError, call, type DocumentState, download, get, type Page } from "../lib/api";
import { useChange, useFormat, useProject } from "../lib/hooks";
import { Await, Badge, Button, Card, cn, Confirm, Empty, ErrorMessage, Textarea } from "../components/ui";
import { Markdown } from "../components/Markdown";

interface Doc {
  kind: string;
  content: string;
  generated_at: string;
  updated_at: string;
}

export function Documents() {
  const { t } = useTranslation();
  const { language } = useFormat();
  const project = useProject();
  const [params, setParams] = useSearchParams();
  const base = `/projects/${project.id}/documents`;
  const list = useQuery({
    queryKey: ["project", project.id, "documents", language],
    queryFn: () => get<Page<DocumentState>>(`${base}?language=${language}`),
  });
  const exportAll = useChange<void>(() => download("GET", `${base}/export?language=${language}`));
  return (
    <Await query={list}>
      {({ items }) => {
        const selected = items.find((d) => d.kind === params.get("doc")) ?? items[0]!;
        return (
          <div className="grid items-start gap-4 lg:grid-cols-[16rem_minmax(0,1fr)]">
            <Card title={t("tabs.documents")}>
              <ul className="-mx-2 space-y-0.5">
                {items.map((d) => (
                  <li key={d.kind}>
                    <button
                      type="button"
                      aria-current={d.kind === selected.kind ? "true" : undefined}
                      onClick={() => setParams({ doc: d.kind })}
                      className={cn("flex w-full flex-wrap items-center justify-between gap-1 rounded px-2 py-1.5 text-left text-sm hover:bg-muted", d.kind === selected.kind && "bg-muted font-semibold")}
                    >
                      {t(`documents.kinds.${d.kind}`)}
                      <span className="text-xs font-normal text-muted-foreground">
                        {t(!d.exists ? "documents.missing" : d.outdated ? "documents.outdated" : "documents.ready")}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
              <Button className="mt-4 w-full" busy={exportAll.isPending} disabled={!items.some((d) => d.exists)} onClick={() => exportAll.mutate()}>
                {t("documents.exportAll")}
              </Button>
              <ErrorMessage error={exportAll.error} />
            </Card>
            <Editor key={`${selected.kind}.${language}`} state={selected} base={base} />
          </div>
        );
      }}
    </Await>
  );
}

function Editor({ state, base }: { state: DocumentState; base: string }) {
  const { t } = useTranslation();
  const format = useFormat();
  const project = useProject();
  const url = `${base}/${state.kind}`;
  const query = useQuery({
    queryKey: ["project", project.id, "document", state.kind, format.language],
    queryFn: () => get<Doc>(`${url}?language=${format.language}`),
    enabled: state.exists,
  });
  const [draft, setDraft] = useState<string | null>(null);
  const [asking, setAsking] = useState(false);
  const generate = useChange(
    (replace: boolean) => call("POST", `${url}/generate`, { language: format.language, replace_edits: replace }),
    () => {
      setAsking(false);
      setDraft(null);
    },
  );
  const save = useChange((content: string) => call("PUT", `${url}?language=${format.language}`, { content }), () => setDraft(null));
  const file = useChange<void>(() => download("GET", `${base}/export?language=${format.language}&kind=${state.kind}`));
  const dirty = draft !== null && draft !== query.data?.content;
  const blocker = useBlocker(({ currentLocation: a, nextLocation: b }) => dirty && a.pathname + a.search !== b.pathname + b.search);
  useEffect(() => {
    if (!dirty) return;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    addEventListener("beforeunload", warn);
    return () => removeEventListener("beforeunload", warn);
  }, [dirty]);
  const edited = generate.error instanceof ApiError && generate.error.code === "document_has_edits";
  const title = t(`documents.kinds.${state.kind}`);

  return (
    <Card
      title={
        <span className="flex flex-wrap items-center gap-2">
          {title} {state.edited && <Badge>{t("documents.edited")}</Badge>}
        </span>
      }
      actions={
        draft !== null ? (
          <>
            <Button onClick={() => setDraft(null)}>{t("documents.discard")}</Button>
            <Button variant="primary" busy={save.isPending} onClick={() => save.mutate(draft)}>
              {t("common.save")}
            </Button>
          </>
        ) : (
          <>
            {state.exists && (
              <>
                <Button disabled={!query.data || generate.isPending} onClick={() => setDraft(query.data?.content ?? "")}>
                  {t("common.edit")}
                </Button>
                <Button busy={file.isPending} onClick={() => file.mutate()}>
                  {t("documents.download")}
                </Button>
              </>
            )}
            <Button
              variant={state.exists ? "outline" : "primary"}
              busy={generate.isPending}
              onClick={() => (state.edited ? setAsking(true) : generate.mutate(false))}
            >
              {t(state.exists ? "documents.regenerate" : "documents.generate")}
            </Button>
          </>
        )
      }
    >
      <ErrorMessage error={(edited ? null : generate.error) ?? save.error ?? file.error} />
      {!state.exists ? (
        <Empty title={t("documents.none")}>{t("documents.noneHint")}</Empty>
      ) : (
        <Await query={query}>
          {(doc) =>
            draft !== null ? (
              <div className="grid gap-4 xl:grid-cols-2">
                <div>
                  <Textarea aria-label={t("documents.content", { title })} className="h-[65dvh] font-mono" value={draft} onChange={(e) => setDraft(e.target.value)} spellCheck={false} />
                  <p className="mt-1 text-sm text-muted-foreground">{t("documents.markerHint")}</p>
                </div>
                <div className="max-h-[65dvh] overflow-y-auto" tabIndex={0} role="region" aria-label={t("documents.preview")}>
                  <Markdown>{draft}</Markdown>
                </div>
              </div>
            ) : (
              <>
                <p className="mb-4 text-sm text-muted-foreground">{t("documents.generatedOn", { date: format.dateTime(doc.generated_at) })}</p>
                <Markdown>{doc.content}</Markdown>
              </>
            )
          }
        </Await>
      )}
      {(asking || edited) && (
        <Confirm
          title={t("documents.replaceTitle")}
          body={t("documents.replaceBody")}
          action={t("documents.replace")}
          busy={generate.isPending}
          onConfirm={() => generate.mutate(true)}
          onClose={() => {
            generate.reset();
            setAsking(false);
          }}
        />
      )}
      {blocker.state === "blocked" && (
        <Confirm
          title={t("documents.leaveTitle")}
          body={t("documents.leaveBody")}
          action={t("documents.leave")}
          onConfirm={() => blocker.proceed()}
          onClose={() => blocker.reset()}
        />
      )}
    </Card>
  );
}
