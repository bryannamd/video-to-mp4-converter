#!/usr/bin/env python3
"""Video converter script - converts non-mp4 videos to mp4 format."""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set

TARGET_EXTENSIONS: Set[str] = {'.3gp', '.mov', '.avi', '.mts', '.wmv'}
FFMPEG_CMD = os.environ.get('FFMPEG_CMD', 'ffmpeg')
FFMPEG_OPTS = ['-c:v', 'libx264', '-c:a', 'aac', '-movflags', '+faststart', '-y']
LOG_FILE = Path(__file__).parent / 'conversion_log.json'


def find_video_files(directory: Path) -> List[Path]:
    """Find all video files with target extensions (case-insensitive, recursive)."""
    found: List[Path] = []
    for path in directory.rglob('*'):
        if path.is_file() and path.suffix.lower() in TARGET_EXTENSIONS:
            found.append(path)
    return sorted(found)


def load_log() -> Dict:
    """Load existing conversion log from JSON file."""
    if LOG_FILE.exists():
        try:
            with open(LOG_FILE, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_log(log: Dict) -> None:
    """Save conversion log to JSON file."""
    try:
        with open(LOG_FILE, 'w') as f:
            json.dump(log, f, indent=2, default=str)
    except OSError as e:
        print(f"  [WARNING] Could not save log: {e}", file=sys.stderr)


def convert_video(
    input_path: Path,
    output_path: Path,
    verbose: bool = False,
) -> bool:
    """
    Convert a single video file to mp4 using ffmpeg.

    Returns True on success, False on failure.
    """
    cmd = [
        FFMPEG_CMD,
        '-i', str(input_path),
        *FFMPEG_OPTS,
        str(output_path),
    ]

    if verbose:
        print(f"  CMD: {' '.join(cmd)}")

    try:
        result = subprocess.run(
            cmd,
            capture_output=not verbose,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            if not verbose and result.stderr:
                lines = result.stderr.strip().splitlines()
                for line in lines[-5:]:
                    print(f"  [ffmpeg] {line}", file=sys.stderr)
            return False
        return True
    except FileNotFoundError:
        print(
            f"  [ERROR] ffmpeg not found at {FFMPEG_CMD}. "
            "Install via: brew install ffmpeg",
            file=sys.stderr,
        )
        return False
    except OSError as e:
        print(f"  [ERROR] OS error running ffmpeg: {e}", file=sys.stderr)
        return False


def confirm(prompt: str) -> bool:
    """Prompt user for yes/no confirmation."""
    while True:
        answer = input(f"{prompt} [y/N]: ").strip().lower()
        if answer in ('y', 'yes'):
            return True
        if answer in ('', 'n', 'no'):
            return False


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Convert non-mp4 videos to mp4 format using ffmpeg.',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Dry-run on default directory
  %(prog)s --dry-run                # Preview what would be converted
  %(prog)s --target-dir /my/videos  # Convert videos in custom directory
  %(prog)s --delete-original        # Delete originals after successful conversion
  %(prog)s --verbose                # Show ffmpeg output
        """,
    )
    parser.add_argument(
        '--target-dir',
        default='.',
        help='Directory to search for videos (default: current directory)',
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview what would be converted without actually converting',
    )
    parser.add_argument(
        '--delete-original',
        action='store_true',
        help='Delete original file after successful conversion',
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Show ffmpeg output and detailed progress',
    )
    args = parser.parse_args()

    target_dir = Path(args.target_dir)
    if not target_dir.exists():
        print(f"[ERROR] Target directory does not exist: {target_dir}", file=sys.stderr)
        return 1
    if not target_dir.is_dir():
        print(f"[ERROR] Target path is not a directory: {target_dir}", file=sys.stderr)
        return 1

    print(f"Scanning: {target_dir}")
    video_files = find_video_files(target_dir)

    if not video_files:
        print("No video files found to convert.")
        return 0

    print(f"Found {len(video_files)} video file(s) to process.\n")

    if args.dry_run:
        print("=== DRY RUN MODE (no files will be converted) ===\n")

    log = load_log()

    stats: Dict[str, int] = {
        'total': len(video_files),
        'converted': 0,
        'skipped': 0,
        'failed': 0,
        'already_exists': 0,
    }

    for idx, input_path in enumerate(video_files, start=1):
        output_path = input_path.with_suffix('.mp4')
        rel_input = input_path.relative_to(target_dir) if input_path.is_relative_to(target_dir) else input_path
        rel_output = output_path.relative_to(target_dir) if output_path.is_relative_to(target_dir) else output_path

        print(f"[{idx}/{stats['total']}] {rel_input}")

        if output_path.exists():
            print(f"  -> SKIP: {rel_output} already exists")
            stats['already_exists'] += 1
            stats['skipped'] += 1
            continue

        if args.dry_run:
            print(f"  -> WOULD CONVERT to: {rel_output}")
            if args.delete_original:
                print(f"  -> WOULD DELETE original: {rel_input}")
            stats['converted'] += 1
            continue

        print(f"  -> Converting to: {rel_output} ...", end='', flush=True)
        success = convert_video(input_path, output_path, verbose=args.verbose)

        if success:
            print(" DONE")
            stats['converted'] += 1

            log[str(input_path)] = {
                'output': str(output_path),
                'converted_at': datetime.now().isoformat(),
                'original_deleted': False,
            }

            if args.delete_original:
                try:
                    input_path.unlink()
                    log[str(input_path)]['original_deleted'] = True
                    if args.verbose:
                        print(f"  -> Deleted original: {rel_input}")
                except OSError as e:
                    print(
                        f"  [WARNING] Could not delete original {rel_input}: {e}",
                        file=sys.stderr,
                    )
        else:
            print(" FAILED")
            stats['failed'] += 1
            if output_path.exists():
                try:
                    output_path.unlink()
                    if args.verbose:
                        print(f"  -> Removed partial output: {rel_output}")
                except OSError:
                    pass
            log[str(input_path)] = {
                'output': str(output_path),
                'failed_at': datetime.now().isoformat(),
                'error': 'ffmpeg returned non-zero exit code',
            }

    if not args.dry_run:
        save_log(log)

    print()
    print("=" * 50)
    print("SUMMARY")
    print("=" * 50)
    print(f"  Total found    : {stats['total']}")
    if args.dry_run:
        print(f"  Would convert  : {stats['converted']}")
        print(f"  Would skip     : {stats['skipped']} (mp4 already exists)")
    else:
        print(f"  Converted      : {stats['converted']}")
        print(f"  Skipped        : {stats['skipped']} (mp4 already exists)")
        print(f"  Failed         : {stats['failed']}")
        if not args.dry_run:
            print(f"  Log saved to   : {LOG_FILE}")

    return 0 if stats['failed'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
