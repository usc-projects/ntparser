//! Image format detection and properties.

use std::fmt;
use std::path::Path;

/// Supported image formats.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum ImageFormat {
    /// JPEG/JPG format
    Jpeg,
    /// PNG format
    Png,
    /// GIF format
    Gif,
    /// BMP format
    Bmp,
    /// WebP format
    WebP,
    /// TIFF format
    Tiff,
    /// TIFF with extension
    TiffExtension,
    /// Unknown or unsupported format
    Unknown,
}

impl fmt::Display for ImageFormat {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ImageFormat::Jpeg => write!(f, "JPEG"),
            ImageFormat::Png => write!(f, "PNG"),
            ImageFormat::Gif => write!(f, "GIF"),
            ImageFormat::Bmp => write!(f, "BMP"),
            ImageFormat::WebP => write!(f, "WebP"),
            ImageFormat::Tiff => write!(f, "TIFF"),
            ImageFormat::TiffExtension => write!(f, "TIFF"),
            ImageFormat::Unknown => write!(f, "Unknown"),
        }
    }
}

impl ImageFormat {
    /// Detect format from file extension.
    pub fn from_extension(ext: &str) -> Self {
        match ext.to_ascii_lowercase().as_str() {
            "jpg" | "jpeg" => ImageFormat::Jpeg,
            "png" => ImageFormat::Png,
            "gif" => ImageFormat::Gif,
            "bmp" => ImageFormat::Bmp,
            "webp" => ImageFormat::WebP,
            "tif" | "tiff" => ImageFormat::Tiff,
            _ => ImageFormat::Unknown,
        }
    }

    /// Detect format from file path.
    pub fn from_path(path: impl AsRef<Path>) -> Self {
        let path = path.as_ref();
        path.extension()
            .and_then(|ext| ext.to_str())
            .map(Self::from_extension)
            .unwrap_or(ImageFormat::Unknown)
    }

    /// Check if this format supports animation.
    pub fn is_animated(&self) -> bool {
        matches!(
            self,
            ImageFormat::Gif | ImageFormat::WebP | ImageFormat::Tiff
        )
    }

    /// Check if this format can have alpha channel.
    pub fn has_alpha(&self) -> bool {
        matches!(
            self,
            ImageFormat::Png | ImageFormat::WebP | ImageFormat::Gif | ImageFormat::Tiff
        )
    }

    /// Check if this format supports 16-bit depth.
    pub fn supports_16bit(&self) -> bool {
        matches!(self, ImageFormat::Png | ImageFormat::Tiff)
    }
}

/// Color mode of an image.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum ColorMode {
    /// Grayscale (1 channel)
    Grayscale,
    /// RGB (3 channels)
    Rgb,
    /// RGBA (4 channels, with alpha)
    Rgba,
    /// CMYK (4 channels)
    Cmyk,
    /// Palette/Indexed (1 byte per pixel, palette-based)
    Palette,
    /// Grayscale with alpha
    GrayscaleAlpha,
    /// Unknown color mode
    Unknown,
}

impl fmt::Display for ColorMode {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ColorMode::Grayscale => write!(f, "Grayscale"),
            ColorMode::Rgb => write!(f, "RGB"),
            ColorMode::Rgba => write!(f, "RGBA"),
            ColorMode::Cmyk => write!(f, "CMYK"),
            ColorMode::Palette => write!(f, "Palette"),
            ColorMode::GrayscaleAlpha => write!(f, "Grayscale+Alpha"),
            ColorMode::Unknown => write!(f, "Unknown"),
        }
    }
}

/// Transparency information.
#[derive(Debug, Clone, Copy, PartialEq, Eq, serde::Deserialize, serde::Serialize)]
pub enum Transparency {
    /// No transparency.
    None,
    /// Simple alpha channel (fully opaque or transparent).
    Binary,
    /// Full alpha channel (256 levels of transparency).
    Full,
    /// Transparency via separate mask.
    Mask,
}

impl fmt::Display for Transparency {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Transparency::None => write!(f, "None"),
            Transparency::Binary => write!(f, "Binary"),
            Transparency::Full => write!(f, "Full"),
            Transparency::Mask => write!(f, "Mask"),
        }
    }
}

/// Properties of an image file.
#[derive(Debug, Clone, PartialEq, serde::Deserialize, serde::Serialize)]
pub struct ImageProperties {
    /// Image format.
    pub format: ImageFormat,
    /// Width in pixels.
    pub width: u32,
    /// Height in pixels.
    pub height: u32,
    /// Color mode.
    pub color_mode: ColorMode,
    /// Transparency type.
    pub transparency: Transparency,
    /// Bit depth (1, 8, 16, 24, 32, etc.).
    pub bit_depth: u8,
    /// Whether the image is animated.
    pub is_animated: bool,
    /// Whether the image has an ICC profile.
    pub has_icc_profile: bool,
}

impl ImageProperties {
    /// Check if the image is effectively monochrome (all pixels are grayscale).
    pub fn is_monochrome(&self) -> bool {
        matches!(
            self.color_mode,
            ColorMode::Grayscale | ColorMode::GrayscaleAlpha
        ) && self.bit_depth <= 8
    }

    /// Check if the image has useful alpha channel data.
    /// "Useful" means not fully opaque and not fully transparent.
    pub fn has_useful_alpha(&self) -> bool {
        matches!(self.transparency, Transparency::Full | Transparency::Mask)
    }

    /// Check if this is a lossless format.
    pub fn is_lossless(&self) -> bool {
        matches!(
            self.format,
            ImageFormat::Png | ImageFormat::Gif | ImageFormat::Tiff
        )
    }

    /// Get the total number of pixels.
    pub fn pixel_count(&self) -> u64 {
        (self.width as u64) * (self.height as u64)
    }

    /// Get the total size in memory assuming raw pixel data.
    /// Does not account for compression or palette efficiency.
    pub fn raw_size_estimate(&self) -> u64 {
        let channels = match self.color_mode {
            ColorMode::Grayscale => 1,
            ColorMode::Rgb => 3,
            ColorMode::Rgba | ColorMode::GrayscaleAlpha => 4,
            ColorMode::Cmyk => 4,
            ColorMode::Palette => 1,
            ColorMode::Unknown => 1,
        };
        let bytes_per_pixel = channels * (self.bit_depth as usize / 8).max(1);
        self.pixel_count() * bytes_per_pixel as u64
    }
}

impl Default for ImageProperties {
    fn default() -> Self {
        Self {
            format: ImageFormat::Unknown,
            width: 0,
            height: 0,
            color_mode: ColorMode::Unknown,
            transparency: Transparency::None,
            bit_depth: 8,
            is_animated: false,
            has_icc_profile: false,
        }
    }
}
