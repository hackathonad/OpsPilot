from enum import Enum
from typing import Dict, Set


class WorkflowState(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"


class InvalidWorkflowTransition(ValueError):
    pass


class WorkflowStateMachine:
    _allowed: Dict[WorkflowState, Set[WorkflowState]] = {
        WorkflowState.CREATED: {
            WorkflowState.RUNNING,
            WorkflowState.CANCELLED,
        },
        WorkflowState.RUNNING: {
            WorkflowState.WAITING,
            WorkflowState.COMPLETED,
            WorkflowState.FAILED,
            WorkflowState.RETRYING,
            WorkflowState.CANCELLED,
        },
        WorkflowState.WAITING: {
            WorkflowState.RUNNING,
            WorkflowState.COMPLETED,
            WorkflowState.FAILED,
            WorkflowState.CANCELLED,
        },
        WorkflowState.RETRYING: {
            WorkflowState.RUNNING,
            WorkflowState.FAILED,
            WorkflowState.CANCELLED,
        },
        WorkflowState.FAILED: {
            WorkflowState.RETRYING,
            WorkflowState.CANCELLED,
        },
        WorkflowState.COMPLETED: set(),
        WorkflowState.CANCELLED: set(),
    }

    @classmethod
    def can_transition(cls, current: WorkflowState, target: WorkflowState) -> bool:
        return target in cls._allowed[current]

    @classmethod
    def transition(cls, current: WorkflowState, target: WorkflowState) -> WorkflowState:
        if not cls.can_transition(current, target):
            raise InvalidWorkflowTransition(
                f"Cannot transition workflow from {current.value} to {target.value}"
            )
        return target
