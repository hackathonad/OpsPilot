import { cn } from "@/lib/utils";

interface SectionHeaderProps {
  title: string;
  description?: string;
  actions?: React.ReactNode;
  className?: string;
}

/**
 * SectionHeader
 *
 * Used inside a page to title a specific content section.
 * Lighter than PageHeader — no breadcrumbs or divider.
 */
export function SectionHeader({
  title,
  description,
  actions,
  className,
}: SectionHeaderProps) {
  return (
    <div className={cn("flex items-start justify-between gap-4 mb-4", className)}>
      <div>
        <h2 className="text-base font-semibold text-[hsl(var(--text-primary))]">
          {title}
        </h2>
        {description && (
          <p className="mt-0.5 text-sm text-[hsl(var(--text-muted))]">
            {description}
          </p>
        )}
      </div>
      {actions && (
        <div className="flex items-center gap-2 shrink-0">{actions}</div>
      )}
    </div>
  );
}
