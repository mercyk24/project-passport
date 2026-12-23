import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createBrowserRouter } from "react-router";
import { RouterProvider } from "react-router/dom";
import { routes } from "./App";
import { ApiError } from "./lib/api";
import { applyTheme, initialTheme } from "./lib/i18n";
import "./index.css";

applyTheme(initialTheme());
const client = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      // The server is on this machine, so "offline" must not pause requests.
      networkMode: "always",
      retry: (count, error) => count < 1 && error instanceof ApiError && error.code === "server_unreachable",
    },
    mutations: { networkMode: "always" },
  },
});
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <RouterProvider router={createBrowserRouter(routes)} />
    </QueryClientProvider>
  </StrictMode>,
);
