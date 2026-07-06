"use client";

import { cn } from "@/lib/utils";
import { AlertTriangle, X } from "lucide-react";

interface ConfirmationDialogProps {
  isOpen: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: "danger" | "warning" | "default";
  onConfirm: () => void;
  onCancel: () => void;
}

/**
 * ConfirmationDialog
 *
 * Modal dialog for destructive or important confirmations.
 * Built without a dependency on @radix-ui/react-dialog to
 * keep the component self-contained. Wire up Radix or headlessui
 * in a future pass if needed.
 */
export function ConfirmationDialog({
  isOpen,
  title,
  description,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  variant = "default",
  onConfirm,
  onCancel,
}: ConfirmationDialogProps) {
  if (!isOpen) return null;

  const variantConfig = {
    danger: {
      iconColor: "text-[hsl(var(--color-danger))]",
      iconBg: "bg-[hsl(var(--color-danger)/0.12)]",
      confirmClass:
        "bg-[hsl(var(--color-danger))] hover:bg-[hsl(var(--color-danger)/0.85)] text-white",
    },
    warning: {
      iconColor: "text-[hsl(var(--color-warning))]",
      iconBg: "bg-[hsl(var(--color-warning)/0.12)]",
      confirmClass:
        "bg-[hsl(var(--color-warning))] hover:bg-[hsl(var(--color-warning)/0.85)] text-white",
    },
    default: {
      iconColor: "text-[hsl(var(--color-primary))]",
      iconBg: "bg-[hsl(var(--color-primary)/0.12)]",
      confirmClass:
        "bg-[hsl(var(--color-primary))] hover:bg-[hsl(var(--color-primary)/0.85)] text-white",
    },
  };

  const config = variantConfig[variant];

  return (
    /* Backdrop */
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="confirm-dialog-title"
      aria-describedby="confirm-dialog-desc"
    >
      {/* Overlay */}
      <div
        className="absolute inset-0 bg-black/60 backdrop-blur-sm"
        onClick={onCancel}
        aria-hidden="true"
      />

      {/* Panel */}
      <div
        className={cn(
          "relative z-10 w-full max-w-md",
          "glass-elevated rounded-[var(--radius-xl)] p-6",
          "shadow-[var(--shadow-lg)]",
          "animate-fade-in"
        )}
      >
        {/* Close button */}
        <button
          onClick={onCancel}
          aria-label="Close dialog"
          className={cn(
            "absolute top-4 right-4 w-7 h-7 flex items-center justify-center",
            "rounded-[var(--radius-sm)] text-[hsl(var(--text-muted))]",
            "hover:bg-[hsl(var(--bg-hover))] hover:text-[hsl(var(--text-primary))]",
            "transition-colors duration-[var(--transition-fast)]"
          )}
        >
          <X className="w-4 h-4" strokeWidth={2} />
        </button>

        {/* Icon */}
        <div
          className={cn(
            "w-11 h-11 flex items-center justify-center rounded-[var(--radius-md)] mb-4",
            config.iconBg
          )}
        >
          <AlertTriangle
            className={cn("w-5 h-5", config.iconColor)}
            strokeWidth={2}
          />
        </div>

        {/* Content */}
        <h2
          id="confirm-dialog-title"
          className="text-base font-semibold text-[hsl(var(--text-primary))] mb-2"
        >
          {title}
        </h2>
        <p
          id="confirm-dialog-desc"
          className="text-sm text-[hsl(var(--text-secondary))] mb-6 leading-relaxed"
        >
          {description}
        </p>

        {/* Actions */}
        <div className="flex items-center justify-end gap-3">
          <button
            onClick={onCancel}
            className={cn(
              "px-4 py-2 rounded-[var(--radius-md)] text-sm font-medium",
              "bg-[hsl(var(--bg-elevated))] text-[hsl(var(--text-secondary))]",
              "border border-[hsl(var(--border-default))]",
              "hover:bg-[hsl(var(--bg-hover))] hover:text-[hsl(var(--text-primary))]",
              "transition-all duration-[var(--transition-base)]"
            )}
          >
            {cancelLabel}
          </button>
          <button
            onClick={onConfirm}
            className={cn(
              "px-4 py-2 rounded-[var(--radius-md)] text-sm font-medium",
              "transition-all duration-[var(--transition-base)]",
              "shadow-[var(--shadow-sm)]",
              config.confirmClass
            )}
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
