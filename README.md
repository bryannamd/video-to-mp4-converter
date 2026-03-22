# Video to MP4 Converter

## Overview
A simple Python tool to convert various video formats to MP4 using ffmpeg. It handles recursive directory scanning and ensures safe conversion.

## Features
- Recursive directory scanning
- Dry run mode for previewing conversions
- JSON logging for tracking progress
- Automatic cleanup of partial files on failure
- Preserves original filenames while updating extensions

## Requirements
- Python 3.6+
- ffmpeg

## Installation
```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt-get install ffmpeg

# Windows
# Download from https://ffmpeg.org/download.html
```

## Usage

### Basic Usage
```bash
python3 convert_videos.py --target-dir /path/to/your/videos
```

### Dry Run (Preview)
```bash
python3 convert_videos.py --target-dir /path/to/your/videos --dry-run
```

### With Original File Deletion
```bash
python3 convert_videos.py --target-dir /path/to/your/videos --delete-original
```

### Verbose Output
```bash
python3 convert_videos.py --target-dir /path/to/your/videos --verbose
```

## Supported Input Formats
- 3gp
- mov (QuickTime)
- avi
- mts (AVCHD)
- wmv

## How It Works
The tool scans the specified directory recursively for supported video files. It uses ffmpeg with the libx264 codec to re-encode videos to MP4 format.

## Options
| Option | Description |
|--------|-------------|
| --target-dir | Directory to search for videos (default: current directory) |
| --dry-run | Preview without converting |
| --delete-original | Delete original files after successful conversion |
| --verbose | Show detailed ffmpeg output |

## Safety Features
- Skips files that already have MP4 versions
- Preserves original filenames (only changes extension)
- Creates a conversion log for tracking
- Cleans up partial files on failure

## License
MIT License - See LICENSE file

## Contributing
Pull requests welcome!
