import { cn } from "@/lib/utils";
import { Inbox } from "lucide-react";

interface EmptyStateProps {
  title?: string;
  description?: string;
  icon?: React.ReactNode;
  action?: React.ReactNode;
  className?: string;
}

/**
 * EmptyState
 *
 * Displayed when a list or section has no data to show.
 * Accepts a custom icon, title, description, and CTA action.
 */
export function EmptyState({
  title = "Nothing here yet",
  description = "Data will appear here once it has been added.",
  icon,
  action,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        "flex flex-col items-center justify-center py-20 px-6 text-center",
        "rounded-[var(--radius-lg)] glass border border-[hsl(var(--border-subtle))]",
        "border-dashed",
        className
      )}
    >
      {/* Icon */}
      <div
        className={cn(
          "flex items-center justify-center w-14 h-14 rounded-2xl mb-4",
          "bg-gradient-to-br from-[hsl(var(--color-primary)/0.15)] to-[hsl(var(--color-accent)/0.08)]",
          "border border-[hsl(var(--color-primary)/0.2)]"
        )}
      >
        {icon ?? (
          <Inbox
            className="w-6 h-6 text-[hsl(var(--color-primary))]"
            strokeWidth={1.5}
          />
        )}
      </div>

      <h3 className="text-sm font-semibold text-[hsl(var(--text-primary))] mb-1">
        {title}
      </h3>
      <p className="text-sm text-[hsl(var(--text-muted))] max-w-sm mb-6">
        {description}
      </p>

      {action && <div>{action}</div>}
    </div>
  );
}
