//! Task identity and handle.

use super::{HeartbeatSender, TaskCancelMode};
use serde::{Deserialize, Serialize};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Arc;
use std::time::Duration;

/// Global task counter for generating unique IDs.
static TASK_COUNTER: AtomicU64 = AtomicU64::new(1);

/// Generate a unique task ID.
pub fn new_task_id() -> TaskId {
    TaskId(TASK_COUNTER.fetch_add(1, Ordering::Relaxed))
}

/// Unique identifier for a task.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct TaskId(pub u64);

/// Configuration for task execution.
#[derive(Debug, Clone)]
pub struct TaskConfig {
    /// Timeout after which a task is considered potentially stalled.
    pub heartbeat_timeout: Duration,
    /// How cancellation should be handled.
    pub cancel_mode: TaskCancelMode,
}

impl Default for TaskConfig {
    fn default() -> Self {
        Self {
            heartbeat_timeout: super::HEARTBEAT_TIMEOUT,
            cancel_mode: TaskCancelMode::Cooperative,
        }
    }
}

impl TaskConfig {
    /// Create a new task configuration.
    pub fn new() -> Self {
        Self::default()
    }

    /// Set heartbeat timeout.
    pub fn with_heartbeat_timeout(mut self, timeout: Duration) -> Self {
        self.heartbeat_timeout = timeout;
        self
    }

    /// Set cancellation mode.
    pub fn with_cancel_mode(mut self, mode: TaskCancelMode) -> Self {
        self.cancel_mode = mode;
        self
    }
}

/// Options that may be specified when creating a task.
#[derive(Debug, Clone, Default)]
pub struct TaskOptions {
    /// Human-readable description of what the task does.
    pub description: Option<String>,
    /// Whether the task should run in the background.
    pub background: bool,
}

impl TaskOptions {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn with_description(mut self, desc: impl Into<String>) -> Self {
        self.description = Some(desc.into());
        self
    }

    pub fn background(mut self) -> Self {
        self.background = true;
        self
    }
}

/// Inner task state (not exposed publicly).
#[allow(dead_code)]
struct TaskInner<T> {
    _id: TaskId,
    _phantom: std::marker::PhantomData<T>,
}

impl<T> TaskInner<T> {
    fn new(id: TaskId) -> Self {
        Self {
            _id: id,
            _phantom: std::marker::PhantomData,
        }
    }
}

/// Handle to a running task.
///
/// The task handle provides access to task state, heartbeat, and cancellation.
#[derive(Clone)]
pub struct TaskHandle<T>
where
    T: Send + 'static,
{
    id: TaskId,
    config: TaskConfig,
    _inner: Arc<TaskInner<T>>,
}

impl<T> PartialEq for TaskHandle<T>
where
    T: Send + 'static,
{
    fn eq(&self, other: &Self) -> bool {
        self.id == other.id
    }
}

impl<T> Eq for TaskHandle<T> where T: Send + 'static {}

impl<T> TaskHandle<T>
where
    T: Send + 'static,
{
    /// Create a new task handle with the given ID and configuration.
    pub fn new(id: TaskId, config: TaskConfig) -> Self {
        let inner = Arc::new(TaskInner::new(id));
        Self {
            id,
            config,
            _inner: inner,
        }
    }

    /// Get the task ID.
    pub fn id(&self) -> TaskId {
        self.id
    }

    /// Get a heartbeat sender for this task.
    pub fn heartbeat_sender(&self) -> HeartbeatSender {
        HeartbeatSender::new(self.config.heartbeat_timeout)
    }

    /// Check if this task handle is valid (the task hasn't been cleaned up).
    pub fn is_valid(&self) -> bool {
        !Arc::try_unwrap(self._inner.clone()).is_err()
    }
}

impl std::fmt::Display for TaskId {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "task-{}", self.0)
    }
}

impl<T> std::fmt::Display for TaskHandle<T>
where
    T: Send + 'static,
{
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{}", self.id)
    }
}
