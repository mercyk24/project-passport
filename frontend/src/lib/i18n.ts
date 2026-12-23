import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import en from "../locales/en.json";
import vi from "../locales/vi.json";
import type { Language } from "./api";

function read(key: string): string | null {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}
export function remember(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    // Storage can be blocked. The server keeps the setting anyway.
  }
}

export const initialTheme = () => read("passport.theme") ?? "system";

function initialLanguage(): Language {
  const saved = read("passport.language");
  if (saved === "en" || saved === "vi") return saved;
  return navigator.language.toLowerCase().startsWith("vi") ? "vi" : "en";
}

i18n.on("languageChanged", (language) => {
  document.documentElement.lang = language;
});
void i18n.use(initReactI18next).init({
  resources: { en: { translation: en }, vi: { translation: vi } },
  lng: initialLanguage(),
  fallbackLng: "en",
  interpolation: { escapeValue: false },
});

export function applyLanguage(language: Language) {
  remember("passport.language", language);
  if (i18n.language !== language) void i18n.changeLanguage(language);
}

const dark = typeof matchMedia === "function" ? matchMedia("(prefers-color-scheme: dark)") : null;
let theme = "system";
function paint() {
  const useDark = theme === "dark" || (theme === "system" && dark?.matches);
  document.documentElement.dataset.theme = useDark ? "dark" : "light";
}
dark?.addEventListener("change", paint);
export function applyTheme(next: string) {
  theme = next;
  remember("passport.theme", next);
  paint();
}

export default i18n;
