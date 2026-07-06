import { cn } from "@/lib/utils";

interface LoadingCardProps {
  rows?: number;
  className?: string;
  showHeader?: boolean;
}

/**
 * LoadingCard
 *
 * Generic skeleton loading card for any content block.
 * Used while async data is being fetched.
 */
export function LoadingCard({
  rows = 3,
  className,
  showHeader = true,
}: LoadingCardProps) {
  return (
    <div
      className={cn(
        "p-5 rounded-[var(--radius-lg)]",
        "glass border border-[hsl(var(--border-subtle))]",
        className
      )}
      aria-busy="true"
      aria-label="Loading content"
    >
      {showHeader && (
        <>
          <div className="skeleton h-4 w-32 rounded mb-1" />
          <div className="skeleton h-3 w-48 rounded mb-6" />
        </>
      )}
      <div className="space-y-3">
        {Array.from({ length: rows }).map((_, i) => (
          <div key={i} className="flex items-center gap-3">
            <div
              className="skeleton rounded shrink-0"
              style={{
                width: "32px",
                height: "32px",
                borderRadius: "var(--radius-sm)",
              }}
            />
            <div className="flex-1 space-y-1.5">
              <div
                className="skeleton h-3 rounded"
                style={{ width: `${75 - i * 10}%` }}
              />
              <div
                className="skeleton h-2.5 rounded"
                style={{ width: `${55 - i * 5}%` }}
              />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
