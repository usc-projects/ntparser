//! IPTC metadata handling.
//!
//! This module provides IPTC data structures for photo metadata
//! standardization (NewsCodes, contact info, keywords, etc.).

use std::collections::BTreeMap;
use std::fmt;

/// IPTC tag identification.
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, serde::Deserialize, serde::Serialize)]
pub enum IptcTag {
    /// Object name (title).
    ObjectName,
    /// Keywords.
    Keywords,
    /// By-line (creator).
    ByLine,
    /// By-line title.
    ByLineTitle,
    /// Caption/Description.
    Caption,
    /// Copyright notice.
    CopyrightNotice,
    /// Credit.
    Credit,
    /// Source.
    Source,
    /// Special instructions.
    SpecialInstructions,
    /// Category.
    Category,
    /// Supplemental category.
    SupplementalCategory,
    /// Dublin Core description.
    DublinCoreDescription,
    /// Dublin Core subject.
    DublinCoreSubject,
    /// Dublin Core creator.
    DublinCoreCreator,
    /// Dublin Core publisher.
    DublinCorePublisher,
    /// Unknown tag.
    Unknown(String),
}

impl fmt::Display for IptcTag {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            IptcTag::ObjectName => write!(f, "ObjectName"),
            IptcTag::Keywords => write!(f, "Keywords"),
            IptcTag::ByLine => write!(f, "ByLine"),
            IptcTag::ByLineTitle => write!(f, "ByLineTitle"),
            IptcTag::Caption => write!(f, "Caption/Abstract"),
            IptcTag::CopyrightNotice => write!(f, "CopyrightNotice"),
            IptcTag::Credit => write!(f, "Credit"),
            IptcTag::Source => write!(f, "Source"),
            IptcTag::SpecialInstructions => write!(f, "SpecialInstructions"),
            IptcTag::Category => write!(f, "Category"),
            IptcTag::SupplementalCategory => write!(f, "SupplementalCategory"),
            IptcTag::DublinCoreDescription => write!(f, "DublinCoreDescription"),
            IptcTag::DublinCoreSubject => write!(f, "DublinCoreSubject"),
            IptcTag::DublinCoreCreator => write!(f, "DublinCoreCreator"),
            IptcTag::DublinCorePublisher => write!(f, "DublinCorePublisher"),
            IptcTag::Unknown(tag) => write!(f, "Unknown:{}", tag),
        }
    }
}

/// IPTC tag value.
#[derive(Debug, Clone, PartialEq, serde::Deserialize, serde::Serialize)]
pub enum IptcValue {
    /// Single string value.
    Single(String),
    /// Multiple string values (list).
    Multiple(Vec<String>),
    /// Date string (YYYYMMDD).
    Date(String),
    /// Time string (HHMMSS).
    Time(String),
}

impl fmt::Display for IptcValue {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            IptcValue::Single(s) => write!(f, "{}", s),
            IptcValue::Multiple(list) => write!(f, "{}", list.join(", ")),
            IptcValue::Date(d) => write!(f, "{}", d),
            IptcValue::Time(t) => write!(f, "{}", t),
        }
    }
}

/// IPTC metadata container.
#[derive(Debug, Clone, Default, PartialEq, serde::Deserialize, serde::Serialize)]
pub struct IptcData {
    /// Tag-value pairs.
    tags: BTreeMap<IptcTag, IptcValue>,
}

impl IptcData {
    /// Create an empty IPTC data container.
    pub fn new() -> Self {
        Self::default()
    }

    /// Get a tag value.
    pub fn get(&self, tag: &IptcTag) -> Option<&IptcValue> {
        self.tags.get(tag)
    }

    /// Set a tag value.
    pub fn set(&mut self, tag: IptcTag, value: IptcValue) {
        self.tags.insert(tag, value);
    }

    /// Remove a tag.
    pub fn remove(&mut self, tag: &IptcTag) -> Option<IptcValue> {
        self.tags.remove(tag)
    }

    /// Iterate over all tags.
    pub fn iter(&self) -> impl Iterator<Item = (&IptcTag, &IptcValue)> {
        self.tags.iter()
    }

    /// Check if this IPTC data is empty.
    pub fn is_empty(&self) -> bool {
        self.tags.is_empty()
    }

    /// Get the number of tags.
    pub fn len(&self) -> usize {
        self.tags.len()
    }

    /// Get keywords as a vector.
    pub fn keywords(&self) -> Vec<String> {
        self.tags
            .get(&IptcTag::Keywords)
            .and_then(|v| match v {
                IptcValue::Multiple(list) => Some(list.clone()),
                IptcValue::Single(s) => Some(vec![s.clone()]),
                _ => None,
            })
            .unwrap_or_default()
    }

    /// Set keywords from a vector.
    pub fn set_keywords(&mut self, keywords: Vec<String>) {
        let value = if keywords.len() == 1 {
            IptcValue::Single(keywords.into_iter().next().unwrap_or_default())
        } else {
            IptcValue::Multiple(keywords)
        };
        self.tags.insert(IptcTag::Keywords, value);
    }
}
