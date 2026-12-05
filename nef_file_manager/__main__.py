import argparse
import sys
from pathlib import Path

from .core import organize_raw_files, eject_volume, overlap_error

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Organize RAW files by date based on EXIF data",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m nef_file_manager "/path/to/source" "/path/to/target"
  python -m nef_file_manager --source "/Users/user/Pictures/Nikon Transfer 2" --target "/Users/user/Pictures/RAW"
  python -m nef_file_manager --copy "/path/to/source" "/path/to/target"
        """
    )
    
    parser.add_argument(
        "source",
        nargs="?",
        help="Source folder containing RAW files to organize"
    )
    
    parser.add_argument(
        "target", 
        nargs="?",
        help="Target folder where organized files will be moved"
    )
    
    parser.add_argument(
        "-s", "--source",
        dest="source_flag",
        help="Source folder (alternative to positional argument)"
    )
    
    parser.add_argument(
        "-t", "--target",
        dest="target_flag", 
        help="Target folder (alternative to positional argument)"
    )

    parser.add_argument(
        "-c", "--copy",
        action="store_true",
        help="Copy files instead of moving them"
    )

    parser.add_argument(
        "-e", "--eject",
        action="store_true",
        help="Eject the source volume after copying (only if it's an external volume)"
    )
    return parser


def _split_roles(args: argparse.Namespace, parser: argparse.ArgumentParser) -> tuple[str, str]:
    """Source and target strings ("" = not given): CLI-2, CLI-14."""
    # Flags fill their own role; positional folders fill the remaining roles in
    # order (source, then target). Leftovers are an error rather than a guess.
    # An empty flag counts as "not given". An empty positional still takes its
    # place in line (it means "use the default"), so `nef "$SRC" "$TGT"` with SRC
    # unset can never shift TGT into the source role.
    positionals = [p for p in (args.source, args.target) if p is not None]
    source_input = args.source_flag or (positionals.pop(0) if positionals else "")
    target_input = args.target_flag or (positionals.pop(0) if positionals else "")
    if any(positionals):
        parser.error(f"too many folders: {', '.join(repr(p) for p in positionals)} "
                     "(give at most one source and one target, as flags or positionals)")
    return source_input, target_input


def _with_default(given: str, default_name: str, role: str) -> Path:
    """The folder the user gave (~ expanded), or ~/Pictures/<default_name> (CLI-3, CLI-4)."""
    if not given:
        path = Path.home() / "Pictures" / default_name
        print(f"Using default {role} folder: {path}")
        return path
    return Path(given).expanduser()


def _existing_source(source_path: Path, source_input: str) -> Path:
    """The source, or exit 1 if it doesn't exist (CLI-5 trailing-space fallback, CLI-6)."""
    if source_path.exists():
        return source_path
    # Fallback: check if the folder exists with a trailing space (common for Nikon volumes)
    if source_input and not source_input.endswith(" "):
        alt_path = Path(source_input + " ").expanduser()
        if alt_path.exists():
            return alt_path
    print(f"Error: Source folder {repr(str(source_path))} does not exist.")
    sys.exit(1)


def _ensure_target(target_path: Path) -> None:
    """Create the target with parents if missing (CLI-7)."""
    if not target_path.exists():
        print(f"Target folder '{target_path}' does not exist. Creating it...")
        target_path.mkdir(parents=True, exist_ok=True)


def main():
    parser = _build_parser()
    args = parser.parse_args()
    source_input, target_input = _split_roles(args, parser)

    # Both defaults are announced before anything is checked
    source_path = _with_default(source_input, "Nikon Transfer 2", "source")
    target_path = _with_default(target_input, "RAW", "target")
    source_path = _existing_source(source_path, source_input)
    _ensure_target(target_path)

    # Resolve paths to handle symlinks and get absolute paths
    final_source = str(source_path.resolve())
    final_target = str(target_path.resolve())

    print(f"Source: {final_source}")
    print(f"Target: {final_target}")

    error = overlap_error(final_source, final_target)
    if error:
        print(error)
        sys.exit(1)

    result = organize_raw_files(final_source, final_target, copy_only=args.copy)

    # Eject only when everything made it off the card
    if args.eject:
        if result.complete:
            eject_volume(final_source)
        else:
            print(f"Not ejecting: {result.files_not_imported} file(s) were not imported.")

    if not result.complete:
        sys.exit(1)


if __name__ == "__main__":
    main()
