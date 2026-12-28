//! Heartbeat monitoring for task liveness.

use super::TaskState;
use serde::{Deserialize, Serialize};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

/// Heartbeat data indicating task liveness.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct Heartbeat {
    /// Last time the heartbeat was updated.
    pub timestamp: u64,
    /// Current task state.
    pub state: TaskState,
}

impl Heartbeat {
    /// Create a new heartbeat from an instant.
    pub fn at(time: Instant, state: TaskState) -> Self {
        Self {
            timestamp: time.elapsed().as_secs(),
            state,
        }
    }

    /// Check if this heartbeat indicates the task is potentially stalled.
    pub fn is_stall(&self, timeout: Duration) -> bool {
        let now = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap_or_default()
            .as_secs();
        now - self.timestamp > timeout.as_secs()
    }
}

/// Sender for heartbeat updates.
#[derive(Debug, Clone)]
pub struct HeartbeatSender {
    inner: Arc<Mutex<HeartbeatInner>>,
}

impl HeartbeatSender {
    pub fn new(timeout: Duration) -> Self {
        Self {
            inner: Arc::new(Mutex::new(HeartbeatInner {
                last_update: Instant::now(),
                state: TaskState::Pending,
                timeout,
            })),
        }
    }

    /// Update the heartbeat timestamp.
    pub fn update(&self, state: TaskState) {
        if let Ok(mut inner) = self.inner.lock() {
            inner.last_update = Instant::now();
            inner.state = state;
        }
    }

    /// Get the receiver for this heartbeat.
    pub fn into_receiver(self) -> HeartbeatReceiver {
        HeartbeatReceiver::new(self.inner)
    }
}

/// Receiver for heartbeat monitoring.
#[derive(Debug, Clone)]
pub struct HeartbeatReceiver {
    inner: Arc<Mutex<HeartbeatInner>>,
}

impl HeartbeatReceiver {
    fn new(inner: Arc<Mutex<HeartbeatInner>>) -> Self {
        Self { inner }
    }

    /// Get the current heartbeat data.
    pub fn get(&self) -> Heartbeat {
        if let Ok(inner) = self.inner.lock() {
            Heartbeat::at(inner.last_update, inner.state)
        } else {
            Heartbeat {
                timestamp: 0,
                state: TaskState::Failed,
            }
        }
    }

    /// Check if the task appears to be stalled.
    pub fn is_stall(&self) -> bool {
        if let Ok(inner) = self.inner.lock() {
            let now = Instant::now();
            now.duration_since(inner.last_update) > inner.timeout
        } else {
            true // Assume stalled if we can't read state
        }
    }

    /// Get the current task state.
    pub fn state(&self) -> TaskState {
        if let Ok(inner) = self.inner.lock() {
            inner.state
        } else {
            TaskState::Failed
        }
    }
}

#[derive(Debug)]
struct HeartbeatInner {
    last_update: Instant,
    state: TaskState,
    timeout: Duration,
}
