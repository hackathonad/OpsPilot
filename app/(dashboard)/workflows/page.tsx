"use client";

import { useEffect, useState, useCallback } from "react";
import {
  GitBranch, RefreshCw, Play, Loader2, CheckCircle2,
  XCircle, ChevronRight, Clock, Zap, Mail, User,
  AlertTriangle, Package, ShieldCheck, ArrowRight, Server, Eye
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { workflowService, type WorkflowRunRecord, type WorkflowAgentExecution } from "@/services/workflowService";
import { cn } from "@/lib/utils";

// ── Constants & Helpers ──────────────────────────────────────────────────────

const STATUS_BADGES = {
  running: "text-blue-400 bg-blue-400/10 border-blue-400/20",
  completed: "text-emerald-400 bg-emerald-400/10 border-emerald-400/20",
  failed: "text-rose-400 bg-rose-400/10 border-rose-400/20",
};

const SAMPLE_TEMPLATES = [
  {
    label: "Bulk Order (WK-100)",
    sender_name: "Ravi Patel",
    sender_email: "ravi.patel@techsolutions.in",
    subject: "Bulk order for keyboards",
    body: "Hi, we are looking to place a bulk order for 50 wireless keyboards (WK-100) for our office expansion. Can we reserve them?",
  },
  {
    label: "Low Stock Alert (OC-300)",
    sender_name: "Priya Sharma",
    sender_email: "priya@startup.io",
    subject: "URGENT - Office chairs stock query",
    body: "We have an urgent need for 10 ergonomic office chairs (OC-300). Please let us know if we can reserve them for delivery this week.",
  },
  {
    label: "Out of Stock (WK-101)",
    sender_name: "Anil Mehta",
    sender_email: "procurement@largeorg.com",
    subject: "Need Compact Keyboards ASAP",
    body: "Hello, could you let us know if you can fulfill a request for 15 Wireless Keyboards (Compact) (WK-101)?",
  },
];

export default function WorkflowsPage() {
  const [runs, setRuns] = useState<WorkflowRunRecord[]>([]);
  const [selectedRun, setSelectedRun] = useState<WorkflowRunRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [runDetailsLoading, setRunDetailsLoading] = useState(false);

  // Simulator Form State
  const [showSimulator, setShowSimulator] = useState(false);
  const [emailBody, setEmailBody] = useState(SAMPLE_TEMPLATES[0].body);
  const [senderName, setSenderName] = useState(SAMPLE_TEMPLATES[0].sender_name);
  const [senderEmail, setSenderEmail] = useState(SAMPLE_TEMPLATES[0].sender_email);
  const [subject, setSubject] = useState(SAMPLE_TEMPLATES[0].subject);
  const [runningWorkflow, setRunningWorkflow] = useState(false);
  const [simError, setSimError] = useState<string | null>(null);

  // Load All Runs
  const fetchWorkflowRuns = useCallback(async (selectFirst = false) => {
    try {
      setLoading(true);
      const data = await workflowService.getWorkflowRuns();
      setRuns(data);
      if (data.length > 0) {
        if (selectFirst || !selectedRun) {
          setSelectedRun(data[0]);
        } else {
          // Keep current selected updated
          const updated = data.find((r) => r.id === selectedRun.id);
          if (updated) setSelectedRun(updated);
        }
      }
    } catch (e) {
      console.error("Failed to load workflow runs", e);
    } finally {
      setLoading(false);
    }
  }, [selectedRun]);

  useEffect(() => {
    fetchWorkflowRuns(true);
  }, []);

  // Poll for updates if a run is running
  useEffect(() => {
    if (selectedRun?.status === "running") {
      const interval = setInterval(async () => {
        try {
          const updated = await workflowService.getWorkflowRun(selectedRun.id);
          setSelectedRun(updated);
          // Also update in list
          setRuns((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
          if (updated.status !== "running") {
            clearInterval(interval);
          }
        } catch (e) {
          console.error(e);
        }
      }, 2000);
      return () => clearInterval(interval);
    }
  }, [selectedRun]);

  const handleSelectRun = async (run: WorkflowRunRecord) => {
    setRunDetailsLoading(true);
    try {
      const details = await workflowService.getWorkflowRun(run.id);
      setSelectedRun(details);
    } catch (e) {
      console.error(e);
    } finally {
      setRunDetailsLoading(false);
    }
  };

  const loadTemplate = (tpl: typeof SAMPLE_TEMPLATES[0]) => {
    setEmailBody(tpl.body);
    setSenderName(tpl.sender_name);
    setSenderEmail(tpl.sender_email);
    setSubject(tpl.subject);
    setSimError(null);
  };

  const handleTriggerWorkflow = async () => {
    if (!emailBody.trim()) return;
    setRunningWorkflow(true);
    setSimError(null);
    try {
      const res = await workflowService.runWorkflow({
        body: emailBody,
        sender_name: senderName,
        sender_email: senderEmail,
        subject: subject,
      });

      if (res.status === "success" || res.workflow_log_id) {
        setShowSimulator(false);
        // Refresh and select the newly created workflow
        await fetchWorkflowRuns();
        const details = await workflowService.getWorkflowRun(res.workflow_log_id);
        setSelectedRun(details);
      } else {
        setSimError(res.error ?? "Failed to initiate workflow.");
      }
    } catch (e: any) {
      setSimError(e?.message ?? "Failed to connect to backend server.");
    } finally {
      setRunningWorkflow(false);
    }
  };

  // Helper stats
  const totalRuns = runs.length;
  const completedRuns = runs.filter((r) => r.status === "completed").length;
  const failedRuns = runs.filter((r) => r.status === "failed").length;
  const activeRuns = runs.filter((r) => r.status === "running").length;

  return (
    <>
      <PageHeader
        title="Workflow Monitor"
        description="Monitor automated multi-agent operational workflows, track email classification, inventory checks, and procurement pipelines in real time."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "Workflow Monitor" }]}
        actions={
          <div className="flex gap-2">
            <button
              onClick={() => setShowSimulator(!showSimulator)}
              className="flex items-center gap-2 px-4 h-9 rounded-lg text-sm font-medium bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white transition-all shadow-md shadow-indigo-500/10"
            >
              <Play className="w-3.5 h-3.5" />
              Simulate Email Workflow
            </button>
            <button
              onClick={() => fetchWorkflowRuns(false)}
              className="flex items-center justify-center w-9 h-9 rounded-lg border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all"
            >
              <RefreshCw className={cn("w-4 h-4", loading && "animate-spin")} />
            </button>
          </div>
        }
      />

      {/* Simulator Slide-Open Drawer */}
      {showSimulator && (
        <div className="mb-6 p-5 glass rounded-xl border border-indigo-500/25 bg-indigo-500/5 animate-in fade-in slide-in-from-top-3 duration-300">
          <div className="flex items-center justify-between mb-4 pb-2 border-b border-white/5">
            <h3 className="font-semibold text-foreground flex items-center gap-2">
              <Zap className="w-4 h-4 text-indigo-400" />
              Customer Email Intake Simulator
            </h3>
            <div className="flex gap-2">
              {SAMPLE_TEMPLATES.map((tpl) => (
                <button
                  key={tpl.label}
                  onClick={() => loadTemplate(tpl)}
                  className="text-xs px-2.5 py-1 rounded bg-white/5 border border-white/10 text-muted-foreground hover:text-foreground transition-all"
                >
                  {tpl.label}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
            <div>
              <label className="text-xs text-muted-foreground mb-1 block">Sender Name</label>
              <input
                value={senderName}
                onChange={(e) => setSenderName(e.target.value)}
                className="w-full h-9 px-3 rounded-lg text-sm bg-black/40 border border-white/10 text-foreground focus:outline-none focus:border-indigo-500 transition-all"
                placeholder="Sender Name"
              />
            </div>
            <div>
              <label className="text-xs text-muted-foreground mb-1 block">Sender Email</label>
              <input
                value={senderEmail}
                onChange={(e) => setSenderEmail(e.target.value)}
                className="w-full h-9 px-3 rounded-lg text-sm bg-black/40 border border-white/10 text-foreground focus:outline-none focus:border-indigo-500 transition-all"
                placeholder="sender@company.com"
              />
            </div>
            <div>
              <label className="text-xs text-muted-foreground mb-1 block">Subject</label>
              <input
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="w-full h-9 px-3 rounded-lg text-sm bg-black/40 border border-white/10 text-foreground focus:outline-none focus:border-indigo-500 transition-all"
                placeholder="Order request subject"
              />
            </div>
          </div>

          <div className="mb-4">
            <label className="text-xs text-muted-foreground mb-1 block">Email Body</label>
            <textarea
              value={emailBody}
              onChange={(e) => setEmailBody(e.target.value)}
              rows={4}
              className="w-full px-3 py-2 rounded-lg text-sm bg-black/40 border border-white/10 text-foreground placeholder:text-muted-foreground focus:outline-none focus:border-indigo-500 transition-all resize-none"
              placeholder="Paste email request body..."
            />
          </div>

          <div className="flex gap-2 justify-end">
            <button
              onClick={() => setShowSimulator(false)}
              className="px-4 h-9 rounded-lg text-sm font-medium border border-white/10 text-muted-foreground hover:text-foreground transition-all"
            >
              Cancel
            </button>
            <button
              onClick={handleTriggerWorkflow}
              disabled={runningWorkflow || !emailBody.trim()}
              className="flex items-center gap-2 px-5 h-9 rounded-lg text-sm font-medium bg-indigo-600 hover:bg-indigo-500 text-white transition-all disabled:opacity-50"
            >
              {runningWorkflow ? (
                <><Loader2 className="w-4 h-4 animate-spin" />Running Pipeline...</>
              ) : (
                <><Play className="w-3.5 h-3.5" />Trigger Pipeline</>
              )}
            </button>
          </div>

          {simError && (
            <p className="text-xs text-rose-400 mt-2 flex items-center gap-1.5">
              <AlertTriangle className="w-3.5 h-3.5" />
              {simError}
            </p>
          )}
        </div>
      )}

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
        <div className="glass rounded-xl p-4 border border-white/5 flex items-center justify-between">
          <div>
            <p className="text-xs text-muted-foreground">Total Pipelines Run</p>
            <p className="text-2xl font-bold mt-1 text-foreground">{totalRuns}</p>
          </div>
          <div className="p-2.5 rounded-lg bg-indigo-500/10 text-indigo-400">
            <GitBranch className="w-4 h-4" />
          </div>
        </div>
        <div className="glass rounded-xl p-4 border border-white/5 flex items-center justify-between">
          <div>
            <p className="text-xs text-muted-foreground">Active Running</p>
            <p className="text-2xl font-bold mt-1 text-blue-400">{activeRuns}</p>
          </div>
          <div className="p-2.5 rounded-lg bg-blue-500/10 text-blue-400">
            <RefreshCw className={cn("w-4 h-4", activeRuns > 0 && "animate-spin")} />
          </div>
        </div>
        <div className="glass rounded-xl p-4 border border-white/5 flex items-center justify-between">
          <div>
            <p className="text-xs text-muted-foreground">Completed Runs</p>
            <p className="text-2xl font-bold mt-1 text-emerald-400">{completedRuns}</p>
          </div>
          <div className="p-2.5 rounded-lg bg-emerald-500/10 text-emerald-400">
            <CheckCircle2 className="w-4 h-4" />
          </div>
        </div>
        <div className="glass rounded-xl p-4 border border-white/5 flex items-center justify-between">
          <div>
            <p className="text-xs text-muted-foreground">Pipeline Failures</p>
            <p className="text-2xl font-bold mt-1 text-rose-400">{failedRuns}</p>
          </div>
          <div className="p-2.5 rounded-lg bg-rose-500/10 text-rose-400">
            <XCircle className="w-4 h-4" />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Run History List */}
        <div className="lg:col-span-2 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-foreground tracking-wider uppercase flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-indigo-400" />
              Execution History
            </h2>
            <span className="text-xs px-2 py-0.5 rounded-full bg-white/5 border border-white/10 text-muted-foreground">
              {runs.length} runs
            </span>
          </div>

          {loading ? (
            <div className="space-y-2">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="skeleton h-20 rounded-xl" />
              ))}
            </div>
          ) : runs.length === 0 ? (
            <div className="text-center py-16 text-muted-foreground border border-white/5 glass rounded-xl">
              <GitBranch className="w-8 h-8 mx-auto mb-3 opacity-30 text-indigo-400" />
              <p className="font-medium text-foreground">No executions yet</p>
              <p className="text-xs text-muted-foreground/60 max-w-xs mx-auto mt-1">
                Trigger a workflow simulation above to test the autonomous multi-agent pipeline.
              </p>
            </div>
          ) : (
            <div className="space-y-2 max-h-[600px] overflow-y-auto pr-1">
              {runs.map((run) => {
                const isSelected = selectedRun?.id === run.id;
                return (
                  <div
                    key={run.id}
                    onClick={() => handleSelectRun(run)}
                    className={cn(
                      "p-3.5 rounded-xl border transition-all cursor-pointer flex flex-col gap-2.5",
                      isSelected
                        ? "bg-indigo-500/5 border-indigo-500/30 shadow-md shadow-indigo-500/5"
                        : "glass border-white/5 hover:border-white/10 hover:bg-white/2"
                    )}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <h4 className="font-medium text-sm text-foreground truncate">
                          {run.workflow_name}
                        </h4>
                        <p className="text-xs text-muted-foreground mt-0.5">
                          Run #{run.id} · Triggered by {run.trigger_type}
                        </p>
                      </div>
                      <span className={cn(
                        "text-[10px] px-2 py-0.5 rounded-full border uppercase tracking-wider font-semibold whitespace-nowrap",
                        STATUS_BADGES[run.status]
                      )}>
                        {run.status}
                      </span>
                    </div>

                    <div className="flex items-center justify-between text-xs text-muted-foreground/60">
                      <span>{new Date(run.started_at).toLocaleString()}</span>
                      {run.completed_at ? (
                        <span>
                          {Math.round((new Date(run.completed_at).getTime() - new Date(run.started_at).getTime()))} ms
                        </span>
                      ) : (
                        <span className="text-indigo-400 flex items-center gap-1">
                          <Loader2 className="w-3 h-3 animate-spin" /> In progress
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Selected Workflow Detail View */}
        <div className="lg:col-span-3">
          {runDetailsLoading ? (
            <div className="glass border border-white/5 rounded-xl p-6 h-[400px] flex flex-col items-center justify-center">
              <Loader2 className="w-8 h-8 animate-spin text-indigo-400 mb-2" />
              <p className="text-sm text-muted-foreground">Loading pipeline details...</p>
            </div>
          ) : selectedRun ? (
            <div className="glass border border-white/5 rounded-xl p-5 space-y-5 animate-in fade-in duration-200">
              {/* Header Details */}
              <div className="pb-4 border-b border-white/5 flex items-start justify-between flex-wrap gap-3">
                <div>
                  <h3 className="text-base font-bold text-foreground">{selectedRun.workflow_name}</h3>
                  <div className="flex items-center gap-3 mt-1.5 flex-wrap text-xs text-muted-foreground">
                    <span className="flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5 text-indigo-400" />
                      Started: {new Date(selectedRun.started_at).toLocaleTimeString()}
                    </span>
                    {selectedRun.completed_at && (
                      <span className="flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5 text-emerald-400" />
                        Completed: {new Date(selectedRun.completed_at).toLocaleTimeString()}
                      </span>
                    )}
                    <span className="flex items-center gap-1.5">
                      <Server className="w-3.5 h-3.5 text-indigo-400" />
                      Run ID: #{selectedRun.id}
                    </span>
                  </div>
                </div>
                <span className={cn(
                  "text-xs px-2.5 py-0.5 rounded-full border font-semibold uppercase tracking-wider",
                  STATUS_BADGES[selectedRun.status]
                )}>
                  {selectedRun.status}
                </span>
              </div>

              {/* Execution Flow Timeline */}
              <div>
                <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-4 flex items-center gap-1.5">
                  <GitBranch className="w-3.5 h-3.5 text-indigo-400" />
                  Agent Execution Pipeline
                </h4>

                <div className="relative border-l border-white/10 pl-6 ml-3 space-y-6">
                  {(() => {
                    const CANONICAL_CHAIN = [
                      { type: "customer_intelligence", name: "Customer Intelligence Agent" },
                      { type: "inventory", name: "Inventory Intelligence Agent" },
                      { type: "procurement", name: "Procurement Agent" },
                      { type: "approval", name: "Approval Agent" },
                      { type: "supplier_communication", name: "Supplier Communication Agent" },
                      { type: "customer_response", name: "Customer Response Agent" },
                    ];

                    const steps = CANONICAL_CHAIN.map((stepInfo, idx) => {
                      const exec = selectedRun.agent_executions.find((e) => e.agent_type === stepInfo.type);
                      let status: "pending" | "running" | "completed" | "failed" | "skipped" = "pending";

                      if (exec) {
                        if (exec.status === "completed") {
                          status = exec.success ? "completed" : "failed";
                        } else if (exec.status === "failed") {
                          status = "failed";
                        } else {
                          status = "running";
                        }
                      } else {
                        // Find the maximum index of executed agents in the canonical chain
                        const latestExecutedIdx = selectedRun.agent_executions.reduce((max, e) => {
                          const cIdx = CANONICAL_CHAIN.findIndex((c) => c.type === e.agent_type);
                          return cIdx > max ? cIdx : max;
                        }, -1);

                        if (selectedRun.status === "completed") {
                          status = "skipped";
                        } else if (selectedRun.status === "failed") {
                          status = idx <= latestExecutedIdx ? "skipped" : "pending";
                        } else { // running
                          if (latestExecutedIdx === -1) {
                            status = idx === 0 ? "running" : "pending";
                          } else {
                            status = idx <= latestExecutedIdx ? "skipped" : (idx === latestExecutedIdx + 1 ? "running" : "pending");
                          }
                        }
                      }

                      return {
                        ...stepInfo,
                        exec,
                        status,
                      };
                    });

                    return steps.map((step, idx) => {
                      const exec = step.exec;
                      const out = exec?.output_data;
                      const status = step.status;

                      // Bullet styles
                      let bulletClass = "bg-slate-700 border-slate-900";
                      if (status === "completed") bulletClass = "bg-emerald-400 border-emerald-950";
                      else if (status === "failed") bulletClass = "bg-rose-400 border-rose-950";
                      else if (status === "running") bulletClass = "bg-blue-400 border-blue-950 animate-pulse";
                      else if (status === "skipped") bulletClass = "bg-slate-500/40 border-slate-900/60";

                      return (
                        <div key={step.type} className={cn("relative transition-all duration-300", status === "pending" && "opacity-45")}>
                          {/* Timeline bullet */}
                          <div className={cn(
                            "absolute -left-[31px] top-1.5 w-[11px] h-[11px] rounded-full border-2",
                            bulletClass
                          )} />

                          <div className={cn(
                            "p-4 rounded-xl border transition-all space-y-3",
                            status === "running" ? "border-blue-500/30 bg-blue-500/5 shadow-md shadow-blue-500/5" : "border-white/5 bg-white/2 hover:border-white/10"
                          )}>
                            {/* Agent Title & Duration */}
                            <div className="flex items-center justify-between flex-wrap gap-2">
                              <div className="flex items-center gap-2">
                                <h5 className="font-semibold text-sm text-foreground">{step.name}</h5>
                                <span className={cn(
                                  "text-[10px] px-2 py-0.5 rounded-full border font-medium capitalize",
                                  status === "completed" && "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
                                  status === "failed" && "text-rose-400 bg-rose-500/10 border-rose-500/20",
                                  status === "running" && "text-blue-400 bg-blue-500/10 border-blue-500/20",
                                  status === "skipped" && "text-slate-400 bg-slate-500/10 border-slate-500/20",
                                  status === "pending" && "text-slate-500 bg-white/5 border-white/5"
                                )}>
                                  {status}
                                </span>
                              </div>
                              <div className="text-xs text-muted-foreground/60 flex items-center gap-2 font-mono">
                                {exec?.execution_time_ms ? <span>{exec.execution_time_ms} ms</span> : null}
                                {exec && exec.tokens_used > 0 ? <span>{exec.tokens_used} tokens</span> : null}
                              </div>
                            </div>

                            {/* Details for Completed/Failed state */}
                            {exec && (
                              <>
                                {/* Custom Details for Customer Intelligence Agent */}
                                {step.type === "customer_intelligence" && out && (
                                  <div className="text-xs space-y-1.5 border-t border-white/5 pt-2">
                                    <div className="grid grid-cols-2 gap-2">
                                      <div>
                                        <span className="text-muted-foreground">Intent:</span>{" "}
                                        <span className="text-indigo-300 font-medium">{out.intent}</span>
                                      </div>
                                      <div>
                                        <span className="text-muted-foreground">Priority:</span>{" "}
                                        <span className={cn(
                                          "font-medium uppercase",
                                          out.priority === "urgent" || out.priority === "high" ? "text-rose-400" : "text-amber-400"
                                        )}>{out.priority}</span>
                                      </div>
                                    </div>
                                    <div>
                                      <span className="text-muted-foreground font-light block mb-1">Customer:</span>
                                      <div className="flex items-center gap-2 pl-2 border-l border-white/10 text-muted-foreground">
                                        <User className="w-3 h-3 text-indigo-400" />
                                        <span>{out.customer_name}</span>
                                        <span>({out.email})</span>
                                      </div>
                                    </div>
                                    {out.products && out.products.length > 0 && (
                                      <div>
                                        <span className="text-muted-foreground font-light block mb-1">Identified Products:</span>
                                        <div className="flex flex-wrap gap-1.5 pl-2">
                                          {out.products.map((p: string, i: number) => (
                                            <span key={i} className="px-2 py-0.5 rounded bg-indigo-500/10 text-indigo-300 border border-indigo-500/20 font-medium">
                                              {p} {out.quantities && out.quantities[i] ? `×${out.quantities[i]}` : ""}
                                            </span>
                                          ))}
                                        </div>
                                      </div>
                                    )}
                                  </div>
                                )}

                                {/* Custom Details for Inventory Agent */}
                                {step.type === "inventory" && out && (
                                  <div className="text-xs space-y-2 border-t border-white/5 pt-2">
                                    <div className="grid grid-cols-2 gap-2">
                                      <div>
                                        <span className="text-muted-foreground">Matched Item:</span>{" "}
                                        <span className="text-foreground font-medium">{out.product}</span>
                                      </div>
                                      <div>
                                        <span className="text-muted-foreground">Decision Status:</span>{" "}
                                        <span className={cn(
                                          "font-bold uppercase px-2 py-0.5 rounded-full border text-[10px]",
                                          out.status === "AVAILABLE" ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" :
                                          out.status === "LOW_STOCK" ? "text-amber-400 bg-amber-500/10 border-amber-500/20" :
                                          "text-rose-400 bg-rose-500/10 border-rose-500/20"
                                        )}>
                                          {out.status}
                                        </span>
                                      </div>
                                    </div>

                                    <div className="grid grid-cols-3 gap-2 border border-white/5 p-2 rounded-lg bg-black/20 text-center">
                                      <div>
                                        <p className="text-[10px] text-muted-foreground">Requested</p>
                                        <p className="font-bold text-foreground text-sm mt-0.5">{out.requested_quantity}</p>
                                      </div>
                                      <div>
                                        <p className="text-[10px] text-muted-foreground">Available</p>
                                        <p className="font-bold text-foreground text-sm mt-0.5">{out.available_quantity}</p>
                                      </div>
                                      <div>
                                        <p className="text-[10px] text-muted-foreground">Reserved</p>
                                        <p className={cn("font-bold text-sm mt-0.5", out.reserved_quantity > 0 ? "text-emerald-400" : "text-muted-foreground/60")}>
                                          {out.reserved_quantity}
                                        </p>
                                      </div>
                                    </div>

                                    <div className="flex items-center gap-1.5 text-muted-foreground">
                                      <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                                      <span>
                                        {out.requires_procurement 
                                          ? "Low stock detected. Procurement required." 
                                          : "Stock successfully locked and allocated."}
                                      </span>
                                    </div>
                                  </div>
                                )}

                                {/* Custom Details for Procurement Agent */}
                                {step.type === "procurement" && out && (
                                  <div className="text-xs space-y-2 border-t border-white/5 pt-2">
                                    <div className="flex items-center gap-1.5 text-amber-400 font-medium">
                                      <AlertTriangle className="w-3.5 h-3.5" />
                                      <span>Purchase Order Created</span>
                                    </div>
                                    <div className="pl-5 space-y-1.5 text-muted-foreground">
                                      <p>
                                        <span className="text-foreground font-medium">PO Number:</span>{" "}
                                        <span className="font-mono text-indigo-300">{out.po_number}</span>
                                      </p>
                                      <p>
                                        <span className="text-foreground font-medium">Supplier Selected:</span>{" "}
                                        <span>{out.supplier_name ?? "Selected primary dealer"}</span>
                                      </p>
                                      <p>
                                        <span className="text-foreground font-medium">Est. Cost:</span>{" "}
                                        <span className="text-foreground font-semibold">₹{(out.estimated_cost ?? 0).toLocaleString()}</span>
                                      </p>
                                    </div>
                                  </div>
                                )}

                                {/* Custom Details for Approval Agent */}
                                {step.type === "approval" && out && (
                                  <div className="text-xs space-y-2 border-t border-white/5 pt-2">
                                    <div className="flex items-center justify-between">
                                      <span className="text-muted-foreground">PO Decision:</span>
                                      <span className={cn(
                                        "font-bold uppercase px-2 py-0.5 rounded-full border text-[10px]",
                                        out.decision === "APPROVED" || out.decision === "approved" ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" :
                                        out.decision === "REJECTED" || out.decision === "rejected" ? "text-rose-400 bg-rose-500/10 border-rose-500/20" :
                                        "text-amber-400 bg-amber-500/10 border-amber-500/20"
                                      )}>
                                        {out.decision}
                                      </span>
                                    </div>
                                    <div className="pl-1 space-y-1 text-muted-foreground">
                                      <p className="leading-relaxed">
                                        <span className="text-foreground font-medium">Reason:</span> {out.reason}
                                      </p>
                                      {out.comments && (
                                        <p className="italic bg-white/5 p-2 rounded border border-white/5 mt-1">
                                          "{out.comments}"
                                        </p>
                                      )}
                                    </div>
                                  </div>
                                )}

                                {/* Custom Details for Supplier Communication Agent */}
                                {step.type === "supplier_communication" && out && (
                                  <div className="text-xs space-y-2 border-t border-white/5 pt-2">
                                    <div className="flex items-center justify-between">
                                      <span className="text-muted-foreground">Supplier Status:</span>
                                      <span className={cn(
                                        "font-medium px-2 py-0.5 rounded border text-[10px]",
                                        out.email_sent ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" : "text-amber-400 bg-amber-500/10 border-amber-500/20"
                                      )}>
                                        {out.email_sent ? "Email Sent" : "Pending / Delayed"}
                                      </span>
                                    </div>
                                    <div className="pl-1 space-y-1 text-muted-foreground">
                                      {out.supplier_email && (
                                        <p>
                                          <span className="text-foreground font-medium">To:</span> {out.supplier_email}
                                        </p>
                                      )}
                                      {out.delay_detected && (
                                        <div className="mt-2 p-2 rounded bg-rose-500/15 border border-rose-500/30 text-rose-300">
                                          <p className="font-semibold flex items-center gap-1">
                                            <AlertTriangle className="w-3.5 h-3.5" /> Delay Detected ({out.delay_days} days)
                                          </p>
                                          {out.alternative_supplier && (
                                            <p className="text-[10px] mt-1 text-muted-foreground">
                                              Alternative recommended: {out.alternative_supplier.name} (reliability {out.alternative_supplier.reliability_score})
                                            </p>
                                          )}
                                        </div>
                                      )}
                                    </div>
                                  </div>
                                )}

                                {/* Custom Details for Customer Response Agent */}
                                {step.type === "customer_response" && out && (
                                  <div className="text-xs space-y-3 border-t border-white/5 pt-2">
                                    <div className="flex items-center justify-between">
                                      <div className="flex items-center gap-1.5 text-indigo-400 font-medium">
                                        <Mail className="w-3.5 h-3.5" />
                                        <span>Customer Response Dispatched</span>
                                      </div>
                                      <span className={cn(
                                        "px-2 py-0.5 rounded-full text-[10px] font-medium border uppercase",
                                        out.status === "sent" || out.status === "simulated" 
                                          ? "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" 
                                          : "text-rose-400 bg-rose-500/10 border-rose-500/20"
                                      )}>
                                        {out.status}
                                      </span>
                                    </div>
                                    
                                    <div className="space-y-1.5 bg-black/25 border border-white/5 rounded-lg p-3">
                                      <div className="flex justify-between text-[11px] border-b border-white/5 pb-1.5 mb-1.5">
                                        <div>
                                          <span className="text-muted-foreground">To:</span>{" "}
                                          <span className="text-foreground font-medium">{out.customer_email}</span>
                                        </div>
                                        <div>
                                          <span className="text-muted-foreground">Situation:</span>{" "}
                                          <span className="text-foreground capitalize font-medium">{out.situation?.replace(/_/g, " ")}</span>
                                        </div>
                                      </div>
                                      
                                      <div className="text-[11px] font-semibold text-foreground mb-1">
                                        Subject: {out.subject}
                                      </div>
                                      
                                      <div className="text-[11px] text-muted-foreground leading-relaxed whitespace-pre-wrap font-mono p-2 bg-black/30 rounded border border-white/5 max-h-40 overflow-y-auto">
                                        {out.body}
                                      </div>
                                      
                                      <div className="flex items-center justify-between text-[10px] text-muted-foreground pt-1.5">
                                        <span>Provider: <span className="text-foreground font-medium uppercase">{out.provider}</span></span>
                                        <span>Latency: <span className="text-foreground font-medium">{out.response_time_ms}ms</span></span>
                                      </div>
                                    </div>
                                  </div>
                                )}
                              </>
                            )}

                          </div>
                        </div>
                      );
                    });
                  })()}
                </div>
              </div>

              {/* Event Logs Trace Table */}
              {selectedRun.logs && selectedRun.logs.length > 0 && (
                <div className="pt-4 border-t border-white/5">
                  <h4 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3 flex items-center gap-1.5">
                    <Server className="w-3.5 h-3.5 text-indigo-400" />
                    Workflow Raw Event Trace Logs
                  </h4>
                  <div className="bg-black/35 rounded-xl border border-white/5 p-3.5 font-mono text-[11px] leading-relaxed max-h-52 overflow-y-auto space-y-2">
                    {selectedRun.logs.map((log, idx) => (
                      <div key={idx} className="flex gap-2">
                        <span className="text-muted-foreground/40 font-light flex-shrink-0">
                          {new Date(log.timestamp).toLocaleTimeString()}
                        </span>
                        <span className="text-indigo-400/80 font-medium uppercase tracking-wider text-[10px] flex-shrink-0 min-w-28">
                          [{log.event}]
                        </span>
                        <span className="text-foreground/90">{log.message}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="glass border border-white/5 rounded-xl p-8 text-center h-[350px] flex flex-col items-center justify-center">
              <Eye className="w-8 h-8 text-muted-foreground/30 mb-2" />
              <p className="text-sm font-medium text-foreground">No Run Selected</p>
              <p className="text-xs text-muted-foreground/60 max-w-xs mt-1">
                Select a workflow run from the history list to inspect its execution timeline.
              </p>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
