import { cn } from "@/lib/utils";

interface SkeletonProps {
  className?: string;
  style?: React.CSSProperties;
}

/**
 * Skeleton
 *
 * Individual shimmer skeleton line / block.
 * Compose multiple Skeleton elements to build loading UIs.
 */
export function Skeleton({ className, style }: SkeletonProps) {
  return <div className={cn("skeleton rounded", className)} style={style} aria-hidden="true" />;
}

// ---- Preset Skeleton Layouts ----

interface SkeletonLoaderProps {
  variant?: "card" | "list" | "table-row" | "text";
  count?: number;
  className?: string;
}

/**
 * SkeletonLoader
 *
 * Pre-built skeleton layout presets for common content patterns.
 */
export function SkeletonLoader({
  variant = "text",
  count = 3,
  className,
}: SkeletonLoaderProps) {
  const items = Array.from({ length: count });

  if (variant === "card") {
    return (
      <div className={cn("grid gap-4 sm:grid-cols-2 lg:grid-cols-4", className)}>
        {items.map((_, i) => (
          <div
            key={i}
            className="p-5 rounded-[var(--radius-lg)] glass border border-[hsl(var(--border-subtle))]"
          >
            <div className="flex justify-between mb-3">
              <Skeleton className="h-3 w-20" />
              <Skeleton className="h-7 w-7 rounded-[var(--radius-sm)]" />
            </div>
            <Skeleton className="h-7 w-16 mb-2" />
            <Skeleton className="h-3 w-28" />
          </div>
        ))}
      </div>
    );
  }

  if (variant === "list") {
    return (
      <div className={cn("space-y-3", className)}>
        {items.map((_, i) => (
          <div
            key={i}
            className="flex items-center gap-3 p-3 rounded-[var(--radius-md)] glass border border-[hsl(var(--border-subtle))]"
          >
            <Skeleton className="w-9 h-9 rounded-full shrink-0" />
            <div className="flex-1 space-y-1.5">
              <Skeleton className="h-3 w-1/3" />
              <Skeleton className="h-2.5 w-1/2" />
            </div>
            <Skeleton className="h-5 w-14 rounded-full" />
          </div>
        ))}
      </div>
    );
  }

  if (variant === "table-row") {
    return (
      <div className={cn("space-y-2", className)}>
        {items.map((_, i) => (
          <div key={i} className="flex items-center gap-4 px-4 py-3">
            <Skeleton className="h-3 flex-1" />
            <Skeleton className="h-3 flex-1" />
            <Skeleton className="h-3 w-20" />
            <Skeleton className="h-5 w-14 rounded-full" />
          </div>
        ))}
      </div>
    );
  }

  // default: text lines
  return (
    <div className={cn("space-y-2", className)}>
      {items.map((_, i) => (
        <Skeleton
          key={i}
          className="h-3"
          style={{ width: `${100 - i * 12}%` } as React.CSSProperties}
        />
      ))}
    </div>
  );
}
