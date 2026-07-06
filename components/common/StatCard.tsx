import { cn } from "@/lib/utils";
import { TrendingUp, TrendingDown, Minus } from "lucide-react";
import type { StatCardData } from "@/types";

interface StatCardProps extends Omit<StatCardData, 'icon'> {
  icon?: React.ReactNode;
  className?: string;
  isLoading?: boolean;
}

/**
 * StatCard
 *
 * Displays a single KPI metric with optional trend indicator.
 * Ready to receive real data from the analytics service.
 */
export function StatCard({
  title,
  value,
  description,
  icon,
  trend,
  className,
  isLoading = false,
}: StatCardProps) {
  const trendConfig = {
    up: {
      icon: TrendingUp,
      color: "text-[hsl(var(--color-success))]",
      bg: "bg-[hsl(var(--color-success)/0.1)]",
    },
    down: {
      icon: TrendingDown,
      color: "text-[hsl(var(--color-danger))]",
      bg: "bg-[hsl(var(--color-danger)/0.1)]",
    },
    neutral: {
      icon: Minus,
      color: "text-[hsl(var(--text-muted))]",
      bg: "bg-[hsl(var(--bg-elevated))]",
    },
  };

  if (isLoading) {
    return (
      <div
        className={cn(
          "p-5 rounded-[var(--radius-lg)] glass border border-[hsl(var(--border-subtle))]",
          className
        )}
      >
        <div className="skeleton h-3 w-24 mb-4 rounded" />
        <div className="skeleton h-8 w-16 mb-2 rounded" />
        <div className="skeleton h-3 w-32 rounded" />
      </div>
    );
  }

  const TrendIcon = trend ? trendConfig[trend.direction].icon : null;

  return (
    <div
      className={cn(
        "group p-5 rounded-[var(--radius-lg)]",
        "glass border border-[hsl(var(--border-subtle))]",
        "hover:border-[hsl(var(--border-default))]",
        "hover:shadow-[var(--shadow-md)]",
        "transition-all duration-[var(--transition-base)]",
        className
      )}
    >
      {/* Header row */}
      <div className="flex items-start justify-between mb-3">
        <p className="text-xs font-medium uppercase tracking-wider text-[hsl(var(--text-muted))]">
          {title}
        </p>
        {icon && (
          <div
            className={cn(
              "flex items-center justify-center w-8 h-8 rounded-[var(--radius-sm)]",
              "bg-[hsl(var(--color-primary)/0.1)] text-[hsl(var(--color-primary))]",
              "group-hover:bg-[hsl(var(--color-primary)/0.15)]",
              "transition-colors duration-[var(--transition-base)]"
            )}
          >
            {icon}
          </div>
        )}
      </div>

      {/* Value */}
      <p className="text-2xl font-bold text-[hsl(var(--text-primary))] tracking-tight">
        {value}
      </p>

      {/* Description + Trend */}
      <div className="mt-2 flex items-center gap-2">
        {trend && TrendIcon && (
          <div
            className={cn(
              "flex items-center gap-1 px-1.5 py-0.5 rounded",
              trendConfig[trend.direction].bg
            )}
          >
            <TrendIcon
              className={cn("w-3 h-3", trendConfig[trend.direction].color)}
              strokeWidth={2.5}
            />
            <span
              className={cn(
                "text-xs font-semibold",
                trendConfig[trend.direction].color
              )}
            >
              {Math.abs(trend.value)}%
            </span>
          </div>
        )}
        {description && (
          <p className="text-xs text-[hsl(var(--text-muted))]">{description}</p>
        )}
      </div>
    </div>
  );
}
