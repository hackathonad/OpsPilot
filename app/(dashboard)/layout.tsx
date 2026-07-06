"use client";

import { useState } from "react";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopNavbar } from "@/components/layout/TopNavbar";
import { useMediaQuery } from "@/hooks/useMediaQuery";
import { cn } from "@/lib/utils";

interface DashboardLayoutProps {
  children: React.ReactNode;
}

export default function DashboardLayout({ children }: DashboardLayoutProps) {
  const isMobile = useMediaQuery("(max-width: 768px)");
  const [isCollapsed, setIsCollapsed] = useState(false);

  const sidebarCollapsed = isMobile || isCollapsed;

  return (
    <div className="ops-layout">
      <Sidebar
        isCollapsed={sidebarCollapsed}
        onToggle={() => setIsCollapsed((prev) => !prev)}
      />
      <main
        className={cn("ops-main", sidebarCollapsed && "sidebar-collapsed")}
      >
        <TopNavbar />
        <div className="ops-content animate-fade-in">{children}</div>
      </main>
    </div>
  );
}
