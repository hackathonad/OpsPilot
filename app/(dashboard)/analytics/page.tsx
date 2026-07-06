import type { Metadata } from "next";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState } from "@/components/common/EmptyState";
import { BarChart3 } from "lucide-react";

export const metadata: Metadata = {
  title: "Analytics",
  description: "Business intelligence and AI-powered insights for your operations.",
};

export default function AnalyticsPage() {
  return (
    <>
      <PageHeader
        title="Analytics"
        description="Business intelligence dashboards, trend analysis, and AI-generated insights across all operational areas."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "Analytics" }]}
      />
      <EmptyState
        icon={<BarChart3 className="w-6 h-6 text-[hsl(var(--color-primary))]" strokeWidth={1.5} />}
        title="Analytics not configured"
        description="Connect the analytics service to visualize revenue trends, customer metrics, inventory KPIs, and AI performance."
      />
    </>
  );
}
