import { FolderGit2, LayoutDashboard, Settings as SettingsIcon } from "lucide-react";
import { useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Link, NavLink, Outlet, type RouteObject, ScrollRestoration, useRouteError } from "react-router";
import { call, type Language } from "./lib/api";
import { applyLanguage, applyTheme } from "./lib/i18n";
import { useChange, useSettings, useTitle } from "./lib/hooks";
import { cn, Empty, ErrorMessage } from "./components/ui";
import { Dashboard } from "./pages/Dashboard";
import { Decisions, Tasks } from "./pages/Knowledge";
import { Documents } from "./pages/Documents";
import { Explorer } from "./pages/Explorer";
import { GitActivity } from "./pages/GitActivity";
import { Handover } from "./pages/Handover";
import { Overview } from "./pages/Overview";
import { ProjectLayout } from "./pages/ProjectLayout";
import { Projects } from "./pages/Projects";
import { Settings } from "./pages/Settings";

const links = [
  { to: "/", key: "dashboard", icon: LayoutDashboard },
  { to: "/projects", key: "projects", icon: FolderGit2 },
  { to: "/settings", key: "settings", icon: SettingsIcon },
];

function LanguageSwitch() {
  const { t, i18n } = useTranslation();
  const save = useChange((language: Language) => call("PATCH", "/settings", { language }));
  return (
    <div role="group" aria-label={t("nav.language")} className="flex rounded border border-control text-sm">
      {(["vi", "en"] as const).map((language) => (
        <button
          key={language}
          type="button"
          lang={language}
          aria-pressed={i18n.language === language}
          onClick={() => {
            applyLanguage(language);
            save.mutate(language);
          }}
          className={cn("min-h-9 flex-1 px-2.5 py-1 whitespace-nowrap", i18n.language === language && "bg-primary text-primary-foreground")}
        >
          {language === "vi" ? "Tiếng Việt" : "English"}
        </button>
      ))}
    </div>
  );
}

function Layout() {
  const { t } = useTranslation();
  const settings = useSettings();
  const { language, theme } = settings.data ?? {};
  useEffect(() => {
    if (language) applyLanguage(language);
  }, [language]);
  useEffect(() => {
    if (theme) applyTheme(theme);
  }, [theme]);
  return (
    <div className="min-h-dvh md:grid md:grid-cols-[13.5rem_minmax(0,1fr)]">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:z-20 focus:m-2 focus:bg-card focus:p-2">
        {t("nav.skip")}
      </a>
      <header className="flex flex-wrap items-center gap-3 border-b bg-card p-3 md:sticky md:top-0 md:h-dvh md:flex-col md:items-stretch md:gap-6 md:border-r md:border-b-0 md:p-4">
        <Link to="/" className="flex items-center gap-2 font-semibold">
          <img src="/favicon.svg" alt="" className="size-7" />
          Project Passport
        </Link>
        <nav aria-label={t("nav.main")} className="order-last flex w-full gap-1 md:order-none md:flex-1 md:flex-col">
          {links.map(({ to, key, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) => cn("flex min-h-9 items-center gap-2 rounded px-2.5 py-1.5 text-sm hover:bg-muted", isActive && "bg-muted font-semibold")}
            >
              <Icon aria-hidden className="size-4 shrink-0" />
              {t(`nav.${key}`)}
            </NavLink>
          ))}
        </nav>
        <div className="ml-auto md:ml-0">
          <LanguageSwitch />
        </div>
      </header>
      <main id="main" tabIndex={-1} className="mx-auto w-full max-w-6xl p-4 outline-none md:p-8">
        <Outlet />
      </main>
      <ScrollRestoration />
    </div>
  );
}

function NotFound() {
  const { t } = useTranslation();
  useTitle(t("notFound.title"));
  return (
    <Empty title={t("notFound.title")}>
      <Link to="/projects" className="text-primary underline">
        {t("notFound.back")}
      </Link>
    </Empty>
  );
}

function Crash() {
  const error = useRouteError();
  return (
    <div className="p-6">
      <ErrorMessage error={error} retry={() => location.reload()} />
    </div>
  );
}

export const routes: RouteObject[] = [
  {
    element: <Layout />,
    errorElement: <Crash />,
    children: [
      { path: "/", element: <Dashboard /> },
      { path: "/projects", element: <Projects /> },
      { path: "/settings", element: <Settings /> },
      {
        path: "/projects/:id",
        element: <ProjectLayout />,
        children: [
          { index: true, element: <Overview /> },
          { path: "explorer", element: <Explorer /> },
          { path: "git", element: <GitActivity /> },
          { path: "documents", element: <Documents /> },
          { path: "tasks", element: <Tasks /> },
          { path: "decisions", element: <Decisions /> },
          { path: "handover", element: <Handover /> },
        ],
      },
      { path: "*", element: <NotFound /> },
    ],
  },
];
