//! Task execution model for ntparser.
//!
//! This module provides the infrastructure for managing long-running operations
//! with heartbeat, progress tracking, cancellation, and structured results.

mod error_handling;
mod heartbeat;
mod result_types;
mod lifecycle;
mod handle;

pub use error_handling::{TaskError, TaskErrorKind};
pub use heartbeat::{Heartbeat, HeartbeatSender, HeartbeatReceiver};
pub use result_types::TaskResult;
pub use lifecycle::{TaskState, TaskStage, TaskCancelMode};
pub use handle::{TaskId, TaskHandle, TaskOptions, TaskConfig};

use std::time::Duration;

/// Duration of heartbeat timeout before worker is considered potentially stalled.
pub const HEARTBEAT_TIMEOUT: Duration = Duration::from_secs(30);

/// Default task options.
pub fn default_task_options() -> TaskOptions {
    TaskOptions::default()
}

/// Create a new task ID.
pub fn new_task_id() -> TaskId {
    handle::new_task_id()
}