import { cn } from "@/lib/utils";
import type { StatusVariant } from "@/types";

interface StatusBadgeProps {
  status: StatusVariant;
  label?: string;
  className?: string;
}

const STATUS_CONFIG: Record<
  StatusVariant,
  { label: string; dotColor: string; bg: string; text: string }
> = {
  active: {
    label: "Active",
    dotColor: "bg-[hsl(var(--color-success))]",
    bg: "bg-[hsl(var(--color-success)/0.12)]",
    text: "text-[hsl(var(--color-success))]",
  },
  inactive: {
    label: "Inactive",
    dotColor: "bg-[hsl(var(--text-muted))]",
    bg: "bg-[hsl(var(--bg-elevated))]",
    text: "text-[hsl(var(--text-muted))]",
  },
  pending: {
    label: "Pending",
    dotColor: "bg-[hsl(var(--color-warning))]",
    bg: "bg-[hsl(var(--color-warning)/0.12)]",
    text: "text-[hsl(var(--color-warning))]",
  },
  processing: {
    label: "Processing",
    dotColor: "bg-[hsl(var(--color-info))]",
    bg: "bg-[hsl(var(--color-info)/0.12)]",
    text: "text-[hsl(var(--color-info))]",
  },
  completed: {
    label: "Completed",
    dotColor: "bg-[hsl(var(--color-success))]",
    bg: "bg-[hsl(var(--color-success)/0.1)]",
    text: "text-[hsl(var(--color-success))]",
  },
  failed: {
    label: "Failed",
    dotColor: "bg-[hsl(var(--color-danger))]",
    bg: "bg-[hsl(var(--color-danger)/0.12)]",
    text: "text-[hsl(var(--color-danger))]",
  },
  warning: {
    label: "Warning",
    dotColor: "bg-[hsl(var(--color-warning))]",
    bg: "bg-[hsl(var(--color-warning)/0.12)]",
    text: "text-[hsl(var(--color-warning))]",
  },
  info: {
    label: "Info",
    dotColor: "bg-[hsl(var(--color-info))]",
    bg: "bg-[hsl(var(--color-info)/0.12)]",
    text: "text-[hsl(var(--color-info))]",
  },
};

/**
 * StatusBadge
 *
 * Pill badge for displaying entity statuses consistently.
 * Accepts any StatusVariant and optionally overrides the display label.
 */
export function StatusBadge({ status, label, className }: StatusBadgeProps) {
  const config = STATUS_CONFIG[status];

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2.5 py-1",
        "rounded-full text-xs font-medium",
        config.bg,
        config.text,
        className
      )}
    >
      <span
        className={cn(
          "w-1.5 h-1.5 rounded-full shrink-0",
          config.dotColor,
          status === "active" && "animate-pulse-glow"
        )}
        aria-hidden="true"
      />
      {label ?? config.label}
    </span>
  );
}
