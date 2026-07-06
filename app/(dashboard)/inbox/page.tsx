import type { Metadata } from "next";
import { PageHeader } from "@/components/common/PageHeader";
import { EmptyState } from "@/components/common/EmptyState";
import { MessageSquare } from "lucide-react";

export const metadata: Metadata = {
  title: "Customer Inbox",
  description: "AI-assisted customer inbox — manage and respond to all customer messages.",
};

export default function InboxPage() {
  return (
    <>
      <PageHeader
        title="Customer Inbox"
        description="AI-assisted inbox for managing all customer communications. Triage, respond, and resolve tickets with AI support."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "Customer Inbox" }]}
      />
      <EmptyState
        icon={<MessageSquare className="w-6 h-6 text-[hsl(var(--color-primary))]" strokeWidth={1.5} />}
        title="No messages yet"
        description="Customer messages will appear here once the customer service integration is connected."
      />
    </>
  );
}
