import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { Download } from "lucide-react";
import { useState } from "react";
import { useTranslation } from "react-i18next";
import { call, download, get, type HandoverExport, type HandoverPreview, type Page } from "../lib/api";
import { useChange, useFormat, useProject, useSettings } from "../lib/hooks";
import { Await, Button, Card, Checkbox, ErrorMessage, Field, Input, Provenance, Textarea } from "../components/ui";
import { Markdown } from "../components/Markdown";

const OPTIONS = ["include_notes", "include_activity", "include_documents"] as const;

export function Handover() {
  const { t } = useTranslation();
  const format = useFormat();
  const project = useProject();
  const settings = useSettings();
  const base = `/projects/${project.id}/handover`;
  const [options, setOptions] = useState({ include_notes: true, include_activity: true, include_documents: true });
  const body = { ...options, language: format.language };
  const preview = useQuery({
    queryKey: ["project", project.id, "handover", body],
    queryFn: () => call<HandoverPreview>("POST", `${base}/preview`, body),
    placeholderData: keepPreviousData,
  });
  const history = useQuery({ queryKey: ["project", project.id, "exports"], queryFn: () => get<Page<HandoverExport>>(`${base}/exports`) });
  const save = useChange((kind: "zip" | "markdown") => download("POST", `${base}/export`, { ...body, format: kind }));
  return (
    <div className="grid items-start gap-4 lg:grid-cols-[minmax(0,1fr)_19rem]">
      <Card title={t("handover.preview")} className="order-last lg:order-first">
        <Await query={preview}>{(data) => <Markdown>{data.markdown}</Markdown>}</Await>
      </Card>
      <div className="space-y-4">
        <Card title={t("handover.export")}>
          <p className="mb-4 text-sm text-muted-foreground">{t("handover.intro")}</p>
          <div className="space-y-2">
            {OPTIONS.map((name) => (
              <Checkbox key={name} label={t(`handover.${name}`)} checked={options[name]} onChange={(e) => setOptions({ ...options, [name]: e.target.checked })} />
            ))}
          </div>
          {preview.data && (
            <div className="mt-4 space-y-2 border-t pt-4 text-sm">
              {!preview.data.has_scan && <p className="text-inferred">{t("handover.noScan")}</p>}
              {preview.data.stale && <p className="text-inferred">{t("scan.stale")}</p>}
              <p>{t("handover.redactions", { count: preview.data.redactions })}</p>
              <p>{t("handover.review")}</p>
              <p className="text-muted-foreground">{t("handover.tokens", { amount: format.number(preview.data.approximate_tokens) })}</p>
              <ul className="font-mono text-xs text-muted-foreground">
                {preview.data.files.map((f) => (
                  <li key={f.name} className="flex justify-between gap-2">
                    <span className="break-all">{f.name}</span>
                    <span className="whitespace-nowrap">{format.size(f.bytes)}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          <div className="mt-4 flex flex-col gap-2">
            <Button variant="primary" busy={save.isPending} disabled={!preview.data} onClick={() => save.mutate("zip")}>
              <Download aria-hidden className="size-4" />
              {t("handover.zip")}
            </Button>
            <Button disabled={!preview.data || save.isPending} onClick={() => save.mutate("markdown")}>
              {t("handover.markdown")}
            </Button>
            <ErrorMessage error={save.error} />
          </div>
        </Card>
        {settings.data?.ai_enabled && <AiSummary model={settings.data.ai_model} />}
        {history.data && history.data.total > 0 && (
          <Card title={t("handover.history")}>
            <ul className="divide-y text-sm">
              {history.data.items.slice(0, 8).map((x) => (
                <li key={x.id} className="py-1.5">
                  {format.dateTime(x.created_at)}
                  <p className="text-muted-foreground">
                    {x.format === "zip" ? "ZIP" : "Markdown"}, {format.size(x.size_bytes)}
                    {x.head_commit && <code className="font-mono">, {x.head_commit.slice(0, 8)}</code>}
                  </p>
                </li>
              ))}
            </ul>
          </Card>
        )}
      </div>
    </div>
  );
}

function AiSummary({ model }: { model: string }) {
  const { t } = useTranslation();
  const { language } = useFormat();
  const project = useProject();
  const [prompt, setPrompt] = useState<string | null>(null);
  const [answer, setAnswer] = useState<{ text: string; model: string } | null>(null);
  const [title, setTitle] = useState("");
  const base = `/projects/${project.id}`;
  const prepare = useChange<void, { prompt: string }>(
    () => call("POST", `${base}/ai/prompt`, { language }),
    (r) => {
      setPrompt(r.prompt);
      setAnswer(null);
    },
  );
  const send = useChange<string, { text: string; model: string }>(
    (text) => call("POST", `${base}/ai/summary`, { prompt: text }),
    (r) => {
      setAnswer(r);
      setTitle(t("ai.noteTitle", { model: r.model }));
      setPrompt(null);
    },
  );
  const keep = useChange((text: string) => call("POST", `${base}/notes`, { title, body: text, origin: "ai" }), () => setAnswer(null));
  return (
    <Card title={t("ai.title")}>
      <p className="mb-3 text-sm text-muted-foreground">{t("ai.intro")}</p>
      {prompt === null && !answer && (
        <Button busy={prepare.isPending} disabled={!model} onClick={() => prepare.mutate()}>
          {t("ai.prepare")}
        </Button>
      )}
      {!model && <p className="mt-2 text-sm">{t("errors.ai_model_missing")}</p>}
      {prompt !== null && (
        <div className="space-y-3">
          <Field label={t("ai.prompt", { model })}>{(p) => <Textarea {...p} rows={12} className="font-mono text-xs" value={prompt} maxLength={100_000} onChange={(e) => setPrompt(e.target.value)} />}</Field>
          <div className="flex gap-2">
            <Button variant="primary" busy={send.isPending} disabled={!prompt.trim()} onClick={() => send.mutate(prompt)}>
              {t("ai.send")}
            </Button>
            <Button onClick={() => setPrompt(null)}>{t("common.cancel")}</Button>
          </div>
        </div>
      )}
      {answer && (
        <div className="space-y-3">
          <Provenance kind="ai" source={answer.model} />
          <Markdown>{answer.text}</Markdown>
          <Field label={t("fields.title")}>{(p) => <Input {...p} value={title} maxLength={300} onChange={(e) => setTitle(e.target.value)} />}</Field>
          <div className="flex gap-2">
            <Button busy={keep.isPending} disabled={!title.trim()} onClick={() => keep.mutate(answer.text)}>
              {t("ai.keep")}
            </Button>
            <Button onClick={() => setAnswer(null)}>{t("ai.discard")}</Button>
          </div>
        </div>
      )}
      <ErrorMessage error={prepare.error ?? send.error ?? keep.error} />
    </Card>
  );
}
