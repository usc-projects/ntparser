//! Task state and lifecycle.

use serde::{Deserialize, Serialize};

/// Current state of a task.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, Default)]
pub enum TaskState {
    /// Task has not started yet.
    #[default]
    Pending,
    /// Task is running.
    Running,
    /// Task is completing (finalizing result).
    Completing,
    /// Task finished successfully.
    Completed,
    /// Task finished with an error.
    Failed,
    /// Task is being cancelled.
    Cancelling,
    /// Task was cancelled successfully.
    Cancelled,
}

impl TaskState {
    /// Returns true if the task is in a terminal state.
    pub fn is_terminal(&self) -> bool {
        matches!(
            self,
            TaskState::Completed | TaskState::Failed | TaskState::Cancelled
        )
    }

    /// Returns true if the task is still running or pending.
    pub fn is_active(&self) -> bool {
        matches!(
            self,
            TaskState::Pending | TaskState::Running | TaskState::Completing
        )
    }

    /// Returns true if the task can be cancelled.
    pub fn can_cancel(&self) -> bool {
        matches!(
            self,
            TaskState::Pending | TaskState::Running | TaskState::Completing
        )
    }
}

/// Current stage of task execution, for user feedback.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize, Default)]
pub struct TaskStage {
    /// Human-readable description of what's happening.
    pub operation: String,
    /// Optional numeric progress (0-100).
    pub progress: Option<u8>,
}

impl TaskStage {
    /// Create a new stage with just an operation description.
    pub fn new(operation: impl Into<String>) -> Self {
        Self {
            operation: operation.into(),
            progress: None,
        }
    }

    /// Create a stage with operation and progress.
    pub fn with_progress(operation: impl Into<String>, progress: u8) -> Self {
        Self {
            operation: operation.into(),
            progress: Some(progress),
        }
    }
}

/// How cancellation should be handled.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize, Default)]
pub enum TaskCancelMode {
    /// Cooperative cancellation - task checks cancellation point voluntarily.
    #[default]
    Cooperative,
    /// Isolated process - can be terminated externally.
    Isolated,
}
