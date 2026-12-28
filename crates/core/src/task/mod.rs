//! Task execution model for ntparser.
//!
//! This module provides the infrastructure for managing long-running operations
//! with heartbeat, progress tracking, cancellation, and structured results.

mod error_handling;
mod handle;
mod heartbeat;
mod lifecycle;
mod result_types;

pub use error_handling::{TaskError, TaskErrorKind};
pub use handle::{TaskConfig, TaskHandle, TaskId, TaskOptions};
pub use heartbeat::{Heartbeat, HeartbeatReceiver, HeartbeatSender};
pub use lifecycle::{TaskCancelMode, TaskStage, TaskState};
pub use result_types::TaskResult;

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
