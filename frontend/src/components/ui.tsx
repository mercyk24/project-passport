/** Small shadcn/ui-style building blocks, kept as source in this project. */
import { clsx, type ClassValue } from "clsx";
import { Bot, CircleAlert, CircleCheck, CircleHelp, Loader, UserRound, X } from "lucide-react";
import { type ComponentProps, type ReactNode, useEffect, useId, useRef } from "react";
import { useTranslation } from "react-i18next";
import { twMerge } from "tailwind-merge";
import { ApiError } from "../lib/api";

export const cn = (...values: ClassValue[]) => twMerge(clsx(values));

const variants = {
  primary: "bg-primary text-primary-foreground hover:opacity-90",
  outline: "border border-control bg-card hover:bg-muted",
  ghost: "hover:bg-muted",
  destructive: "border border-destructive text-destructive hover:bg-muted",
};
export const buttonClass = (variant: keyof typeof variants = "outline", className?: string) =>
  cn(
    "inline-flex min-h-9 items-center justify-center gap-2 rounded px-3 py-1.5 text-sm font-medium transition-colors disabled:opacity-60",
    variants[variant],
    className,
  );

export function Button({
  variant,
  busy,
  className,
  children,
  ...props
}: ComponentProps<"button"> & { variant?: keyof typeof variants; busy?: boolean }) {
  return (
    <button type="button" className={buttonClass(variant, className)} aria-busy={busy} {...props} disabled={busy || props.disabled}>
      {busy && <Loader aria-hidden className="size-4 animate-spin" />}
      {children}
    </button>
  );
}

export function IconButton({ label, className, ...props }: ComponentProps<"button"> & { label: string }) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={cn("inline-flex size-9 shrink-0 items-center justify-center rounded hover:bg-muted", className)}
      {...props}
    />
  );
}

const control = "w-full rounded border border-control bg-card px-2.5 py-1.5 text-sm min-h-9";
export const Input = ({ className, ...props }: ComponentProps<"input">) => (
  <input className={cn(control, className)} {...props} />
);
export const Textarea = ({ className, ...props }: ComponentProps<"textarea">) => (
  <textarea rows={4} className={cn(control, className)} {...props} />
);
export const Select = ({ className, ...props }: ComponentProps<"select">) => (
  <select className={cn(control, className)} {...props} />
);

export function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: (props: { id: string; "aria-describedby"?: string }) => ReactNode;
}) {
  const id = useId();
  return (
    <div className="space-y-1">
      <label htmlFor={id} className="block text-sm font-medium">
        {label}
      </label>
      {children({ id, "aria-describedby": hint ? `${id}-hint` : undefined })}
      {hint && (
        <p id={`${id}-hint`} className="text-sm text-muted-foreground">
          {hint}
        </p>
      )}
    </div>
  );
}

export function Checkbox({ label, hint, ...props }: ComponentProps<"input"> & { label: string; hint?: string }) {
  const id = useId();
  return (
    <div className="flex gap-2.5">
      <input type="checkbox" id={id} className="mt-1 size-4 accent-primary" aria-describedby={hint && `${id}-hint`} {...props} />
      <div>
        <label htmlFor={id} className="text-sm font-medium">
          {label}
        </label>
        {hint && (
          <p id={`${id}-hint`} className="text-sm text-muted-foreground">
            {hint}
          </p>
        )}
      </div>
    </div>
  );
}

export function Card({
  title,
  actions,
  children,
  className,
}: {
  title?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section className={cn("min-w-0 rounded-md border bg-card p-4", className)}>
      {(title || actions) && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          {title && <h2 className="text-base font-semibold">{title}</h2>}
          {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

export const Badge = ({ className, ...props }: ComponentProps<"span">) => (
  <span
    className={cn("inline-flex items-center rounded bg-muted px-1.5 py-0.5 text-xs font-medium whitespace-nowrap", className)}
    {...props}
  />
);

const provenance = {
  verified: { icon: CircleCheck, className: "text-verified" },
  inferred: { icon: CircleHelp, className: "text-inferred" },
  recorded: { icon: UserRound, className: "text-recorded" },
  ai: { icon: Bot, className: "text-ai" },
};
/** Shows where a statement comes from: icon and word, never colour alone. */
export function Provenance({ kind, source }: { kind: keyof typeof provenance; source?: string }) {
  const { t } = useTranslation();
  const { icon: Icon, className } = provenance[kind];
  return (
    <span className="inline-flex min-w-0 items-center gap-1 text-xs text-muted-foreground" title={t(`provenance.${kind}Hint`)}>
      <Icon aria-hidden className={cn("size-3.5 shrink-0", className)} />
      <span className={cn("whitespace-nowrap", className)}>{t(`provenance.${kind}`)}</span>
      {source && <code className="truncate font-mono">{source}</code>}
    </span>
  );
}

export function Loading() {
  const { t } = useTranslation();
  return (
    <p role="status" className="flex items-center gap-2 py-6 text-muted-foreground">
      <Loader aria-hidden className="size-4 animate-spin" />
      {t("common.loading")}
    </p>
  );
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="py-6">
      <p className="font-medium">{title}</p>
      {children && <div className="mt-1 max-w-prose text-sm text-muted-foreground">{children}</div>}
    </div>
  );
}

export function useErrorText() {
  const { t, i18n } = useTranslation();
  return (error: unknown): string => {
    const code = error instanceof ApiError ? error.code : typeof error === "string" ? error : "unexpected";
    return i18n.exists(`errors.${code}`) ? t(`errors.${code}`) : t("errors.unexpected");
  };
}

export function ErrorMessage({ error, retry }: { error: unknown; retry?: () => void }) {
  const { t } = useTranslation();
  const text = useErrorText();
  if (!error) return null;
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded border border-destructive bg-card px-3 py-2 text-sm">
      <CircleAlert aria-hidden className="size-4 shrink-0 text-destructive" />
      <span className="min-w-0 flex-1">{text(error)}</span>
      {retry && <Button onClick={retry}>{t("common.retry")}</Button>}
    </div>
  );
}

/** Renders loading and error states so that pages only describe the ready state. */
export function Await<T>({
  query,
  children,
}: {
  query: { data: T | undefined; error: unknown; refetch: () => unknown };
  children: (data: T) => ReactNode;
}) {
  if (query.data !== undefined) return <>{children(query.data)}</>;
  return query.error ? <ErrorMessage error={query.error} retry={() => void query.refetch()} /> : <Loading />;
}

/** The browser's own dialog provides the focus trap, Escape and an inert background. */
export function Dialog({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const { t } = useTranslation();
  const ref = useRef<HTMLDialogElement>(null);
  const id = useId();
  useEffect(() => {
    const dialog = ref.current;
    dialog?.showModal();
    return () => dialog?.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-labelledby={id}
      onCancel={(event) => {
        event.preventDefault();
        onClose();
      }}
      className="m-auto max-h-[90dvh] w-[min(36rem,calc(100vw-2rem))] overflow-y-auto rounded-md border bg-card p-5 text-foreground backdrop:bg-black/50"
    >
      <div className="mb-4 flex items-start justify-between gap-4">
        <h2 id={id} className="text-lg font-semibold">
          {title}
        </h2>
        <IconButton label={t("common.close")} onClick={onClose} className="-mt-1 -mr-1">
          <X aria-hidden className="size-4" />
        </IconButton>
      </div>
      {children}
    </dialog>
  );
}

export function Confirm({
  title,
  body,
  action,
  busy,
  error,
  onConfirm,
  onClose,
}: {
  title: string;
  body: string;
  action: string;
  busy?: boolean;
  error?: unknown;
  onConfirm: () => void;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  return (
    <Dialog title={title} onClose={onClose}>
      <p className="mb-5">{body}</p>
      <ErrorMessage error={error} />
      <div className="mt-4 flex justify-end gap-2">
        <Button onClick={onClose}>{t("common.cancel")}</Button>
        <Button variant="destructive" busy={busy} onClick={onConfirm}>
          {action}
        </Button>
      </div>
    </Dialog>
  );
}
