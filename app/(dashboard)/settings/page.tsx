import type { Metadata } from "next";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState } from "@/components/common/EmptyState";
import { Settings } from "lucide-react";

export const metadata: Metadata = {
  title: "Settings",
  description: "Configure your OpsPilot AI platform — integrations, team, billing, and more.",
};

export default function SettingsPage() {
  return (
    <>
      <PageHeader
        title="Settings"
        description="Configure platform integrations, manage your team, set up notification preferences, and control billing."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "Settings" }]}
      />
      <EmptyState
        icon={<Settings className="w-6 h-6 text-[hsl(var(--color-primary))]" strokeWidth={1.5} />}
        title="Settings not yet configured"
        description="Settings sections will be added progressively — starting with integrations, then team management and billing."
      />
    </>
  );
}
