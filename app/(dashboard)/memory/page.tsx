"use client";

import { useEffect, useMemo, useState } from "react";
import {
  Brain,
  RefreshCw,
  History,
  AlertTriangle,
  CheckCircle2,
  Sparkles,
  TrendingUp,
  ArrowRight,
  Lightbulb,
  Target,
  Database,
  Clock3,
  ShieldCheck,
} from "lucide-react";
import { PageHeader } from "@/components/common/PageHeader";
import { memoryService, type MemoryPatternItem, type MemoryLessonItem, type MemoryRecommendationItem } from "@/services/memoryService";
import { cn } from "@/lib/utils";

function StatCard({ title, value, sub, icon: Icon, accent }: {
  title: string;
  value: string | number;
  sub?: string;
  icon: React.ElementType;
  accent: string;
}) {
  return (
    <div className="glass rounded-2xl p-5 border border-white/5 shadow-[var(--shadow-md)]">
      <div className="flex items-start justify-between gap-3 mb-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-muted-foreground">{title}</p>
          <p className="text-3xl font-extrabold text-foreground mt-2">{value}</p>
        </div>
        <div className={cn("p-2.5 rounded-xl", accent)}>
          <Icon className="w-4 h-4" />
        </div>
      </div>
      {sub && <p className="text-xs text-muted-foreground/80 leading-relaxed">{sub}</p>}
    </div>
  );
}

function PatternCard({ pattern }: { pattern: MemoryPatternItem }) {
  return (
    <div className="rounded-2xl border border-white/5 bg-white/[0.03] p-4 hover:border-white/10 transition-all">
      <div className="flex items-start justify-between gap-3 mb-3">
        <div>
          <p className="text-sm font-semibold text-foreground">{pattern.workflow_name}</p>
          <p className="text-[11px] text-muted-foreground mt-1">{pattern.status} · {pattern.trigger_type}</p>
        </div>
        <span className="text-[10px] px-2 py-1 rounded-full border border-white/10 text-muted-foreground whitespace-nowrap">
          Similarity {(pattern.similarity_score * 100).toFixed(0)}%
        </span>
      </div>

      <div className="grid grid-cols-2 gap-2 text-xs">
        <div className="rounded-xl bg-white/[0.02] border border-white/5 p-2.5">
          <p className="text-muted-foreground">Executions</p>
          <p className="text-foreground font-semibold mt-1">{pattern.execution_count}</p>
        </div>
        <div className="rounded-xl bg-white/[0.02] border border-white/5 p-2.5">
          <p className="text-muted-foreground">Avg runtime</p>
          <p className="text-foreground font-semibold mt-1">{Math.round(pattern.average_execution_time_ms)}ms</p>
        </div>
        <div className="rounded-xl bg-white/[0.02] border border-white/5 p-2.5">
          <p className="text-muted-foreground">Failures</p>
          <p className="text-rose-400 font-semibold mt-1">{pattern.failed_executions}</p>
        </div>
        <div className="rounded-xl bg-white/[0.02] border border-white/5 p-2.5">
          <p className="text-muted-foreground">Successes</p>
          <p className="text-emerald-400 font-semibold mt-1">{pattern.successful_executions}</p>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-muted-foreground">
        <span className="px-2 py-1 rounded-full border border-white/10 bg-white/5">Auto approvals {pattern.approval_auto_count}</span>
        <span className="px-2 py-1 rounded-full border border-white/10 bg-white/5">Manual reviews {pattern.approval_manual_count}</span>
        <span className="px-2 py-1 rounded-full border border-white/10 bg-white/5">Low stock {pattern.inventory_shortage_count}</span>
        <span className="px-2 py-1 rounded-full border border-white/10 bg-white/5">Supplier delays {pattern.supplier_delay_count}</span>
      </div>
    </div>
  );
}

function LessonCard({ lesson }: { lesson: MemoryLessonItem }) {
  return (
    <div className="rounded-2xl border border-white/5 bg-white/[0.03] p-4">
      <div className="flex items-start gap-3">
        <div className="p-2 rounded-xl bg-amber-500/10 text-amber-400 shrink-0">
          <Lightbulb className="w-4 h-4" />
        </div>
        <div className="min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <h4 className="text-sm font-semibold text-foreground">{lesson.title}</h4>
            <span className="text-[10px] px-2 py-1 rounded-full border border-white/10 text-muted-foreground">{lesson.category}</span>
          </div>
          <p className="text-xs text-muted-foreground mt-2 leading-relaxed">{lesson.lesson}</p>
          <div className="flex items-center gap-3 mt-3 text-[11px] text-muted-foreground">
            <span>{lesson.evidence_count} evidence point(s)</span>
            <span>{Math.round(lesson.confidence * 100)}% confidence</span>
          </div>
        </div>
      </div>
    </div>
  );
}

function RecommendationCard({ rec }: { rec: MemoryRecommendationItem }) {
  const color = rec.priority === "high"
    ? "text-rose-400 border-rose-500/20 bg-rose-500/10"
    : rec.priority === "medium"
      ? "text-amber-400 border-amber-500/20 bg-amber-500/10"
      : "text-sky-400 border-sky-500/20 bg-sky-500/10";

  return (
    <div className="rounded-2xl border border-white/5 bg-white/[0.03] p-4 hover:border-white/10 transition-all">
      <div className="flex items-start gap-3">
        <div className={cn("p-2 rounded-xl shrink-0 border", color)}>
          <Target className="w-4 h-4" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-3 flex-wrap">
            <h4 className="text-sm font-semibold text-foreground">{rec.title}</h4>
            <span className="text-[10px] px-2 py-1 rounded-full border border-white/10 text-muted-foreground">{rec.priority} priority</span>
          </div>
          <p className="text-xs text-muted-foreground mt-2 leading-relaxed">{rec.recommendation}</p>
          <p className="text-[11px] text-muted-foreground/70 mt-2">{rec.rationale}</p>
          <div className="flex items-center gap-3 mt-3 text-[11px] text-muted-foreground">
            <span>{Math.round(rec.confidence * 100)}% confidence</span>
            <span className="truncate">Source: {rec.source_pattern}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function MemoryPage() {
  const [workflows, setWorkflows] = useState<MemoryPatternItem[]>([]);
  const [lessons, setLessons] = useState<MemoryLessonItem[]>([]);
  const [recommendations, setRecommendations] = useState<MemoryRecommendationItem[]>([]);
  const [confidenceImprovement, setConfidenceImprovement] = useState(0);
  const [retrainedAt, setRetrainedAt] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [retraining, setRetraining] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const frequentFailures = useMemo(
    () => workflows.filter((item) => item.failed_executions > 0).slice(0, 5),
    [workflows]
  );
  const frequentSuccesses = useMemo(
    () => workflows.filter((item) => item.successful_executions > 0 && item.status === "completed").slice(0, 5),
    [workflows]
  );

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [workflowRes, lessonRes, recRes] = await Promise.all([
        memoryService.getWorkflows(12),
        memoryService.getLessons(12),
        memoryService.getRecommendations(12),
      ]);
      setWorkflows(workflowRes.items);
      setLessons(lessonRes.items);
      setRecommendations(recRes.items);
      setConfidenceImprovement(recRes.confidence_improvement || workflowRes.confidence_improvement || 0);
      setRetrainedAt(workflowRes.retrained_at);
    } catch (err: any) {
      setError(err?.message || "Failed to load memory dashboard.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRetrain = async () => {
    setRetraining(true);
    setError(null);
    try {
      await memoryService.retrain({ range_days: 90, limit: 12, retrain: true });
      await loadData();
    } catch (err: any) {
      setError(err?.message || "Retrain failed.");
    } finally {
      setRetraining(false);
    }
  };

  const totalPatterns = workflows.length;
  const failedCount = workflows.reduce((sum, item) => sum + item.failed_executions, 0);
  const successCount = workflows.reduce((sum, item) => sum + item.successful_executions, 0);

  return (
    <>
      <PageHeader
        title="AI Memory"
        description="A learning dashboard that stores successful and failed workflow patterns and turns them into better future decisions."
        breadcrumbs={[{ label: "Dashboard", href: "/" }, { label: "AI Memory" }]}
        actions={
          <button
            onClick={handleRetrain}
            disabled={loading || retraining}
            className="flex items-center gap-2 px-3 h-9 rounded-lg text-sm border border-white/10 bg-white/5 text-muted-foreground hover:text-foreground hover:border-white/20 transition-all"
          >
            <RefreshCw className={cn("w-3.5 h-3.5", retraining && "animate-spin")} />
            {retraining ? "Retraining..." : "Retrain Memory"}
          </button>
        }
      />

      {error && (
        <div className="mb-6 p-4 rounded-xl border border-rose-500/30 bg-rose-500/10 text-rose-400 text-sm flex items-center gap-3">
          <AlertTriangle className="w-4 h-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4 mb-6">
        <StatCard title="Historical Patterns" value={totalPatterns} sub="Workflow logs converted into memory patterns" icon={History} accent="bg-indigo-500/15 text-indigo-400" />
        <StatCard title="Frequent Failures" value={failedCount} sub="Accumulated failed executions across the learning window" icon={AlertTriangle} accent="bg-rose-500/15 text-rose-400" />
        <StatCard title="Frequent Successes" value={successCount} sub="Successful executions captured as reusable patterns" icon={CheckCircle2} accent="bg-emerald-500/15 text-emerald-400" />
        <StatCard title="Confidence Improvement" value={`${(confidenceImprovement * 100).toFixed(1)}%`} sub={retrainedAt ? `Last retrained ${new Date(retrainedAt).toLocaleString()}` : "No retrain snapshot yet"} icon={TrendingUp} accent="bg-sky-500/15 text-sky-400" />
      </div>

      {loading ? (
        <div className="flex flex-col items-center justify-center py-24 gap-4">
          <RefreshCw className="w-8 h-8 text-[hsl(var(--color-primary))] animate-spin" />
          <p className="text-sm text-muted-foreground">Learning from workflow history and building memory patterns...</p>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            <section className="glass rounded-2xl border border-white/5 p-5 shadow-[var(--shadow-md)]">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <Brain className="w-4 h-4 text-indigo-400" />
                  <h3 className="font-semibold text-foreground text-sm">Historical Workflow Patterns</h3>
                </div>
                <span className="text-xs text-muted-foreground">Similarity-ranked</span>
              </div>
              <div className="space-y-3 max-h-[560px] overflow-y-auto pr-1">
                {workflows.length > 0 ? workflows.map((pattern) => <PatternCard key={pattern.workflow_log_id} pattern={pattern} />) : (
                  <div className="rounded-2xl border border-dashed border-white/10 p-5 text-sm text-muted-foreground">No historical patterns available yet.</div>
                )}
              </div>
            </section>

            <div className="space-y-6">
              <section className="glass rounded-2xl border border-white/5 p-5 shadow-[var(--shadow-md)]">
                <div className="flex items-center gap-2 mb-4">
                  <AlertTriangle className="w-4 h-4 text-rose-400" />
                  <h3 className="font-semibold text-foreground text-sm">Frequent Failures</h3>
                </div>
                <div className="space-y-3">
                  {frequentFailures.length > 0 ? frequentFailures.map((pattern) => <PatternCard key={`fail-${pattern.workflow_log_id}`} pattern={pattern} />) : (
                    <div className="rounded-2xl border border-dashed border-white/10 p-5 text-sm text-muted-foreground">No repeated failures found.</div>
                  )}
                </div>
              </section>

              <section className="glass rounded-2xl border border-white/5 p-5 shadow-[var(--shadow-md)]">
                <div className="flex items-center gap-2 mb-4">
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  <h3 className="font-semibold text-foreground text-sm">Frequent Successes</h3>
                </div>
                <div className="space-y-3">
                  {frequentSuccesses.length > 0 ? frequentSuccesses.map((pattern) => <PatternCard key={`success-${pattern.workflow_log_id}`} pattern={pattern} />) : (
                    <div className="rounded-2xl border border-dashed border-white/10 p-5 text-sm text-muted-foreground">No repeated successes found yet.</div>
                  )}
                </div>
              </section>
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            <section className="glass rounded-2xl border border-white/5 p-5 shadow-[var(--shadow-md)]">
              <div className="flex items-center gap-2 mb-4">
                <Sparkles className="w-4 h-4 text-amber-400" />
                <h3 className="font-semibold text-foreground text-sm">Learned Recommendations</h3>
              </div>
              <div className="space-y-3">
                {recommendations.length > 0 ? recommendations.map((rec) => <RecommendationCard key={rec.title} rec={rec} />) : (
                  <div className="rounded-2xl border border-dashed border-white/10 p-5 text-sm text-muted-foreground">No learned recommendations yet.</div>
                )}
              </div>
            </section>

            <section className="glass rounded-2xl border border-white/5 p-5 shadow-[var(--shadow-md)]">
              <div className="flex items-center gap-2 mb-4">
                <Lightbulb className="w-4 h-4 text-yellow-400" />
                <h3 className="font-semibold text-foreground text-sm">Lessons Learned</h3>
              </div>
              <div className="space-y-3 max-h-[560px] overflow-y-auto pr-1">
                {lessons.length > 0 ? lessons.map((lesson) => <LessonCard key={lesson.title} lesson={lesson} />) : (
                  <div className="rounded-2xl border border-dashed border-white/10 p-5 text-sm text-muted-foreground">No lessons captured yet.</div>
                )}
              </div>
            </section>
          </div>

          <section className="glass rounded-2xl border border-white/5 p-5 shadow-[var(--shadow-md)]">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
              <div className="rounded-2xl border border-white/5 bg-white/[0.03] p-4">
                <div className="flex items-center gap-2 mb-2 text-indigo-300">
                  <Database className="w-4 h-4" />
                  <h4 className="font-semibold text-foreground text-sm">Memory Source</h4>
                </div>
                <p className="text-xs text-muted-foreground leading-relaxed">WorkflowLog, AgentExecution, PurchaseOrder, Inventory, CustomerResponse, SupplierReply, and analytics snapshots are folded into a single learning layer.</p>
              </div>
              <div className="rounded-2xl border border-white/5 bg-white/[0.03] p-4">
                <div className="flex items-center gap-2 mb-2 text-emerald-300">
                  <ShieldCheck className="w-4 h-4" />
                  <h4 className="font-semibold text-foreground text-sm">Decision Safety</h4>
                </div>
                <p className="text-xs text-muted-foreground leading-relaxed">The memory layer reuses historical evidence before suggesting changes to approvals, procurement, inventory replenishment, and supplier selection.</p>
              </div>
              <div className="rounded-2xl border border-white/5 bg-white/[0.03] p-4">
                <div className="flex items-center gap-2 mb-2 text-sky-300">
                  <Clock3 className="w-4 h-4" />
                  <h4 className="font-semibold text-foreground text-sm">Learning Cadence</h4>
                </div>
                <p className="text-xs text-muted-foreground leading-relaxed">Retrain periodically after workflow batches or manual changes so the confidence trend continues to improve.</p>
              </div>
            </div>
          </section>
        </div>
      )}
    </>
  );
}
