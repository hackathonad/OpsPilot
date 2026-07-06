"use client";

import { useState } from "react";
import { Search, Bell, ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";

interface TopNavbarProps {
  pageTitle?: string;
}

export function TopNavbar({ pageTitle }: TopNavbarProps) {
  const [hasNotifications] = useState(true);

  return (
    <header
      style={{ height: "var(--topbar-height)" }}
      className={cn(
        "fixed top-0 right-0 left-0 z-30 flex items-center justify-between",
        "px-6 border-b border-[hsl(var(--border-subtle))]",
        "bg-[hsl(var(--bg-base)/0.8)] backdrop-blur-xl"
      )}
    >
      {/* ---- Left: page title (pushed right of sidebar via padding on parent) ---- */}
      <div className="flex items-center gap-4">
        {pageTitle && (
          <h1 className="text-sm font-semibold text-[hsl(var(--text-secondary))] hidden md:block">
            {pageTitle}
          </h1>
        )}
      </div>

      {/* ---- Center: Search ---- */}
      <div className="flex-1 max-w-md mx-6">
        <label htmlFor="global-search" className="sr-only">
          Search across OpsPilot
        </label>
        <div className="relative">
          <Search
            className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[hsl(var(--text-muted))]"
            strokeWidth={2}
          />
          <input
            id="global-search"
            type="search"
            placeholder="Search anything..."
            className={cn(
              "w-full pl-9 pr-4 py-2 rounded-[var(--radius-md)]",
              "bg-[hsl(var(--bg-elevated))] border border-[hsl(var(--border-subtle))]",
              "text-sm text-[hsl(var(--text-primary))] placeholder:text-[hsl(var(--text-muted))]",
              "focus:outline-none focus:border-[hsl(var(--color-primary)/0.5)]",
              "focus:ring-1 focus:ring-[hsl(var(--color-primary)/0.3)]",
              "transition-all duration-[var(--transition-base)]"
            )}
          />
          <kbd
            className={cn(
              "absolute right-3 top-1/2 -translate-y-1/2",
              "hidden sm:flex items-center gap-0.5",
              "px-1.5 py-0.5 rounded text-[10px] font-medium",
              "bg-[hsl(var(--bg-surface))] border border-[hsl(var(--border-default))]",
              "text-[hsl(var(--text-muted))]"
            )}
          >
            ⌘K
          </kbd>
        </div>
      </div>

      {/* ---- Right: Actions ---- */}
      <div className="flex items-center gap-2">
        {/* AI Status Indicator */}
        <div
          className={cn(
            "hidden sm:flex items-center gap-2 px-3 py-1.5",
            "rounded-full border border-[hsl(var(--color-success)/0.3)]",
            "bg-[hsl(var(--color-success)/0.08)]",
            "text-xs font-medium text-[hsl(var(--color-success))]"
          )}
          title="AI agents are online"
        >
          <span
            className="w-1.5 h-1.5 rounded-full bg-[hsl(var(--color-success))] animate-pulse-glow"
            aria-hidden="true"
          />
          AI Online
        </div>

        {/* Notification Bell */}
        <button
          id="notifications-btn"
          aria-label="View notifications"
          className={cn(
            "relative flex items-center justify-center w-9 h-9 rounded-[var(--radius-md)]",
            "text-[hsl(var(--text-secondary))]",
            "hover:bg-[hsl(var(--bg-hover))] hover:text-[hsl(var(--text-primary))]",
            "transition-all duration-[var(--transition-base)]",
            "border border-transparent"
          )}
        >
          <Bell className="w-[18px] h-[18px]" strokeWidth={2} />
          {hasNotifications && (
            <span
              className={cn(
                "absolute top-1.5 right-1.5 w-2 h-2 rounded-full",
                "bg-[hsl(var(--color-danger))]",
                "ring-2 ring-[hsl(var(--bg-base))]"
              )}
              aria-label="You have notifications"
            />
          )}
        </button>

        {/* User Avatar & Name */}
        <button
          id="user-menu-btn"
          aria-label="Open user menu"
          className={cn(
            "flex items-center gap-2 pl-1 pr-2 py-1 rounded-[var(--radius-md)]",
            "hover:bg-[hsl(var(--bg-hover))]",
            "transition-all duration-[var(--transition-base)]",
            "border border-transparent"
          )}
        >
          {/* Avatar */}
          <div
            className={cn(
              "w-8 h-8 rounded-full shrink-0",
              "bg-gradient-to-br from-[hsl(var(--color-primary))] to-[hsl(var(--color-accent))]",
              "flex items-center justify-center text-xs font-bold text-white"
            )}
            aria-hidden="true"
          >
            A
          </div>
          <div className="hidden md:flex flex-col items-start">
            <span className="text-xs font-semibold text-[hsl(var(--text-primary))] leading-tight">
              Admin User
            </span>
            <span className="text-[10px] text-[hsl(var(--text-muted))] leading-tight">
              admin@opspilot.ai
            </span>
          </div>
          <ChevronDown
            className="hidden md:block w-3.5 h-3.5 text-[hsl(var(--text-muted))]"
            strokeWidth={2}
          />
        </button>
      </div>
    </header>
  );
}
