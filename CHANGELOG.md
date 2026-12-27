# Changelog

All notable user-facing changes to ntparser are documented here. Entries are
ordered from newest to oldest and use the categories defined by
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Historical version
identifiers and release dates are retained.

## [0.12.0.185] - 2026-12-27

### Added

- Added the initial native Rust project-data core, including legacy JSON
  reading and writing, project summaries and non-destructive scan merging.
- Added support for the legacy `ztx:` payload format (Base64, Zlib and UTF-8)
  and a separate CLI for project validation, summaries and payload decoding.
- Ported the UAO parameter schema, including defaults, allowed values,
  display labels and interface-action metadata.
- Added configuration default injection, radio-parameter validation and
  recovery from a valid backup.

### Fixed

- Fixed recovery from a malformed radio configuration so that all declared
  groups receive their factory defaults instead of leaving an empty schema.

## [0.12.0.182] - 2026-12-18

### Changed

- Marked this release as the first stable legacy application release
  (codename: Pochemuchka).
- Moved subsequent public updates to GitHub releases.

### Fixed

- Improved NFO detection and reduced false or incomplete document matches.

## [0.11.41.181] - 2026-11-20

### Changed

- Optimised Transmeta's JPEG metadata transfer by rewriting the metadata
  header and leaving the image data untouched.
- Made metadata file access independent of Exiv2's path handling, improving
  support for Unicode paths.
- Changed invalid-path handling so that it no longer searches parent
  directories automatically; an invalid path now produces an empty result.
- Made the application recreate a missing configuration file from factory
  defaults.

## [0.11.39.179] - 2026-10-28

### Fixed

- Fixed duplicate keyboard actions in input fields when using the English
  keyboard layout.
- Fixed regressions in parsing and metadata collection.

## [0.11.38.178] - 2026-10-26

### Added

- Added Transmeta, a utility for batch transfer of EXIF, IPTC and XMP image
  metadata.
- Added consistent keyboard shortcuts for select, copy, paste, cut, undo and
  redo across input fields.
- Added Undo and Redo support to input fields.

### Changed

- Added the pyexiv2 runtime requirement for the Transmeta functionality.
- Removed an unused PyQt5 dependency, reducing the application package size.

### Fixed

- Fixed downloader list handling and startup with an empty configuration.
- Removed CTDBID from the ARC document signature because it is not always
  present in reports.

## [0.10.26.166] - 2026-10-14

### Changed

- Separated CUE-based metadata extraction into its own processing function.
- Changed CUE index matching so that it is skipped when CUE Control is
  disabled; the rip type is then reported as `tracks`.

### Fixed

- Fixed custom downloader paths and added default path settings.
- Fixed BBCode generation regressions introduced by an earlier optimisation.

## [0.10.25.165] - 2026-10-14

### Fixed

- Fixed a regression that prevented the image uploader from working correctly.

## [0.10.24.164] - 2026-10-09

### Added

- Added Reuploader for rebuilding image lists from links hosted elsewhere.
  It preserves input order, carries already-valid host links forward and keeps
  failed downloads in their original positions with error information.
- Added a configurable temporary download directory for Reuploader.

### Changed

- Reworked image uploading with retry handling for transient network errors.
  Upload history prevents successfully uploaded images from being uploaded
  again after an interrupted session.
- Separated temporary session parameters from persistent application settings.
- Centralised structure backups for isolated image and re-upload operations.
- Added image-format conversion to the resampling configuration.

## [0.9.22.162] - 2026-09-19

### Changed

- Improved consistency of interface controls, menus and dialog handling.

## [0.9.21.161] - 2026-09-18

### Fixed

- Fixed regressions in year and bitrate aggregation.
- Normalised the ordering of stored upload history.

## [0.9.20.160] - 2026-09-15

### Changed

- Changed drag-and-drop image uploads so that they operate on an isolated
  working structure and do not automatically save or commit changes to the
  main release structure.

### Fixed

- Fixed downloader argument handling, combo-box reset behaviour, default
  structure saving and disc numbering in tracklists.

## [0.9.19.159] - 2026-09-06

### Added

- Added image upload history to prevent identical images from being uploaded
  more than once.
- Expanded the country and region flag catalogue.

### Changed

- Improved the general-purpose JSON load and save helpers.

### Fixed

- Fixed value persistence in the smart combo box.

## [0.9.18.158] - 2026-09-02

### Added

- Added the `###STOPREADING###` marker to `tags.txt`, allowing notes after the
  marker without treating them as tags.
- Added the `%sourcemain%` template tag, which outputs the main source name
  without parenthetical details.

### Changed

- Reworked `tags.txt` parsing and improved disc and release total aggregation.

### Fixed

- Fixed ICC profile application for palette-based images by converting image
  modes to compatible colour modes before processing.
- Improved document recognition and save-path validation.

## [0.9.17.157] - 2026-08-19

### Added

- Added main-window fields for country, format and source. Their values are
  used as low-priority metadata when no higher-priority source supplies them.
- Added automatic structure cleanup and automatic saving of structure and
  BBCode after Main Task and Image Task.
- Added configurable output locations for saved structures and BBCode:
  default, working directory, system temporary directory or a custom path.

### Changed

- Added keyboard navigation arrows to cascading radio-button menus.

### Fixed

- Fixed context-menu behaviour in output consoles.

## [0.9.16.156] - 2026-08-08

### Changed

- Reworked CUE matching to support releases containing a mixture of
  track-based and image-based rips, including independent bonus tracks.
- Added CUE Control to allow partial track sets when the supplied CUE files
  still match the tracks that are present.
- Changed track-number validation to check the combined sequence across all
  collected audio formats.
- Preserved source image files without recompression when they already match
  the selected output format.

### Fixed

- Improved document-type detection and empty-tag handling.
- Fixed metadata argument handling, the MUCH modifier and image transfer for
  compatible formats.
- Quoted spoiler titles for better output compatibility.

## [0.9.15.155] - 2026-07-29

### Added

- Added support for Whipper and dBpoweramp rip logs.

### Changed

- Tightened NFO detection to reduce false positives.
- Improved automatic handling of compatible image formats.

### Fixed

- Fixed duplicate document collection on repeated scans, CUE file counting
  and the MUCH template modifier.

## [0.9.13.153] - 2026-07-16

### Added

- Added Parse Control for the `parsed` flag. Processed releases are protected
  from accidental reprocessing by default; the check can be disabled when
  metadata needs to be collected again.

### Changed

- Made cascading menu items toggle open and closed when selected.

### Fixed

- Tightened NFO detection criteria.

## [0.9.11.151] - 2026-06-24

### Added

- Added Parse Control for the `parsed` flag to protect already-processed
  releases, with an option to allow deliberate reprocessing.
- Added the Yugoslavia flag to the country catalogue.

### Changed

- Made cascading menu items toggle open and closed when selected.

## [0.9.10.150] - 2026-06-11

### Fixed

- Corrected the prefilter threshold so that prefiltering is applied only when
  an image is reduced by at least 20%.

## [0.9.9.149] - 2026-06-06

### Changed

- Replaced the experimental custom resampling implementation with the
  established Lanczos and Bicubic filters.
- Reworked prefilter modes. Automatic prefiltering remains experimental.
- Rewrote natural sorting to account for path depth, names, numeric parts
  and file extensions.
- Changed the internal template modifier syntax to avoid conflicts with
  user-defined square brackets.

### Removed

- Removed the experimental custom resampling block after quality tests
  showed inconsistent results on images containing fine detail.
- Temporarily disabled NFO detection pending further work.

### Fixed

- Fixed PNG output, the handling of the final track in a tracklist and
  several image-format selection issues.

## [0.9.7.147] - 2026-05-31

### Added

- Relaxed cover-name matching so that recognised keywords may appear anywhere
  in the filename, including names such as `folder1.jpg` and `front999.jpg`.
- Added Numbering Control to allow incomplete releases without enforcing
  continuous track and disc numbering.

### Changed

- Normalised available disc numbering for tracklists, while retaining the
  stricter numbering rules required by image-based CUE releases.

## [0.9.5.145] - 2026-05-27

### Fixed

- Fixed artwork detection for collections.
- Improved the choice between image-based and track-based CUE formats in
  ambiguous single-track releases.

## [0.9.4.144] - 2026-05-07

### Added

- Added alpha-channel usefulness detection to avoid retaining an empty or
  nearly empty transparency channel when it contains no meaningful data.

### Fixed

- Fixed GIF/PNG selection for palette images and alpha-channel handling during
  ICC profile conversion.

## [0.9.3.143] - 2026-05-04

### Added

- Added NFO output for scene releases, including ANSI pseudographic decoding.

### Changed

- Displayed ordinary description text in spoilers without wrapping it in
  preformatted blocks.

## [0.9.2.142] - 2026-04-20

### Added

- Added class-based interface configuration objects with parameter
  validation.
- Added forced PNG, BMP and GIF upload formats, including conversion from
  other supported input formats.

### Changed

- Improved output-directory creation, menu visibility and main-window control
  placement.

### Fixed

- Fixed custom image presets and improved validation of manually entered paths.

## [0.9.1.141] - 2026-04-11

### Added

- Added a buffered user-information message area.

### Changed

- Reworked ICC profile conversion and colour-mode conversion for more robust
  image handling.

### Fixed

- Fixed image uploads in original-size mode and failures caused by damaged or
  invalid ICC profiles.

## [0.9.0.140] - 2026-04-02

### Fixed

- Fixed extraction and execution of custom presets.

## [0.8.8.139] - 2026-03-31

### Changed

- Unified text-document collection and extraction ordering.
- Made the custom-size control respond to keyboard focus and arrow-key changes.

### Fixed

- Fixed image reduction calculations based on target megapixels and corrected
  the image-uploader setup.

## [0.8.7.138] - 2026-03-30

### Added

- Added custom image-size expressions for the longest side, shortest side,
  width, height, average dimensions and target megapixels.
- Added a custom image-size dialog and a source-size option.

### Changed

- Renamed the automatic image-format mode to `auto` and Link Select to
  `Link Type`.
- Standardised the available image-size presets and clarified which upload
  workflows use them.

### Fixed

- Fixed RGBA-to-RGB conversion and the flickering caret in the directory field.

## [0.8.6.137] - 2026-03-26

### Changed

- Changed saved structure and BBCode filenames so that files sort in creation
  order.

### Fixed

- Made structure saving run from a guaranteed finalisation path so that the
  latest structure is preserved when a multi-step task is interrupted.

## [0.8.5.136] - 2026-03-25

### Added

- Added MP3 metadata support.
- Added the `%channels%`, `%mode%`, `%tool%` and `%profile%` tags, plus
  `%tracktotal%` and `%disctotal%` aliases.
- Added the MUCH tracklist modifier for displaying non-stereo channel
  information.

### Changed

- Added reverse ordering for disc-level technical parameters.

### Fixed

- Improved variable-bitrate reporting and made metadata extraction more
  resilient to incomplete or malformed tag data.

## [0.8.3.134] - 2026-03-22

### Added

- Added commented lines in `tags.txt` using a leading `#`.
- Added support for standard numeric tags in `tags.txt` and the `catalog`
  alias for `catalognumber`.

### Changed

- Extended path normalisation to paths supplied outside the main interface.
- Changed saved filenames to use the `structure_` and `bbcode_` prefixes.

### Fixed

- Fixed dialog rendering in the alternate theme, BBCode tracklist tag
  replacement and validation of custom tag names.

## [0.8.2.132] - 2026-03-20

### Changed

- Raised the priority of `tags.txt` values so that they can override audio
  tags and CUE metadata, including with intentionally empty values.
- Changed path recovery to search below a missing directory for a usable
  working directory.
- Moved structure and BBCode backups into the `save` directory.

### Added

- Added warnings and safeguards for invalid paths and attempts to process a
  filesystem root.

## [0.8.131] - 2026-03-15

### Added

- Added 16-bit single-channel image processing and support for additional
  grayscale and alpha colour modes.
- Added monochrome detection so that visually monochrome RGB images can be
  converted to grayscale without a visible change.
- Added experimental prefilter modes for reducing images before final
  resampling.

### Changed

- Reworked image-mode selection and palette-image handling to preserve output
  quality and transparency more reliably.

### Fixed

- Fixed folder-key replacement and missing-document handling during metadata
  collection.

## [0.8.130] - 2026-03-13

### Fixed

- Fixed the logic for detecting whether all images in a section have been
  uploaded.
- Fixed JPEG pass-through handling so that unrelated image formats do not
  enter the same no-recompression path.

## [0.8.129] - 2026-03-12

### Added

- Added support for generating a single release as a collection supplement.
- Added the collection tag `%totalreleases%`.
- Added per-disc cover tags in CUE tracklist headers and footers.

### Changed

- Saved structures using the source material's name when it represents a
  natural directory structure, or `collection` for an assembled collection.
- Saved the structure immediately after metadata collection and generated
  BBCode from a copy to protect the original structure.
- Standardised cover uploads to a fixed JPEG preset and skipped JPEG
  recompression when the input already met the output requirements.
- Changed Main Task ordering to collect metadata before uploading images.

### Fixed

- Fixed template modifier processing, collection track counts, inherited disc
  metadata, total-disc calculations and image-upload prechecks.
- Fixed BBCode generation for releases nested below the first directory level.

## [0.8.124] - 2026-03-10

### Changed

- Added SOCKS4 support to proxy detection and improved proxy configuration
  analysis.

## [0.8.123] - 2026-03-10

### Added

- Added custom album-level tags from `tags.txt`, including user-defined tags
  that are preserved in the project structure.
- Added support for custom tag definitions learned from saved project data.

### Changed

- Extended `tags.txt` to support album-level information such as source,
  format, matrix and country without adding those values to audio-file tags.

## [0.8.121] - 2026-03-09

### Added

- Added a text label to the progress bar and a distinct error state.
- Added the `%format%` metadata tag for release format information.

### Changed

- Reworked progress calculation across processing functions.

## [0.8.120] - 2026-03-07

### Added

- Added ICC colour-profile support for conversion to sRGB and sRGBA.

### Changed

- Added support for image formats with alpha channels in original-format mode.
- Improved text-file encoding detection and normalised corrected paths.

### Fixed

- Fixed image format preservation during colour conversion and placeholder
  cover placement.

## [0.8.118] - 2026-03-05

### Added

- Added support for cover filenames containing words from the parent
  directory's release or artist name.
- Added BBCode generation for assembled collections containing multiple
  root-level sections.

### Changed

- Added input-path filtering to make manually entered paths more robust.

### Fixed

- Fixed placeholder-cover insertion and related BBCode generation.

## [0.8.117] - 2026-03-05

### Changed

- Skipped metadata processing when every release is already marked as parsed.
- Reworked structure and configuration merging.
- Added deterministic filename sorting before structure assembly.

### Fixed

- Fixed BBCode generation for empty document lists and missing checker reports.
- Fixed empty release handling, tag-type detection, track/disc numbering
  reconstruction and dynamic-range labelling.

## [0.8.116] - 2026-03-03

### Removed

- Removed the legacy console mode because it no longer worked reliably after
  the uploader changes.

### Changed

- Embedded factory defaults in the application instead of distributing a
  separate `default.json` file.

### Fixed

- Fixed track and disc numbering reconstruction.

## [0.8.115] - 2026-03-02

### Added

- Added automatic detection and testing of system WinHTTP/WinINET proxies.
- Added direct, tagged, linked and preview image-link output modes.
- Added cover and spectrogram output in the technical-document section.
- Added safeguards against assigning an image-based CUE sheet to an
  incompatible release.

### Changed

- Improved handling of mixed structures containing releases with images but
  no audio, allowing those entries to be skipped where appropriate.
- Moved text-document recognition and classification into metadata
  processing.
- Made preview links for special artwork sections use full-size images as
  their targets.

### Fixed

- Fixed progress and processed-release counts when the structure contains
  previously parsed releases.
- Fixed matching of CUE files to image-based audio files and corrected
  tracklist whitespace.

## [0.7.113] - 2026-02-22

### Added

- Added an experimental image resampling module with Mitchell-based filters
  and automatic image analysis.
- Added configurable output image sizes and image-link types.
- Added proxy support for image-host connections, including HTTP, HTTPS,
  SOCKS4 and SOCKS5.

### Changed

- Restored project structure loading and saving.
- Allowed image upload from structures containing both local image paths and
  already-hosted image links.

### Fixed

- Fixed structure sorting so that track order is preserved.
- Improved grouped-tag filtering and handling of partially parsed collections.
- Improved handling of long image filenames and mixed audio/image structures.

## [0.7.112] - 2026-02-13

### Added

- Added full support for image-based `image+.cue` rips, including metadata
  read from the audio image.
- Added the `parsed` release flag to prevent metadata from being collected
  repeatedly.
- Added compressed storage of recognised text documents inside the project
  structure.
- Added the OR alternative modifier for conditional template blocks.

### Changed

- Moved document parsing and CUE-to-audio matching into metadata collection.

### Fixed

- Improved text encoding detection and tracklist line wrapping.
- Changed menu activation to mouse release for more predictable interaction.

## [0.6.110] - 2026-01-27

### Changed

- Isolated drag-and-drop image uploads from the active release structure so
  they can be used during other work without changing that structure.
- Simplified application version and icon resource handling.

### Fixed

- Fixed cascading-menu closure and image-host request parameters for
  authenticated sessions.

## [0.6.0102] - 2025-12-28

### Added

- Added experimental save and load support for release, collection and image
  structures, allowing new material to be merged into previously saved work.
- Added File, Tools and About menus for structure operations and upload
  settings.
- Added spectrogram upload and inclusion in generated release descriptions.
- Added image-size controls that reduce oversized images without enlarging
  smaller source images.
- Added factory defaults and authenticated Getapic configuration support.

### Changed

- Changed structure processing to append new material instead of clearing
  existing content automatically.
- Added explicit structure cleanup as a user-controlled operation.

## [0.5.0101] - 2025-10-30

### Added

- Added comma-separated values for the `%genre%` and `%label%` tags.
- Added the LPASS and MPASS template modifiers for conditional line handling.
- Added the IF modifier, which removes a template block when one of its tags
  has no value.

### Changed

- Standardised parameter-tag padding and sorted technical values from highest
  to lowest.

## [0.5.0100] - 2025-10-23

### Added

- Added a separate GUI launcher that starts the main application without
  leaving a console window open.
- Added application icons for the GUI and main executable.

### Changed

- Prevented GUI functions from being called in console mode.

## [0.5.0081] - 2025-10-22

### Added

- Integrated console mode into the main executable.
- Added Main Task for the complete release-preparation workflow and Image Task
  for collecting and uploading images.
- Added configurable image processing options.
- Restored progress reporting and added a watchdog for stalled top-level
  operations.

## [0.4.0080] - 2025-10-20

### Fixed

- Fixed image-upload errors that could cause the application to close.
- Added a 30-second guard to top-level operations to prevent endless waiting
  when processing becomes unresponsive.

## [0.4.0079] - 2025-10-20

### Added

- Added the first standalone console host, contparser.

### Fixed

- Fixed uploading more than ten images through the GET/POST uploader.
- Corrected malformed image-host redirects before returning the final link.

## [0.3.0077] - 2025-10-19

### Changed

- Removed pywebview and replaced the image-host integration with direct
  GET/POST requests.

### Fixed

- Fixed empty HIPARAMS output and comma-separated country values.

## [0.2.0076] - 2025-10-18

### Added

- Added automatic country-flag lookup and insertion for the `%country%` tag
  using `flags.json`.

## [0.2.0075] - 2025-10-16

### Added

- Added BBCode generation for collections and discographies.
- Added the HIPARAMS modifier for displaying high-resolution or high-bit-depth
  audio information.
- Added a second output console for generated code and links.

### Changed

- Unified common template tags and clarified where tracklist and technical
  tags can be used.
- Reworked track and disc numbering validation and regeneration.

## [0.1.0073] - 2025-10-15

### Changed

- Standardised disc-derived template tags using the `%dxxx%` naming pattern.

### Fixed

- Fixed disc-level sample-rate, bit-depth and bitrate tags.
- Fixed label and catalogue-number parsing and an error in dynamic-range log
  recognition.

## [0.1.0072] - 2025-10-14

### Added

- Added album- and track-level bitrate tags.
- Added support for splitting a combined label and catalogue value into
  separate metadata fields.

### Fixed

- Fixed file counting and progress accuracy during parsing.

## [0.1.0071] - 2025-10-13

### Fixed

- Fixed an index error caused by placeholder-cover assignment during parsing.

## [0.1.0070] - 2025-10-13

### Added

- Added track-level sample-rate and bit-depth tags.
- Added HIPARAMST and HIPARAMSTA modifiers for conditional tracklist details.

### Changed

- Reworked multi-disc tracklists and the CDHEAD/CDFOOT modifiers.
- Standardised zero-padding for disc numbering and total-disc tags.

### Fixed

- Fixed dynamic-range log recognition, artwork detection and console clipboard
  output.

## [0.1.0069] - 2025-10-13

### Added

- Added HIPARAMST and HIPARAMSTA modifiers for conditional high-resolution
  details in tracklists.
- Added the `%artwork%` tag to indicate the presence of artwork images.

## [0.1.0066] - 2025-10-12

### Added

- Added the configurable HIPARAMS block for high-resolution and high-bit-depth
  audio information.

### Fixed

- Fixed recognition of disc number, total-disc and disc-time tags.

## [0.1.0065] - 2025-10-11

### Added

- Added CueTools log support and the `front` cover-name alias.
- Added `art` and `images` directories as artwork locations.
- Added a progress bar for metadata parsing.

### Changed

- Removed the technical tag when no text documents are available.
- Set a minimum display width for total-track values.

### Fixed

- Fixed template modifier replacement and improved duplicate-error filtering.

## [0.1.0063/4] - 2025-10-10

### Fixed

- Fixed errors affecting older runtime versions and corrected recognition of
  track-based and track-based-with-CUE rips.

## [0.1.0062] - 2025-10-10

### Added

- Added template-driven BBCode generation for individual releases.
- Added cover-image upload with drag and drop.
- Added recognition of multi-disc subdirectories such as Disc, CD and Part.
- Added collection of covers, scans, artwork, spectrograms and other supported
  image formats within release directories.
- Added collection and classification of rip logs, index sheets, audio-check
  reports, CueTools logs and other supporting text documents.

### Changed

- Limited the initial release workflow to individual releases and the
  supported track-based rip formats while collection and image-based CUE
  support were still under development.

## [0.0.0014] - 2025-09-22

### Added

- Added processing for individual releases.

### Changed

- Sorted directories and files in natural order and excluded empty directories
  without FLAC files.
- Matched track and release duration rounding to foobar2000.

## [0.0.0013] - 2025-07-06

### Added

- Added separate x86 and x64 application builds.

## [0.0.0012] - 2025-07-06

### Fixed

- Fixed duplicate cover uploads to Getapic.
- Made the `.jpg` and `.jpeg` extensions interchangeable.
