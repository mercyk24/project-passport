import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { useOutletContext } from "react-router";
import { call, get, type Language, type LatestScan, type Project, type Settings } from "./api";

export function useFormat() {
  const { i18n } = useTranslation();
  const language = i18n.language;
  return {
    language: language as Language,
    date: (value: string) => new Intl.DateTimeFormat(language, { dateStyle: "medium" }).format(new Date(value)),
    /** A calendar date with no time, which must not shift between time zones. */
    day: (value: string) =>
      new Intl.DateTimeFormat(language, { dateStyle: "medium", timeZone: "UTC" }).format(new Date(value)),
    dateTime: (value: string) =>
      new Intl.DateTimeFormat(language, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value)),
    number: (value: number) => new Intl.NumberFormat(language).format(value),
    size: (bytes: number) => {
      const units = ["byte", "kilobyte", "megabyte", "gigabyte"];
      const step = bytes < 1 ? 0 : Math.min(3, Math.floor(Math.log(bytes) / Math.log(1024)));
      return new Intl.NumberFormat(language, {
        style: "unit",
        unit: units[step],
        unitDisplay: step ? "short" : "long",
        maximumFractionDigits: step ? 1 : 0,
      }).format(bytes / 1024 ** step);
    },
  };
}

export function useTitle(title: string | undefined) {
  useEffect(() => {
    document.title = title ? `${title} | Project Passport` : "Project Passport";
  }, [title]);
}

export const useProject = () => useOutletContext<Project>();
export const useSettings = () => useQuery({ queryKey: ["settings"], queryFn: () => get<Settings>("/settings") });
export const useLatestScan = (project: Project) =>
  useQuery({
    queryKey: ["project", project.id, "scan"],
    queryFn: () => get<LatestScan>(`/projects/${project.id}/scans/latest`),
    enabled: project.repository !== null,
  });

/**
 * Sends one change and stays pending until every view shows the result.
 * `done` runs last, so an editor can never reopen with data from before the change.
 */
export function useChange<T = unknown, R = unknown>(send: (input: T) => Promise<R>, done?: (result: R) => void) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: send,
    onSuccess: async (result: R) => {
      await client.invalidateQueries();
      done?.(result);
    },
  });
}

export const useScan = (project: Project) =>
  useChange<void>(() => call("POST", `/projects/${project.id}/scans`));
