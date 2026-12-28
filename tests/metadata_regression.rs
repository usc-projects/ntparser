//! Regression tests for metadata subsystem.

use ntparser_core::{
    CopyOptions, ExifData, IccColorSpace, IccProfile, IccProfileClass, IptcData, IptcTag,
    IptcValue, MetadataTransaction, MetadataView, XmpData, XmpProperty, XmpValue,
};

#[test]
fn metadata_view_defaults_to_empty() {
    let view = MetadataView::default();
    assert!(view.exif.is_none());
    assert!(view.iptc.is_none());
    assert!(view.xmp.is_none());
    assert!(view.icc.is_none());
}

#[test]
fn copy_options_defaults_include_all() {
    let options = CopyOptions::default();
    assert!(options.copy_exif);
    assert!(options.copy_iptc);
    assert!(options.copy_xmp);
    assert!(options.copy_icc);
    assert!(!options.remove_others);
}

#[test]
fn copy_options_can_exclude_types() {
    let options = CopyOptions::all();
    assert!(options.copy_exif);
    assert!(options.copy_iptc);
    assert!(options.copy_xmp);
    assert!(options.copy_icc);

    let options = CopyOptions::without_exif();
    assert!(!options.copy_exif);
    assert!(options.copy_iptc);
}

#[test]
fn iptc_data_operations() {
    let mut iptc = IptcData::new();
    assert!(iptc.is_empty());
    assert_eq!(iptc.len(), 0);

    iptc.set(IptcTag::ObjectName, IptcValue::Single("Test Image".to_string()));
    iptc.set(IptcTag::Keywords, IptcValue::Multiple(vec!["test".to_string(), "image".to_string()]));

    assert!(!iptc.is_empty());
    assert_eq!(iptc.len(), 2);

    let keywords = iptc.keywords();
    assert_eq!(keywords.len(), 2);

    iptc.remove(&IptcTag::Keywords);
    assert!(!iptc.is_empty());
    assert_eq!(iptc.len(), 1);
}

#[test]
fn xmp_data_operations() {
    let mut xmp = XmpData::new();
    assert!(xmp.is_empty());

    let prop = XmpProperty::new("dc", "title");
    xmp.set(prop.clone(), XmpValue::String("Test Title".to_string()));

    assert!(!xmp.is_empty());

    let value = xmp.get(&prop);
    assert_eq!(value, Some(&XmpValue::String("Test Title".to_string())));
}

#[test]
fn icc_profile_creation() {
    let mut profile = IccProfile::new("adobe_rgb");
    assert_eq!(profile.id, "adobe_rgb");
    assert!(profile.description.is_none());

    profile.description = Some("Adobe RGB (1998)".to_string());
    profile.class = Some(IccProfileClass::ColorSpace);
    profile.color_space = Some(IccColorSpace::Rgb);

    assert!(profile.is_color_management());
    assert!(!profile.is_printer_profile());
    assert!(!profile.is_capture_device_profile());
    assert!(!profile.is_display_profile());
}

#[test]
fn metadata_transaction_creation() {
    let transaction = MetadataTransaction::new();
    assert!(transaction.source().is_none());
    assert!(transaction.destination().is_none());

    let iptc = IptcData::new();
    let transaction = transaction.with_iptc(iptc.clone());

    assert!(transaction.has_exif() == false);
    assert!(transaction.has_iptc());
}

#[test]
fn icc_color_space_display() {
    use ntparser_core::IccColorSpace;

    assert_eq!(format!("{}", IccColorSpace::Rgb), "RGB");
    assert_eq!(format!("{}", IccColorSpace::Cmyk), "CMYK");
    assert_eq!(format!("{}", IccColorSpace::Gray), "Gray");
    assert_eq!(format!("{}", IccColorSpace::Lab), "Lab");
}

#[test]
fn icc_profile_class_display() {
    use ntparser_core::IccProfileClass;

    assert_eq!(
        format!("{}", IccProfileClass::InputDevice),
        "Input Device Profile"
    );
    assert_eq!(
        format!("{}", IccProfileClass::OutputDevice),
        "Output Device Profile"
    );
    assert_eq!(
        format!("{}", IccProfileClass::DisplayDevice),
        "Display Device Profile"
    );
}