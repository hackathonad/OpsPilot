"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import {
  LayoutDashboard,
  MessageSquare,
  Package,
  ShoppingCart,
  Truck,
  BarChart3,
  GitBranch,
  Bot,
  Sparkles,
  History,
  Settings,
  ChevronLeft,
  ChevronRight,
  LogOut,
  User,
  Zap,
  Mail,
} from "lucide-react";
import { cn } from "@/lib/utils";

// ---- Navigation structure ----
const NAV_ITEMS = [
  {
    label: "Dashboard",
    href: "/",
    icon: LayoutDashboard,
  },
  {
    label: "Customer Inbox",
    href: "/inbox",
    icon: MessageSquare,
  },
  {
    label: "Customer Comms",
    href: "/communications",
    icon: Mail,
  },
  {
    label: "Inventory",
    href: "/inventory",
    icon: Package,
  },
  {
    label: "Procurement",
    href: "/procurement",
    icon: ShoppingCart,
  },
  {
    label: "Suppliers",
    href: "/suppliers",
    icon: Truck,
  },
  {
    label: "Analytics",
    href: "/analytics",
    icon: BarChart3,
  },
  {
    label: "AI Memory",
    href: "/memory",
    icon: History,
  },
  {
    label: "Executive Copilot",
    href: "/copilot",
    icon: Sparkles,
  },
  {
    label: "Workflow Monitor",
    href: "/workflows",
    icon: GitBranch,
  },
  {
    label: "AI Workforce",
    href: "/ai-workforce",
    icon: Bot,
  },
  {
    label: "Settings",
    href: "/settings",
    icon: Settings,
  },
] as const;

interface SidebarProps {
  isCollapsed: boolean;
  onToggle: () => void;
}

export function Sidebar({ isCollapsed, onToggle }: SidebarProps) {
  const pathname = usePathname();

  return (
    <aside
      style={{
        width: isCollapsed ? "var(--sidebar-collapsed-width)" : "var(--sidebar-width)",
      }}
      className={cn(
        "fixed left-0 top-0 h-screen z-40 flex flex-col",
        "border-r border-[hsl(var(--border-subtle))]",
        "bg-[hsl(var(--bg-surface)/0.95)] backdrop-blur-xl",
        "transition-[width] duration-300 ease-in-out overflow-hidden",
        "shadow-[var(--shadow-md)]"
      )}
    >
      {/* ---- Logo / Brand ---- */}
      <div
        className={cn(
          "flex items-center gap-3 px-4 h-16 shrink-0",
          "border-b border-[hsl(var(--border-subtle))]"
        )}
      >
        <div
          className={cn(
            "flex items-center justify-center w-9 h-9 rounded-xl shrink-0",
            "bg-gradient-to-br from-[hsl(var(--color-primary))] to-[hsl(var(--color-accent))]",
            "shadow-[var(--shadow-glow)]"
          )}
        >
          <Zap className="w-5 h-5 text-white" strokeWidth={2.5} />
        </div>

        {!isCollapsed && (
          <div className="animate-fade-in overflow-hidden">
            <p className="text-sm font-bold tracking-tight gradient-text whitespace-nowrap">
              OpsPilot AI
            </p>
            <p className="text-[10px] text-[hsl(var(--text-muted))] whitespace-nowrap">
              Operations Platform
            </p>
          </div>
        )}
      </div>

      {/* ---- Main Navigation ---- */}
      <nav className="flex-1 overflow-y-auto py-4 px-2 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive =
            item.href === "/"
              ? pathname === "/"
              : pathname.startsWith(item.href);

          return (
            <Link
              key={item.href}
              href={item.href}
              title={isCollapsed ? item.label : undefined}
              className={cn(
                "group flex items-center gap-3 px-3 py-2.5 rounded-[var(--radius-md)]",
                "text-sm font-medium transition-all duration-[var(--transition-base)]",
                "relative overflow-hidden",
                isActive
                  ? [
                      "bg-gradient-to-r from-[hsl(var(--color-primary)/0.2)] to-[hsl(var(--color-accent)/0.1)]",
                      "text-[hsl(var(--color-primary))]",
                      "border border-[hsl(var(--color-primary)/0.3)]",
                      "shadow-[0_0_12px_hsl(var(--color-primary)/0.15)]",
                    ]
                  : [
                      "text-[hsl(var(--text-secondary))]",
                      "hover:bg-[hsl(var(--bg-hover))]",
                      "hover:text-[hsl(var(--text-primary))]",
                      "border border-transparent",
                    ]
              )}
            >
              {/* Active indicator bar */}
              {isActive && (
                <span className="absolute left-0 top-1/2 -translate-y-1/2 w-0.5 h-5 rounded-full bg-[hsl(var(--color-primary))]" />
              )}

              <Icon
                className={cn(
                  "w-[18px] h-[18px] shrink-0 transition-colors",
                  isActive
                    ? "text-[hsl(var(--color-primary))]"
                    : "text-[hsl(var(--text-muted))] group-hover:text-[hsl(var(--text-secondary))]"
                )}
                strokeWidth={isActive ? 2.5 : 2}
              />

              {!isCollapsed && (
                <span className="whitespace-nowrap animate-fade-in">
                  {item.label}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      {/* ---- Bottom Section ---- */}
      <div className="shrink-0 border-t border-[hsl(var(--border-subtle))] p-2 space-y-1">
        {/* Profile */}
        <button
          className={cn(
            "w-full flex items-center gap-3 px-3 py-2.5 rounded-[var(--radius-md)]",
            "text-sm font-medium text-[hsl(var(--text-secondary))]",
            "hover:bg-[hsl(var(--bg-hover))] hover:text-[hsl(var(--text-primary))]",
            "transition-all duration-[var(--transition-base)]",
            "border border-transparent"
          )}
          title={isCollapsed ? "Profile" : undefined}
        >
          <div className="w-[18px] h-[18px] shrink-0 rounded-full bg-gradient-to-br from-[hsl(var(--color-primary))] to-[hsl(var(--color-accent))] flex items-center justify-center">
            <User className="w-3 h-3 text-white" strokeWidth={2.5} />
          </div>
          {!isCollapsed && (
            <span className="whitespace-nowrap animate-fade-in">Profile</span>
          )}
        </button>

        {/* Logout */}
        <button
          className={cn(
            "w-full flex items-center gap-3 px-3 py-2.5 rounded-[var(--radius-md)]",
            "text-sm font-medium text-[hsl(var(--text-muted))]",
            "hover:bg-[hsl(var(--color-danger)/0.1)] hover:text-[hsl(var(--color-danger))]",
            "transition-all duration-[var(--transition-base)]",
            "border border-transparent"
          )}
          title={isCollapsed ? "Logout" : undefined}
        >
          <LogOut className="w-[18px] h-[18px] shrink-0" strokeWidth={2} />
          {!isCollapsed && (
            <span className="whitespace-nowrap animate-fade-in">Logout</span>
          )}
        </button>

        {/* Collapse toggle */}
        <button
          onClick={onToggle}
          className={cn(
            "w-full flex items-center justify-center gap-2 mt-1 px-3 py-2",
            "rounded-[var(--radius-md)] text-xs text-[hsl(var(--text-muted))]",
            "hover:bg-[hsl(var(--bg-hover))] hover:text-[hsl(var(--text-secondary))]",
            "transition-all duration-[var(--transition-base)]",
            "border border-transparent"
          )}
        >
          {isCollapsed ? (
            <ChevronRight className="w-4 h-4" />
          ) : (
            <>
              <ChevronLeft className="w-4 h-4" />
              <span>Collapse</span>
            </>
          )}
        </button>
      </div>
    </aside>
  );
}
