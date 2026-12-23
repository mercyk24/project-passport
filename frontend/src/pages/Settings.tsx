import { useQuery } from "@tanstack/react-query";
import { type FormEvent } from "react";
import { useTranslation } from "react-i18next";
import { type AiStatus, call, get, type Settings as Data } from "../lib/api";
import { useChange, useSettings, useTitle } from "../lib/hooks";
import { Await, Button, Card, Checkbox, ErrorMessage, Field, Input, Select, useErrorText } from "../components/ui";

export function Settings() {
  const { t } = useTranslation();
  useTitle(t("nav.settings"));
  const query = useSettings();
  return (
    <>
      <h1 className="mb-6 text-2xl font-semibold">{t("nav.settings")}</h1>
      <Await query={query}>{(data) => <Form data={data} />}</Await>
    </>
  );
}

function Form({ data }: { data: Data }) {
  const { t } = useTranslation();
  const save = useChange((changes: Partial<Data>) => call<Data>("PATCH", "/settings", changes));
  const health = useQuery({ queryKey: ["health"], queryFn: () => get<{ version: string; git: boolean }>("/health") });
  return (
    <div className="max-w-2xl space-y-4">
      <ErrorMessage error={save.error} />
      <Card title={t("settings.appearance")}>
        <Field label={t("settings.theme")}>
          {(p) => (
            <Select {...p} className="max-w-64" value={data.theme} onChange={(e) => save.mutate({ theme: e.target.value as Data["theme"] })}>
              {["system", "light", "dark"].map((theme) => (
                <option key={theme} value={theme}>
                  {t(`settings.themes.${theme}`)}
                </option>
              ))}
            </Select>
          )}
        </Field>
      </Card>
      <Card title={t("settings.ai")}>
        <div className="space-y-4">
          <Checkbox
            label={t("settings.aiEnabled")}
            hint={t("settings.aiEnabledHint")}
            checked={data.ai_enabled}
            disabled={save.isPending}
            onChange={(e) => save.mutate({ ai_enabled: e.target.checked })}
          />
          {data.ai_enabled && <AiSettings data={data} save={save.mutate} busy={save.isPending} />}
        </div>
      </Card>
      <Card title={t("settings.about")}>
        <p className="text-sm">
          Project Passport {health.data?.version}. {t("settings.local")}
        </p>
        {health.data && !health.data.git && <ErrorMessage error="git_not_installed" />}
      </Card>
    </div>
  );
}

function AiSettings({ data, save, busy }: { data: Data; save: (changes: Partial<Data>) => void; busy: boolean }) {
  const { t } = useTranslation();
  const errorText = useErrorText();
  const status = useQuery({ queryKey: ["ai", data.ai_base_url, data.ai_allow_remote], queryFn: () => get<AiStatus>("/ai/status") });
  const models = status.data?.models ?? [];
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    save({ ai_base_url: String(new FormData(event.currentTarget).get("url")) });
  };
  return (
    <div className="space-y-4 border-t pt-4">
      <p role="status" className="text-sm font-medium">
        {!status.data
          ? t("settings.checking")
          : status.data.state === "ready"
            ? t("settings.ready", { count: models.length })
            : errorText(status.data.error)}
      </p>
      <form onSubmit={submit} className="flex flex-wrap items-end gap-2">
        <div className="min-w-0 flex-1 basis-64">
          <Field label={t("settings.address")}>{(p) => <Input {...p} name="url" type="url" required defaultValue={data.ai_base_url} className="font-mono" />}</Field>
        </div>
        <Button type="submit" busy={busy}>
          {t("common.save")}
        </Button>
        <Button busy={status.isFetching} onClick={() => void status.refetch()}>
          {t("settings.check")}
        </Button>
      </form>
      <Field label={t("settings.model")}>
        {(p) => (
          <Select {...p} className="max-w-80" value={data.ai_model} onChange={(e) => save({ ai_model: e.target.value })}>
            <option value="">{t("common.none")}</option>
            {data.ai_model && !models.some((m) => m.name === data.ai_model) && (
              <option value={data.ai_model}>{t("settings.notInstalled", { model: data.ai_model })}</option>
            )}
            {models.map((m) => (
              <option key={m.name} value={m.name} disabled={m.cloud && !data.ai_allow_remote}>
                {m.cloud ? t("settings.cloudModel", { model: m.name }) : m.name}
              </option>
            ))}
          </Select>
        )}
      </Field>
      <Checkbox label={t("settings.allowRemote")} hint={t("settings.allowRemoteHint")} checked={data.ai_allow_remote} disabled={busy} onChange={(e) => save({ ai_allow_remote: e.target.checked })} />
    </div>
  );
}
