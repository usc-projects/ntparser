//! Four-component ntparser version handling.
//!
//! Cargo stores MAJOR.MINOR.REVISION. The top-level VERSION file is the
//! authoritative source for the complete MAJOR.MINOR.REVISION.BUILD value.

use serde::{Deserialize, Serialize};

/// The maximum value of MINOR and REVISION before carrying to the next part.
pub const COMPONENT_MAX: u16 = 99;

/// A parsed ntparser version.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub struct Version {
    pub major: u16,
    pub minor: u16,
    pub revision: u16,
    pub build: u32,
}

impl Version {
    pub const fn new(major: u16, minor: u16, revision: u16, build: u32) -> Self {
        Self {
            major,
            minor,
            revision,
            build,
        }
    }

    /// Return the full version baked into this binary from VERSION at build time.
    pub fn current() -> Self {
        parse(env!("NTPARSER_FULL_VERSION"))
            .expect("VERSION was validated by the core build script")
    }

    /// Normalize overflow in REVISION and MINOR while preserving BUILD.
    pub fn normalize(major: u16, minor: u16, revision: u16, build: u32) -> Self {
        let mut major = major;
        let mut minor = minor;
        let mut revision = revision;

        if revision > COMPONENT_MAX {
            minor = minor.saturating_add(revision / (COMPONENT_MAX + 1));
            revision %= COMPONENT_MAX + 1;
        }

        if minor > COMPONENT_MAX {
            major = major.saturating_add(minor / (COMPONENT_MAX + 1));
            minor %= COMPONENT_MAX + 1;
        }

        Self {
            major,
            minor,
            revision,
            build,
        }
    }

    /// Advance REVISION and BUILD for an ordinary application-code change.
    pub fn bump_code_change(self) -> Self {
        let build = self.build.saturating_add(1);
        if self.revision >= COMPONENT_MAX {
            Self::normalize(
                self.major,
                self.minor.saturating_add(1),
                0,
                build,
            )
        } else {
            Self {
                revision: self.revision + 1,
                build,
                ..self
            }
        }
    }

    /// Advance MINOR for significant user-facing functionality.
    pub fn bump_minor_feature(self) -> Self {
        let build = self.build.saturating_add(1);
        Self::normalize(
            self.major,
            self.minor.saturating_add(1),
            0,
            build,
        )
    }

    /// Deliberately advance MAJOR. The existing BUILD counter is preserved.
    pub fn bump_major(self) -> Self {
        Self {
            major: self.major.saturating_add(1),
            minor: 0,
            revision: 0,
            build: self.build,
        }
    }

    pub fn to_full_string(self) -> String {
        format!(
            "{}.{}.{}.{}",
            self.major, self.minor, self.revision, self.build
        )
    }

    pub fn to_semver(self) -> String {
        format!("{}.{}.{}", self.major, self.minor, self.revision)
    }
}

impl std::fmt::Display for Version {
    fn fmt(&self, formatter: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        formatter.write_str(&self.to_full_string())
    }
}

/// Parse three or four numeric components. A missing BUILD component defaults
/// to zero, matching the established ntparser/Freecamp version convention.
pub fn parse(input: &str) -> Option<Version> {
    let mut parts = input.trim().split('.');

    let major = parts.next()?.parse().ok()?;
    let minor = parts.next()?.parse().ok()?;
    let revision = parts.next()?.parse().ok()?;
    let build = match parts.next() {
        Some(value) => value.parse().ok()?,
        None => 0,
    };

    if parts.next().is_some() {
        return None;
    }

    Some(Version::normalize(major, minor, revision, build))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_three_and_four_components() {
        assert_eq!(parse("1.2.3"), Some(Version::new(1, 2, 3, 0)));
        assert_eq!(parse("1.2.3.4"), Some(Version::new(1, 2, 3, 4)));
        assert_eq!(parse("not-a-version"), None);
        assert_eq!(parse("1.2.3.4.5"), None);
    }

    #[test]
    fn ordinary_change_advances_revision_and_build() {
        assert_eq!(
            Version::new(0, 12, 0, 182).bump_code_change(),
            Version::new(0, 12, 1, 183)
        );
    }

    #[test]
    fn revision_and_minor_carry_at_ninety_nine() {
        assert_eq!(
            Version::new(0, 12, 99, 183).bump_code_change(),
            Version::new(0, 13, 0, 184)
        );
        assert_eq!(
            Version::new(0, 99, 5, 184).bump_minor_feature(),
            Version::new(1, 0, 0, 185)
        );
    }

    #[test]
    fn deliberate_major_bump_preserves_build() {
        assert_eq!(
            Version::new(0, 12, 1, 183).bump_major(),
            Version::new(1, 0, 0, 183)
        );
    }

    #[test]
    fn current_version_matches_cargo_semver() {
        let version = Version::current();
        assert_eq!(version.to_semver(), env!("CARGO_PKG_VERSION"));
        assert_eq!(version.to_full_string(), "0.12.1.183");
    }
}
