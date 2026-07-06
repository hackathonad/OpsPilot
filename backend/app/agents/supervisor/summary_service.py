from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.agent_execution import AgentExecution
from app.models.workflow_log import WorkflowLog


class WorkflowSummaryService:
    @staticmethod
    def build_summary(db: Session, workflow_log: WorkflowLog) -> Dict[str, Any]:
        executions = (
            db.query(AgentExecution)
            .filter(AgentExecution.workflow_log_id == workflow_log.id)
            .order_by(AgentExecution.created_at.asc())
            .all()
        )
        current = executions[-1] if executions else None
        elapsed_ms = None
        if workflow_log.completed_at:
            elapsed_ms = int(
                (workflow_log.completed_at - workflow_log.started_at).total_seconds() * 1000
            )
        else:
            elapsed_ms = int((datetime.utcnow() - workflow_log.started_at).total_seconds() * 1000)

        logs = workflow_log.logs or []
        retry_count = sum(1 for entry in logs if entry.get("event") == "SUPERVISOR_RETRY")
        failures = [
            entry for entry in logs
            if "FAIL" in str(entry.get("event", "")).upper()
            or "ERROR" in str(entry.get("event", "")).upper()
        ]

        return {
            "id": workflow_log.id,
            "workflow_name": workflow_log.workflow_name,
            "current_state": workflow_log.status,
            "current_agent": current.agent_name if current else None,
            "elapsed_time_ms": elapsed_ms,
            "failures": failures,
            "retry_count": retry_count,
            "completion_status": workflow_log.status,
            "started_at": workflow_log.started_at,
            "completed_at": workflow_log.completed_at,
            "agent_count": len(executions),
            "agent_executions": [
                {
                    "id": item.id,
                    "agent_name": item.agent_name,
                    "agent_type": item.agent_type,
                    "status": item.status,
                    "success": item.success,
                    "execution_time_ms": item.execution_time_ms,
                    "retry_count": 0,
                    "created_at": item.created_at,
                }
                for item in executions
            ],
        }

    @staticmethod
    def list_summaries(
        db: Session,
        *,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        workflows = (
            db.query(WorkflowLog)
            .order_by(WorkflowLog.started_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return [WorkflowSummaryService.build_summary(db, item) for item in workflows]

    @staticmethod
    def get_summary(db: Session, workflow_id: int) -> Optional[Dict[str, Any]]:
        workflow = db.query(WorkflowLog).filter(WorkflowLog.id == workflow_id).first()
        if not workflow:
            return None
        return WorkflowSummaryService.build_summary(db, workflow)

    @staticmethod
    def get_metrics(db: Session) -> Dict[str, Any]:
        total = db.query(func.count(WorkflowLog.id)).scalar() or 0
        completed = db.query(func.count(WorkflowLog.id)).filter(
            WorkflowLog.status == "completed"
        ).scalar() or 0
        failed = db.query(func.count(WorkflowLog.id)).filter(
            WorkflowLog.status == "failed"
        ).scalar() or 0
        running = db.query(func.count(WorkflowLog.id)).filter(
            WorkflowLog.status == "running"
        ).scalar() or 0
        waiting = db.query(func.count(WorkflowLog.id)).filter(
            WorkflowLog.status == "waiting"
        ).scalar() or 0
        supervisor_runs = db.query(func.count(AgentExecution.id)).filter(
            AgentExecution.agent_type == "supervisor"
        ).scalar() or 0
        return {
            "total_workflows": total,
            "completed_workflows": completed,
            "failed_workflows": failed,
            "running_workflows": running,
            "waiting_workflows": waiting,
            "supervisor_executions": supervisor_runs,
            "completion_rate": round(completed / total, 4) if total else 0.0,
            "failure_rate": round(failed / total, 4) if total else 0.0,
        }

    # ── Workflow Monitor ───────────────────────────────────────────────────────

    # Canonical ordered chain for the monitor UI
    AGENT_CHAIN: List[str] = [
        "customer_intelligence",
        "inventory",
        "procurement",
        "approval",
        "supplier_communication",
        "customer_response",
    ]

    AGENT_DISPLAY_NAMES: Dict[str, str] = {
        "supervisor": "Supervisor Agent",
        "customer_intelligence": "Customer Intelligence Agent",
        "inventory": "Inventory Intelligence Agent",
        "procurement": "Procurement Agent",
        "approval": "Approval Agent",
        "supplier_communication": "Supplier Communication Agent",
        "customer_response": "Customer Response Agent",
    }

    @staticmethod
    def build_monitor_view(db: Session, workflow_log: WorkflowLog) -> Dict[str, Any]:
        """
        Returns the live execution-chain view required by the Workflow Monitor UI.

        Shape
        -----
        {
            "workflow_id": int,
            "workflow_name": str,
            "current_state": str,
            "current_agent": str | None,
            "elapsed_time_ms": int,
            "started_at": datetime | None,
            "completed_at": datetime | None,
            "retry_count": int,
            "failure_count": int,
            "execution_chain": [
                {
                    "step": int,              # 1-indexed position in chain
                    "agent_type": str,
                    "agent_name": str,
                    "status": "pending"|"running"|"completed"|"failed"|"skipped",
                    "success": bool | None,
                    "execution_time_ms": int | None,
                    "tokens_used": int | None,
                    "started_at": datetime | None,
                    "error": str | None,
                }
            ],
            "event_log": [ { "timestamp", "event", "message" } ],
            "failures": [ { "timestamp", "event", "message" } ],
        }
        """
        executions: List[AgentExecution] = (
            db.query(AgentExecution)
            .filter(AgentExecution.workflow_log_id == workflow_log.id)
            .order_by(AgentExecution.created_at.asc())
            .all()
        )

        # Build a lookup: agent_type → latest execution record
        exec_by_type: Dict[str, AgentExecution] = {}
        for ex in executions:
            exec_by_type[ex.agent_type] = ex  # last-one-wins (handles retries)

        logs = workflow_log.logs or []
        retry_count = sum(1 for e in logs if e.get("event") == "SUPERVISOR_RETRY")
        failures = [e for e in logs if "FAIL" in str(e.get("event", "")).upper()
                    or "ERROR" in str(e.get("event", "")).upper()]

        # Determine the currently active agent from the latest started/running execution
        active_exec = next(
            (ex for ex in reversed(executions)
             if ex.status in ("started", "running") and ex.agent_type != "supervisor"),
            None,
        )
        last_completed = next(
            (ex for ex in reversed(executions)
             if ex.status == "completed" and ex.agent_type != "supervisor"),
            None,
        )
        current_agent_type = (
            active_exec.agent_type if active_exec
            else (last_completed.agent_type if last_completed else None)
        )

        # Build the ordered chain display
        chain_steps = []
        chain = WorkflowSummaryService.AGENT_CHAIN
        names = WorkflowSummaryService.AGENT_DISPLAY_NAMES
        for step_idx, agent_type in enumerate(chain, start=1):
            ex = exec_by_type.get(agent_type)
            if ex:
                if ex.status == "completed":
                    step_status = "completed"
                elif ex.status in ("started", "running"):
                    step_status = "running"
                else:
                    step_status = "failed"
            elif agent_type == current_agent_type:
                step_status = "running"
            elif current_agent_type and chain.index(agent_type) < chain.index(current_agent_type):
                # Earlier in chain but no execution record → skipped
                step_status = "skipped"
            else:
                step_status = "pending"

            chain_steps.append({
                "step": step_idx,
                "agent_type": agent_type,
                "agent_name": names.get(agent_type, agent_type),
                "status": step_status,
                "success": ex.success if ex else None,
                "execution_time_ms": ex.execution_time_ms if ex else None,
                "tokens_used": ex.tokens_used if ex else None,
                "started_at": ex.created_at if ex else None,
                "error": ex.error_message if ex else None,
            })

        # Elapsed time
        if workflow_log.completed_at and workflow_log.started_at:
            elapsed_ms = int(
                (workflow_log.completed_at - workflow_log.started_at).total_seconds() * 1000
            )
        elif workflow_log.started_at:
            elapsed_ms = int(
                (datetime.utcnow() - workflow_log.started_at).total_seconds() * 1000
            )
        else:
            elapsed_ms = 0

        return {
            "workflow_id": workflow_log.id,
            "workflow_name": workflow_log.workflow_name,
            "current_state": workflow_log.status,
            "current_agent": names.get(current_agent_type, current_agent_type) if current_agent_type else None,
            "elapsed_time_ms": elapsed_ms,
            "started_at": workflow_log.started_at,
            "completed_at": workflow_log.completed_at,
            "retry_count": retry_count,
            "failure_count": len(failures),
            "execution_chain": chain_steps,
            "event_log": logs,
            "failures": failures,
        }

    @staticmethod
    def get_dashboard_stats(db: Session) -> Dict[str, Any]:
        """
        AI Workforce Dashboard aggregates.

        Returns
        -------
        {
            "workforce": {
                "total_agents": int,
                "active_agents": int,
                "agent_names": [str, ...]
            },
            "workflows": {
                "running": int,
                "completed_today": int,
                "failed_today": int,
                "total_all_time": int,
                "completion_rate": float,
                "failure_rate": float,
            },
            "performance": {
                "avg_execution_time_ms": float,
                "avg_tokens_per_workflow": float,
                "total_tokens_used": int,
            },
            "agent_health": [ { agent_type, agent_name, total, success, failed, success_rate, avg_time_ms } ]
        }
        """
        from datetime import date
        today = datetime.utcnow().date()

        # ── Workflow counts ───────────────────────────────────────────────────
        total_wf = db.query(func.count(WorkflowLog.id)).scalar() or 0
        running_wf = (
            db.query(func.count(WorkflowLog.id))
            .filter(WorkflowLog.status.in_(["running", "waiting", "retrying"]))
            .scalar() or 0
        )
        completed_today = (
            db.query(func.count(WorkflowLog.id))
            .filter(
                WorkflowLog.status == "completed",
                func.date(WorkflowLog.completed_at) == today,
            )
            .scalar() or 0
        )
        failed_today = (
            db.query(func.count(WorkflowLog.id))
            .filter(
                WorkflowLog.status == "failed",
                func.date(WorkflowLog.started_at) == today,
            )
            .scalar() or 0
        )
        completed_all = (
            db.query(func.count(WorkflowLog.id))
            .filter(WorkflowLog.status == "completed")
            .scalar() or 0
        )
        failed_all = (
            db.query(func.count(WorkflowLog.id))
            .filter(WorkflowLog.status == "failed")
            .scalar() or 0
        )

        # ── Performance aggregates ────────────────────────────────────────────
        avg_exec_time = (
            db.query(func.avg(AgentExecution.execution_time_ms))
            .filter(AgentExecution.execution_time_ms.isnot(None))
            .scalar() or 0.0
        )
        total_tokens = (
            db.query(func.sum(AgentExecution.tokens_used))
            .scalar() or 0
        )
        # Average tokens per *completed* workflow
        avg_tokens_per_wf = round(total_tokens / completed_all, 1) if completed_all else 0.0

        # ── Agent health breakdown ────────────────────────────────────────────
        agent_health = WorkflowSummaryService.get_agent_health(db)

        # ── Registered agents ─────────────────────────────────────────────────
        agent_names = list(WorkflowSummaryService.AGENT_DISPLAY_NAMES.values())

        return {
            "workforce": {
                "total_agents": len(agent_names),
                "active_agents": len(agent_names),
                "agent_names": agent_names,
            },
            "workflows": {
                "running": running_wf,
                "completed_today": completed_today,
                "failed_today": failed_today,
                "total_all_time": total_wf,
                "completion_rate": round(completed_all / total_wf, 4) if total_wf else 0.0,
                "failure_rate": round(failed_all / total_wf, 4) if total_wf else 0.0,
            },
            "performance": {
                "avg_execution_time_ms": round(float(avg_exec_time), 1),
                "avg_tokens_per_workflow": avg_tokens_per_wf,
                "total_tokens_used": int(total_tokens),
            },
            "agent_health": agent_health,
        }

    @staticmethod
    def get_agent_health(db: Session) -> List[Dict[str, Any]]:
        """Per-agent execution health: total, success, failed, avg execution time."""
        from sqlalchemy import case

        names = WorkflowSummaryService.AGENT_DISPLAY_NAMES
        rows = (
            db.query(
                AgentExecution.agent_type,
                func.count(AgentExecution.id).label("total"),
                func.sum(
                    case((AgentExecution.success == True, 1), else_=0)
                ).label("success"),
                func.sum(
                    case((AgentExecution.success == False, 1), else_=0)
                ).label("failed"),
                func.avg(AgentExecution.execution_time_ms).label("avg_time_ms"),
            )
            .group_by(AgentExecution.agent_type)
            .all()
        )

        result = []
        for row in rows:
            total = row.total or 0
            success = int(row.success or 0)
            failed = int(row.failed or 0)
            result.append({
                "agent_type": row.agent_type,
                "agent_name": names.get(row.agent_type, row.agent_type),
                "total_executions": total,
                "successful_executions": success,
                "failed_executions": failed,
                "success_rate": round(success / total, 4) if total else 0.0,
                "avg_execution_time_ms": round(float(row.avg_time_ms or 0), 1),
            })
        return result

