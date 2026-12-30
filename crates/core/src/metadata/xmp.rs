//! XMP metadata handling.
//!
//! This module provides XMP data structures for extensible metadata
//! platform standardization (custom properties, RDF descriptions).

use std::collections::BTreeMap;
use std::fmt;

/// XMP property name (namespace-qualified).
#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, serde::Deserialize, serde::Serialize)]
pub struct XmpProperty {
    /// Namespace prefix.
    pub namespace: String,
    /// Property name.
    pub name: String,
}

impl fmt::Display for XmpProperty {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}:{}", self.namespace, self.name)
    }
}

impl XmpProperty {
    /// Create a new XMP property.
    pub fn new(namespace: impl Into<String>, name: impl Into<String>) -> Self {
        Self {
            namespace: namespace.into(),
            name: name.into(),
        }
    }

    /// Common XMP properties.
    pub const DC_TITLE: &'static str = "dc:title";
    pub const DC_CREATOR: &'static str = "dc:creator";
    pub const DC_DATE: &'static str = "dc:date";
    pub const DC_DESCRIPTION: &'static str = "dc:description";
    pub const DC_FORMAT: &'static str = "dc:format";
    pub const DC_RIGHTS: &'static str = "dc:rights";
    pub const XMP_CREATE_DATE: &'static str = "xmp:CreateDate";
    pub const XMP_MODIFY_DATE: &'static str = "xmp:ModifyDate";
    pub const XMP_METADATA_DATE: &'static str = "xmp:MetadataDate";
    pub const XMP_RATING: &'static str = "xmp:Rating";
    pub const PDF_PRODUCER: &'static str = "pdf:Producer";
    pub const PDF_CREATED: &'static str = "pdf:Created";
}

/// XMP property value.
#[derive(Debug, Clone, PartialEq, serde::Deserialize, serde::Serialize)]
pub enum XmpValue {
    /// String value.
    String(String),
    /// Integer value.
    Integer(i64),
    /// Decimal value.
    Decimal(String),
    /// Boolean value.
    Boolean(bool),
    /// Date/time value.
    DateTime(String),
    /// Language alternative (for multi-language properties).
    Language {
        default: Option<String>,
        alternatives: BTreeMap<String, String>,
    },
    /// Array of strings.
    Array(Vec<String>),
    /// Custom structured value.
    Struct(BTreeMap<String, XmpValue>),
    /// No value (null).
    None,
}

impl fmt::Display for XmpValue {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            XmpValue::String(s) => write!(f, "{}", s),
            XmpValue::Integer(i) => write!(f, "{}", i),
            XmpValue::Decimal(d) => write!(f, "{}", d),
            XmpValue::Boolean(b) => write!(f, "{}", b),
            XmpValue::DateTime(d) => write!(f, "{}", d),
            XmpValue::Language {
                default,
                alternatives: _,
            } => {
                if let Some(d) = default {
                    write!(f, "{}", d)
                } else {
                    write!(f, "lang:...")
                }
            }
            XmpValue::Array(arr) => write!(f, "[{}]", arr.join(", ")),
            XmpValue::Struct(map) => {
                let items: Vec<_> = map.iter().map(|(k, v)| format!("{}={}", k, v)).collect();
                write!(f, "{{{}}}", items.join(", "))
            }
            XmpValue::None => write!(f, ""),
        }
    }
}

/// XMP metadata container.
#[derive(Debug, Clone, Default, PartialEq, serde::Deserialize, serde::Serialize)]
pub struct XmpData {
    /// Property-value pairs.
    properties: BTreeMap<XmpProperty, XmpValue>,
    /// Raw XMP packet (if available).
    raw_packet: Option<String>,
}

impl XmpData {
    /// Create an empty XMP data container.
    pub fn new() -> Self {
        Self::default()
    }

    /// Get a property value.
    pub fn get(&self, property: &XmpProperty) -> Option<&XmpValue> {
        self.properties.get(property)
    }

    /// Set a property value.
    pub fn set(&mut self, property: XmpProperty, value: XmpValue) {
        self.properties.insert(property, value);
    }

    /// Remove a property.
    pub fn remove(&mut self, property: &XmpProperty) -> Option<XmpValue> {
        self.properties.remove(property)
    }

    /// Iterate over all properties.
    pub fn iter(&self) -> impl Iterator<Item = (&XmpProperty, &XmpValue)> {
        self.properties.iter()
    }

    /// Check if this XMP data is empty.
    pub fn is_empty(&self) -> bool {
        self.properties.is_empty()
    }

    /// Get the number of properties.
    pub fn len(&self) -> usize {
        self.properties.len()
    }

    /// Get the raw XMP packet if available.
    pub fn raw_packet(&self) -> Option<&str> {
        self.raw_packet.as_deref()
    }

    /// Set the raw XMP packet.
    pub fn set_raw_packet(&mut self, packet: String) {
        self.raw_packet = Some(packet);
    }
}
