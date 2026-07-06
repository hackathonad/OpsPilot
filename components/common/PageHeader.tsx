import { cn } from "@/lib/utils";
import type { BreadcrumbItem } from "@/types";
import Link from "next/link";
import { ChevronRight } from "lucide-react";

interface PageHeaderProps {
  title: string;
  description?: string;
  breadcrumbs?: BreadcrumbItem[];
  actions?: React.ReactNode;
  className?: string;
}

/**
 * PageHeader
 *
 * Top-level heading block used on every dashboard page.
 * Includes optional breadcrumb trail and an action slot for buttons.
 */
export function PageHeader({
  title,
  description,
  breadcrumbs,
  actions,
  className,
}: PageHeaderProps) {
  return (
    <div className={cn("mb-8", className)}>
      {/* Breadcrumbs */}
      {breadcrumbs && breadcrumbs.length > 0 && (
        <nav aria-label="Breadcrumb" className="mb-2">
          <ol className="flex items-center gap-1 text-xs text-[hsl(var(--text-muted))]">
            {breadcrumbs.map((crumb, index) => (
              <li key={index} className="flex items-center gap-1">
                {index > 0 && (
                  <ChevronRight className="w-3 h-3 shrink-0" strokeWidth={2} />
                )}
                {crumb.href ? (
                  <Link
                    href={crumb.href}
                    className="hover:text-[hsl(var(--text-secondary))] transition-colors"
                  >
                    {crumb.label}
                  </Link>
                ) : (
                  <span className="text-[hsl(var(--text-secondary))]">
                    {crumb.label}
                  </span>
                )}
              </li>
            ))}
          </ol>
        </nav>
      )}

      {/* Title + Actions row */}
      <div className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[hsl(var(--text-primary))]">
            {title}
          </h1>
          {description && (
            <p className="mt-1 text-sm text-[hsl(var(--text-secondary))] max-w-2xl">
              {description}
            </p>
          )}
        </div>
        {actions && (
          <div className="flex items-center gap-2 shrink-0">{actions}</div>
        )}
      </div>

      {/* Divider */}
      <div className="mt-6 h-px bg-gradient-to-r from-[hsl(var(--border-default))] via-[hsl(var(--border-subtle))] to-transparent" />
    </div>
  );
}
