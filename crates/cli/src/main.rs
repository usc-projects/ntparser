use std::env;
use std::ffi::OsString;
use std::path::PathBuf;

use ntparser_core::{ztx, ProjectDocument, Version};

fn print_help() {
    println!(
        "ntparser-cli {}\n\nUsage:\n  ntparser-cli --version\n  ntparser-cli project validate <file.json>\n  ntparser-cli project summary <file.json>\n  ntparser-cli ztx decode <ztx-payload>\n\nCommands:\n  project validate   Check the legacy structure marker and JSON document\n  project summary    Print counts of releases and files in a project\n  ztx decode         Decode one legacy ztx: Base64/Zlib text payload",
        Version::current()
    );
}

fn next_text_argument(
    args: &mut impl Iterator<Item = OsString>,
    description: &str,
) -> Result<String, String> {
    args.next()
        .ok_or_else(|| format!("missing {description}"))?
        .into_string()
        .map_err(|_| format!("{description} must be valid Unicode text"))
}

fn ensure_no_extra_arguments(args: &mut impl Iterator<Item = OsString>) -> Result<(), String> {
    if args.next().is_some() {
        Err("unexpected extra argument".to_owned())
    } else {
        Ok(())
    }
}

fn run() -> Result<(), String> {
    let mut args = env::args_os().skip(1);
    let Some(command) = args.next() else {
        print_help();
        return Ok(());
    };
    let command = command
        .into_string()
        .map_err(|_| "command name must be valid Unicode text".to_owned())?;

    match command.as_str() {
        "--version" | "-V" | "version" => {
            ensure_no_extra_arguments(&mut args)?;
            println!("ntparser-cli {}", Version::current());
            Ok(())
        }
        "--help" | "-h" | "help" => {
            ensure_no_extra_arguments(&mut args)?;
            print_help();
            Ok(())
        }
        "project" => {
            let action = next_text_argument(&mut args, "project action (validate or summary)")?;
            let file = PathBuf::from(
                args.next()
                    .ok_or_else(|| "missing project JSON file path".to_owned())?,
            );
            ensure_no_extra_arguments(&mut args)?;
            let display_path = file.to_string_lossy();

            match action.as_str() {
                "validate" => {
                    ProjectDocument::from_path(&file)
                        .map_err(|error| format!("{}: {error}", display_path))?;
                    println!("Valid ntparser project: {display_path}");
                    Ok(())
                }
                "summary" => {
                    let project = ProjectDocument::from_path(&file)
                        .map_err(|error| format!("{}: {error}", display_path))?;
                    let summary = project.summary();
                    println!("Project: {display_path}");
                    println!("Top-level nodes: {}", summary.top_level_nodes);
                    println!("Releases: {}", summary.releases);
                    println!("Parsed / locked releases: {}", summary.parsed_releases);
                    println!("Audio files: {}", summary.audio_files);
                    println!("Covers: {}", summary.covers);
                    println!("Artwork: {}", summary.artwork);
                    println!("Spectrums: {}", summary.spectrums);
                    println!("Text documents: {}", summary.text_documents);
                    println!("Total media files: {}", summary.total_media_files());
                    Ok(())
                }
                _ => Err(format!("unknown project action: {action}")),
            }
        }
        "ztx" => {
            let action = next_text_argument(&mut args, "ztx action (decode)")?;
            let payload = next_text_argument(&mut args, "ztx payload")?;
            ensure_no_extra_arguments(&mut args)?;

            match action.as_str() {
                "decode" => {
                    let decoded = ztx::decode(&payload)
                        .map_err(|error| format!("cannot decode ztx payload: {error}"))?;
                    print!("{decoded}");
                    Ok(())
                }
                _ => Err(format!("unknown ztx action: {action}")),
            }
        }
        _ => {
            print_help();
            Err(format!("unknown command: {command}"))
        }
    }
}

fn main() {
    if let Err(error) = run() {
        eprintln!("error: {error}");
        std::process::exit(2);
    }
}
