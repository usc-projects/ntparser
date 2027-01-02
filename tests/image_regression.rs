//! Regression tests for image processing behavior.
//!
//! These tests verify that the Rust implementation correctly handles
//! image format detection and properties matching Python behavior.

use ntparser_core::{ColorMode, ImageFormat, ImageProperties, Transparency};

#[test]
fn detects_image_format_by_extension() {
    assert_eq!(ImageFormat::from_extension("jpg"), ImageFormat::Jpeg);
    assert_eq!(ImageFormat::from_extension("jpeg"), ImageFormat::Jpeg);
    assert_eq!(ImageFormat::from_extension("JPG"), ImageFormat::Jpeg); // case insensitive
    assert_eq!(ImageFormat::from_extension("png"), ImageFormat::Png);
    assert_eq!(ImageFormat::from_extension("gif"), ImageFormat::Gif);
    assert_eq!(ImageFormat::from_extension("bmp"), ImageFormat::Bmp);
    assert_eq!(ImageFormat::from_extension("webp"), ImageFormat::WebP);
    assert_eq!(ImageFormat::from_extension("tif"), ImageFormat::Tiff);
    assert_eq!(ImageFormat::from_extension("tiff"), ImageFormat::Tiff);

    // Unknown extensions
    assert_eq!(ImageFormat::from_extension("xyz"), ImageFormat::Unknown);
    assert_eq!(ImageFormat::from_extension(""), ImageFormat::Unknown);
}

#[test]
fn format_properties_match_expectations() {
    // JPEG should not support alpha
    let jpeg = ImageFormat::Jpeg;
    assert!(!jpeg.is_animated());
    assert!(!jpeg.has_alpha());
    assert!(!jpeg.supports_16bit());
    assert!(!jpeg.is_lossless());

    // PNG should support alpha and lossless
    let png = ImageFormat::Png;
    assert!(!png.is_animated());
    assert!(png.has_alpha());
    assert!(png.supports_16bit());
    assert!(png.is_lossless());

    // GIF should be animated with alpha
    let gif = ImageFormat::Gif;
    assert!(gif.is_animated());
    assert!(gif.has_alpha());
    assert!(!gif.is_lossless()); // technically lossless but not recommended

    // TIFF can be everything
    let tiff = ImageFormat::Tiff;
    assert!(!tiff.is_animated()); // depends on image content
    assert!(tiff.has_alpha());
    assert!(tiff.supports_16bit());
    assert!(tiff.is_lossless());
}

#[test]
fn image_properties_defaults() {
    let props = ImageProperties::default();

    assert_eq!(props.format, ImageFormat::Unknown);
    assert_eq!(props.width, 0);
    assert_eq!(props.height, 0);
    assert_eq!(props.color_mode, ColorMode::Unknown);
    assert_eq!(props.transparency, Transparency::None);
    assert_eq!(props.bit_depth, 8);
    assert!(!props.is_animated);
    assert!(!props.has_icc_profile);
}

#[test]
fn monochrome_detection() {
    let mut props = ImageProperties::default();

    // Grayscale image
    props.color_mode = ColorMode::Grayscale;
    assert!(props.is_monochrome());

    // Grayscale with alpha
    props.color_mode = ColorMode::GrayscaleAlpha;
    assert!(props.is_monochrome());

    // RGB image
    props.color_mode = ColorMode::Rgb;
    assert!(!props.is_monochrome());

    // Palette image
    props.color_mode = ColorMode::Palette;
    assert!(!props.is_monochrome());
}

#[test]
fn useful_alpha_detection() {
    let mut props = ImageProperties::default();

    // Image with transparency
    props.transparency = Transparency::Full;
    assert!(props.has_useful_alpha());

    props.transparency = Transparency::Mask;
    assert!(props.has_useful_alpha());

    // Image without alpha
    props.transparency = Transparency::None;
    assert!(!props.has_useful_alpha());

    // Binary transparency is not "full" alpha data
    props.transparency = Transparency::Binary;
    assert!(!props.has_useful_alpha());
}

#[test]
fn pixel_count_calculation() {
    let props = ImageProperties {
        width: 1920,
        height: 1080,
        ..Default::default()
    };
    assert_eq!(props.pixel_count(), 1920 * 1080);
}

#[test]
fn raw_size_estimate() {
    let props = ImageProperties {
        width: 100,
        height: 100,
        color_mode: ColorMode::Rgb,
        bit_depth: 8,
        ..Default::default()
    };
    // 100x100 RGB 8-bit = 10000 pixels * 3 bytes = 30000 bytes
    assert_eq!(props.raw_size_estimate(), 30000);

    let props = ImageProperties {
        width: 100,
        height: 100,
        color_mode: ColorMode::Rgba,
        bit_depth: 8,
        ..Default::default()
    };
    // 100x100 RGBA 8-bit = 10000 pixels * 4 bytes = 40000 bytes
    assert_eq!(props.raw_size_estimate(), 40000);
}

#[test]
fn icc_profile_creation() {
    use ntparser_core::ICCProfile;

    let mut profile = ICCProfile::new("adobe_rgb");
    assert_eq!(profile.id, "adobe_rgb");
    assert_eq!(profile.description, None);

    profile.description = Some("Adobe RGB (1998)".to_string());
    profile.color_space = Some("RGB".to_string());

    assert!(!profile.is_printer_profile());
    assert!(profile.is_working_space());
}