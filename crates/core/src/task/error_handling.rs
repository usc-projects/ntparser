//! Task error types.

use std::time::Duration;
use thiserror::Error;

/// Error type for task operations.
#[derive(Debug, Error)]
pub enum TaskError {
    /// The task was cancelled.
    #[error("task was cancelled")]
    Cancelled,

    /// An I/O error occurred.
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),

    /// A JSON error occurred.
    #[error("JSON error: {0}")]
    Json(#[from] serde_json::Error),

    /// A timeout occurred.
    #[error("timeout after {0:?}")]
    Timeout(Duration),

    /// A validation error occurred.
    #[error("validation error: {0}")]
    Validation(String),

    /// A custom error.
    #[error("{0}")]
    Custom(String),
}

impl TaskError {
    /// Create a custom error.
    pub fn custom(msg: impl Into<String>) -> Self {
        Self::Custom(msg.into())
    }
}

/// Kind of task error.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Serialize, serde::Deserialize)]
pub enum TaskErrorKind {
    /// No error.
    None,
    /// Task was cancelled by user.
    Cancelled,
    /// I/O operation failed.
    Io,
    /// JSON parsing/serialization failed.
    Json,
    /// Operation timed out.
    Timeout,
    /// Validation failed.
    Validation,
    /// Other error.
    Other,
}

impl std::fmt::Display for TaskErrorKind {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            TaskErrorKind::None => write!(f, "none"),
            TaskErrorKind::Cancelled => write!(f, "cancelled"),
            TaskErrorKind::Io => write!(f, "io"),
            TaskErrorKind::Json => write!(f, "json"),
            TaskErrorKind::Timeout => write!(f, "timeout"),
            TaskErrorKind::Validation => write!(f, "validation"),
            TaskErrorKind::Other => write!(f, "other"),
        }
    }
}

impl TaskError {
    /// Get the kind of this error.
    pub fn kind(&self) -> TaskErrorKind {
        match self {
            TaskError::Cancelled => TaskErrorKind::Cancelled,
            TaskError::Io(_) => TaskErrorKind::Io,
            TaskError::Json(_) => TaskErrorKind::Json,
            TaskError::Timeout(_) => TaskErrorKind::Timeout,
            TaskError::Validation(_) => TaskErrorKind::Validation,
            TaskError::Custom(_) => TaskErrorKind::Other,
        }
    }
}

impl From<TaskError> for (String, Option<String>) {
    fn from(err: TaskError) -> Self {
        let kind = err.kind();
        let message = err.to_string();
        (
            kind.to_string(),
            if message.is_empty() {
                None
            } else {
                Some(message)
            },
        )
    }
}
