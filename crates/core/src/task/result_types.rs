//! Structured task results and errors.

use super::error_handling::TaskError;
use super::TaskStage;

/// Result of a task execution.
#[derive(Debug)]
pub struct TaskResult<T> {
    /// The result value if successful.
    pub value: Option<T>,
    /// Error if failed.
    pub error: Option<TaskError>,
    /// Stage information at completion.
    pub stage: Option<TaskStage>,
    /// Whether the task was cancelled.
    pub cancelled: bool,
}

impl<T> TaskResult<T> {
    /// Create a successful result.
    pub fn success(value: T) -> Self {
        Self {
            value: Some(value),
            error: None,
            stage: None,
            cancelled: false,
        }
    }

    /// Create a failed result.
    pub fn failure(error: TaskError) -> Self {
        Self {
            value: None,
            error: Some(error),
            stage: None,
            cancelled: false,
        }
    }

    /// Create a cancelled result.
    pub fn cancelled() -> Self {
        Self {
            value: None,
            error: None,
            stage: None,
            cancelled: true,
        }
    }

    /// Check if this is a successful result.
    pub fn is_success(&self) -> bool {
        self.value.is_some() && self.error.is_none() && !self.cancelled
    }

    /// Check if this is an error result.
    pub fn is_error(&self) -> bool {
        self.error.is_some() && !self.cancelled
    }

    /// Check if this is a cancelled result.
    pub fn is_cancelled(&self) -> bool {
        self.cancelled
    }
}

impl<T> std::fmt::Display for TaskResult<T>
where
    T: std::fmt::Debug,
{
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        if self.cancelled {
            write!(f, "cancelled")
        } else if let Some(ref err) = self.error {
            write!(f, "error: {}", err)
        } else if let Some(ref val) = self.value {
            write!(f, "{:?}", val)
        } else {
            write!(f, "unknown state")
        }
    }
}
