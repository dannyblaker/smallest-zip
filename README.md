# Smallest Zip - Compression Optimizer

A command-line tool that uses brute force to find the compression method and settings that produce the smallest output file.

## Features

- Tests multiple compression formats: gzip, zip, bzip2, xz, 7z
- Tries various compression levels and flags for each format
- Automatically keeps only the smallest result
- Provides detailed progress information in verbose mode
- Calculates compression ratios

## Requirements

The tool requires the following compression utilities to be installed:
- `gzip` (usually pre-installed on Linux/Mac)
- `zip` (usually pre-installed on Linux/Mac)
- `bzip2` (usually pre-installed on Linux/Mac)
- `xz` (usually available in package managers)
- `7z` (7-Zip command line)
- `tar` (usually pre-installed on Linux/Mac)

### Installing missing tools on Ubuntu/Debian:
```bash
sudo apt update
sudo apt install gzip zip bzip2 xz-utils p7zip-full tar
```

### Installing missing tools on CentOS/RHEL/Fedora:
```bash
sudo dnf install gzip zip bzip2 xz p7zip tar  # Fedora
sudo yum install gzip zip bzip2 xz p7zip tar  # CentOS/RHEL
```

### Installing missing tools on macOS:
```bash
brew install p7zip xz
```

## Usage

```bash
# Basic usage - compress a folder
./smallest_zip.py /path/to/folder

# Specify output filename
./smallest_zip.py /path/to/folder -o myarchive.zip

# Enable verbose mode to see detailed progress
./smallest_zip.py /path/to/folder -v

# Set custom timeout (10 minutes)
./smallest_zip.py /path/to/folder --timeout 600

# Disable timeout completely (use with caution!)
./smallest_zip.py /path/to/folder --timeout 0

# Full example with custom output, verbose mode, and custom timeout
./smallest_zip.py documents --output backup.7z --verbose --timeout 1800
```

## How it works

1. **Setup**: Creates a temporary directory for testing different compression methods
2. **Testing**: For each compression tool (gzip, zip, bzip2, xz, 7z):
   - Tries different compression levels (0-9 where applicable)
   - Tests various flags and options specific to each tool
   - Measures the resulting file size
3. **Optimization**: 
   - Keeps track of the smallest file produced so far
   - Immediately deletes larger files to save disk space
   - Updates the output file only when a smaller result is found
4. **Results**: Provides a summary including:
   - Best compression method and settings
   - Final file size and compression ratio
   - Total tests performed and time taken

## Example Output

```
Optimizing compression for: /home/user/documents
Output file: /home/user/output.zip

Testing gzip variants...
Testing zip variants...
Testing bzip2 variants...
Testing xz variants...
Testing 7z variants...

============================================================
OPTIMIZATION COMPLETE
============================================================
Total tests run: 89
Successful compressions: 67
Time taken: 45.23 seconds
Best method: 7z ultra
Final size: 2,847,392 bytes
Output file: /home/user/output.zip
Original size: 12,456,789 bytes
Compression ratio: 77.14%
```

## Options

- `folder`: The folder to compress (required)
- `-o, --output`: Output filename (default: output.zip)
- `-v, --verbose`: Enable detailed progress information
- `-t, --timeout`: Timeout in seconds for each compression attempt (default: 300, use 0 to disable)

## Notes

- The tool automatically detects which compression utilities are available
- Missing tools will result in warnings, but the script will continue with available tools
- Large folders may take considerable time to process due to the brute force approach
- **Timeout Control**: By default, each compression attempt has a 5-minute timeout to prevent hanging
  - Use `--timeout 0` to disable timeouts entirely (useful for very large datasets)
  - Use `--timeout N` to set a custom timeout in seconds
  - Disabled timeouts may cause the tool to hang indefinitely on problematic compressions
- Temporary files are automatically cleaned up, even if the script is interrupted

## Limitations

- The brute force approach can be time-consuming for large datasets
- Some compression methods may not be suitable for all file types
- The tool focuses on file size optimization, not compression/decompression speed