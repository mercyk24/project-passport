import { useState } from "react";
import { useTranslation } from "react-i18next";
import type { GitSummary } from "../lib/api";
import { useFormat } from "../lib/hooks";

/** One series, so one colour and no legend. The table holds the same numbers. */
export function WeeklyCommits({ weeks }: { weeks: GitSummary["weeks"] }) {
  const { t } = useTranslation();
  const format = useFormat();
  const [active, setActive] = useState<number | null>(null);
  const top = Math.max(1, ...weeks.map((w) => w.commits));
  const total = weeks.reduce((sum, w) => sum + w.commits, 0);
  const shown = active === null ? null : weeks[active];
  return (
    <figure>
      <div className="flex gap-2">
        <div aria-hidden className="flex h-36 flex-col justify-between text-right text-xs text-muted-foreground tabular-nums">
          <span>{format.number(top)}</span>
          <span>0</span>
        </div>
        <div className="relative min-w-0 flex-1" onMouseLeave={() => setActive(null)}>
          <div role="img" aria-label={t("git.chartLabel", { count: total })} className="flex h-36 border-t border-b">
            {weeks.map((w, i) => (
              <div key={w.week} data-week={w.week} className="flex h-full min-w-0 flex-1 items-end px-px hover:bg-muted" onMouseEnter={() => setActive(i)}>
                <div
                  className="w-full rounded-t-[4px] bg-chart"
                  style={{ height: w.commits ? `max(2px, ${(100 * w.commits) / top}%)` : 0 }}
                />
              </div>
            ))}
          </div>
          {shown && active !== null && (
            <div
              className="pointer-events-none absolute -top-2 z-10 -translate-y-full rounded border bg-card px-2 py-1 text-xs whitespace-nowrap shadow-sm"
              style={active < weeks.length / 2 ? { left: `${(100 * active) / weeks.length}%` } : { right: `${(100 * (weeks.length - 1 - active)) / weeks.length}%` }}
            >
              <strong>{t("git.commitCount", { count: shown.commits })}</strong> {t("git.weekOf", { date: format.day(shown.week) })}
            </div>
          )}
          <div aria-hidden className="mt-1 flex justify-between text-xs text-muted-foreground">
            <span>{weeks[0] && format.day(weeks[0].week)}</span>
            <span>{weeks.length > 0 && format.day(weeks[weeks.length - 1]!.week)}</span>
          </div>
        </div>
      </div>
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-muted-foreground">{t("git.showTable")}</summary>
        <table className="mt-2 text-sm">
          <thead>
            <tr>
              <th className="pr-6 text-left font-medium">{t("git.week")}</th>
              <th className="text-right font-medium">{t("git.commits")}</th>
            </tr>
          </thead>
          <tbody>
            {weeks
              .filter((w) => w.commits)
              .map((w) => (
                <tr key={w.week}>
                  <td className="pr-6">{format.day(w.week)}</td>
                  <td className="text-right tabular-nums">{format.number(w.commits)}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
