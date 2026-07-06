import { cn } from "@/lib/utils";
import type { TableColumn } from "@/types";

interface TableContainerProps<T extends Record<string, unknown>> {
  columns: TableColumn<T>[];
  data?: T[];
  isLoading?: boolean;
  emptyMessage?: string;
  className?: string;
}

/**
 * TableContainer
 *
 * Reusable table shell with column headers.
 * Data rendering is delegated to the consumer via the columns config.
 * Includes loading skeleton and empty state.
 */
export function TableContainer<T extends Record<string, unknown>>({
  columns,
  data,
  isLoading = false,
  emptyMessage = "No data available.",
  className,
}: TableContainerProps<T>) {
  return (
    <div
      className={cn(
        "rounded-[var(--radius-lg)] overflow-hidden",
        "glass border border-[hsl(var(--border-subtle))]",
        className
      )}
    >
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          {/* Head */}
          <thead>
            <tr className="border-b border-[hsl(var(--border-subtle))]">
              {columns.map((col) => (
                <th
                  key={String(col.key)}
                  scope="col"
                  className={cn(
                    "px-4 py-3 text-left text-xs font-medium uppercase tracking-wider",
                    "text-[hsl(var(--text-muted))]",
                    col.align === "center" && "text-center",
                    col.align === "right" && "text-right"
                  )}
                  style={{ width: col.width }}
                >
                  {col.label}
                </th>
              ))}
            </tr>
          </thead>

          {/* Body */}
          <tbody className="divide-y divide-[hsl(var(--border-subtle))]">
            {isLoading ? (
              Array.from({ length: 5 }).map((_, rowIdx) => (
                <tr key={rowIdx}>
                  {columns.map((col) => (
                    <td key={String(col.key)} className="px-4 py-3">
                      <div className="skeleton h-4 rounded w-3/4" />
                    </td>
                  ))}
                </tr>
              ))
            ) : !data || data.length === 0 ? (
              <tr>
                <td
                  colSpan={columns.length}
                  className="px-4 py-12 text-center text-[hsl(var(--text-muted))] text-sm"
                >
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              data.map((row, rowIdx) => (
                <tr
                  key={rowIdx}
                  className="hover:bg-[hsl(var(--bg-hover))] transition-colors duration-[var(--transition-fast)]"
                >
                  {columns.map((col) => (
                    <td
                      key={String(col.key)}
                      className={cn(
                        "px-4 py-3 text-[hsl(var(--text-primary))]",
                        col.align === "center" && "text-center",
                        col.align === "right" && "text-right"
                      )}
                    >
                      {String(row[col.key as keyof T] ?? "—")}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
