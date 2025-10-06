#!/usr/bin/env python3
"""
Smallest Zip - A brute force compression optimizer

This tool tries various compression methods (gzip, zip, bzip2, xz, 7z) with
different flag combinations to find the method that produces the smallest output.
"""

import os
import sys
import argparse
import subprocess
import tempfile
import shutil
from pathlib import Path
import time


class CompressionOptimizer:
    def __init__(self, input_folder, output_file="output.zip", verbose=False, timeout=300):
        self.input_folder = Path(input_folder).resolve()
        self.output_file = Path(output_file).resolve()
        self.verbose = verbose
        self.timeout = timeout  # timeout in seconds, None to disable
        self.best_size = float('inf')
        self.best_method = None
        self.temp_dir = None

        if not self.input_folder.exists():
            raise FileNotFoundError(
                f"Input folder '{input_folder}' does not exist")

        if not self.input_folder.is_dir():
            raise NotADirectoryError(f"'{input_folder}' is not a directory")

    def log(self, message):
        """Print message if verbose mode is enabled"""
        if self.verbose:
            print(f"[INFO] {message}")

    def setup_temp_dir(self):
        """Create temporary directory for compression tests"""
        self.temp_dir = tempfile.mkdtemp(prefix="smallest_zip_")
        self.log(f"Created temporary directory: {self.temp_dir}")

    def cleanup_temp_dir(self):
        """Clean up temporary directory"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
            self.log(f"Cleaned up temporary directory: {self.temp_dir}")

    def get_file_size(self, file_path):
        """Get file size in bytes"""
        return os.path.getsize(file_path)

    def test_compression(self, method_name, command, output_file):
        """Test a compression method and update best if smaller"""
        try:
            self.log(f"Testing: {method_name}")
            self.log(f"Command: {' '.join(command)}")

            # Run compression command
            result = subprocess.run(
                command,
                cwd=self.temp_dir,
                capture_output=True,
                text=True,
                timeout=self.timeout  # configurable timeout
            )

            if result.returncode != 0:
                self.log(f"Failed: {method_name} - {result.stderr.strip()}")
                return False

            if not os.path.exists(output_file):
                self.log(f"Failed: {method_name} - Output file not created")
                return False

            size = self.get_file_size(output_file)
            self.log(f"Size: {size:,} bytes")

            # Check if this is the best compression so far
            if size < self.best_size:
                self.log(
                    f"New best! {method_name}: {size:,} bytes (was {self.best_size:,})")

                # Remove old best file if it exists
                if self.output_file.exists():
                    os.remove(self.output_file)

                # Copy new best to output location
                shutil.copy2(output_file, self.output_file)

                self.best_size = size
                self.best_method = method_name

                # Remove the temp file since we copied it
                os.remove(output_file)
                return True
            else:
                # Remove the larger file
                os.remove(output_file)
                self.log(
                    f"Removed larger file: {size:,} bytes > {self.best_size:,} bytes")
                return False

        except subprocess.TimeoutExpired:
            self.log(f"Timeout: {method_name}")
            return False
        except Exception as e:
            self.log(f"Error: {method_name} - {str(e)}")
            return False

    def test_gzip_variants(self):
        """Test gzip compression with various flags"""
        methods = []

        # Create tar archive first
        tar_file = os.path.join(self.temp_dir, "archive.tar")
        tar_cmd = ["tar", "-cf", tar_file, "-C",
                   str(self.input_folder.parent), self.input_folder.name]

        try:
            subprocess.run(tar_cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError:
            self.log("Failed to create tar archive for gzip testing")
            return methods

        # Test different gzip compression levels
        for level in range(1, 10):
            output_file = os.path.join(
                self.temp_dir, f"test_gzip_{level}.tar.gz")
            cmd = ["gzip", f"-{level}", "-c", tar_file]

            # Redirect output to file
            try:
                with open(output_file, 'wb') as f:
                    subprocess.run(cmd, stdout=f, check=True)
                methods.append((f"gzip -{level}", None, output_file))
            except subprocess.CalledProcessError:
                continue

        # Clean up tar file
        if os.path.exists(tar_file):
            os.remove(tar_file)

        return methods

    def test_zip_variants(self):
        """Test zip compression with various flags"""
        methods = []

        # Test different compression levels and methods
        compression_levels = range(0, 10)  # 0-9
        compression_methods = [
            ("stored", ["-Z", "store"]),
            ("deflated", ["-Z", "deflate"]),
            ("bzip2", ["-Z", "bzip2"]),
        ]

        for level in compression_levels:
            for method_name, method_flags in compression_methods:
                output_file = os.path.join(
                    self.temp_dir, f"test_zip_{method_name}_{level}.zip")
                cmd = ["zip", "-r", f"-{level}"] + method_flags + \
                    [output_file, str(self.input_folder)]
                methods.append(
                    (f"zip -{level} {method_name}", cmd, output_file))

        # Test with additional flags
        extra_flags = [
            (["-9", "-X"], "max_compression_no_extra"),
            (["-9", "-j"], "max_compression_junk_paths"),
            (["-9", "-o"], "max_compression_latest_time"),
        ]

        for flags, desc in extra_flags:
            output_file = os.path.join(self.temp_dir, f"test_zip_{desc}.zip")
            cmd = ["zip", "-r"] + flags + [output_file, str(self.input_folder)]
            methods.append((f"zip {' '.join(flags)}", cmd, output_file))

        return methods

    def test_bzip2_variants(self):
        """Test bzip2 compression with various flags"""
        methods = []

        # Create tar archive first
        tar_file = os.path.join(self.temp_dir, "archive.tar")
        tar_cmd = ["tar", "-cf", tar_file, "-C",
                   str(self.input_folder.parent), self.input_folder.name]

        try:
            subprocess.run(tar_cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError:
            self.log("Failed to create tar archive for bzip2 testing")
            return methods

        # Test different bzip2 compression levels
        for level in range(1, 10):
            output_file = os.path.join(
                self.temp_dir, f"test_bzip2_{level}.tar.bz2")
            cmd = ["bzip2", f"-{level}", "-c", tar_file]

            try:
                with open(output_file, 'wb') as f:
                    subprocess.run(cmd, stdout=f, check=True)
                methods.append((f"bzip2 -{level}", None, output_file))
            except subprocess.CalledProcessError:
                continue

        # Clean up tar file
        if os.path.exists(tar_file):
            os.remove(tar_file)

        return methods

    def test_xz_variants(self):
        """Test xz compression with various flags"""
        methods = []

        # Create tar archive first
        tar_file = os.path.join(self.temp_dir, "archive.tar")
        tar_cmd = ["tar", "-cf", tar_file, "-C",
                   str(self.input_folder.parent), self.input_folder.name]

        try:
            subprocess.run(tar_cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError:
            self.log("Failed to create tar archive for xz testing")
            return methods

        # Test different xz compression levels and presets
        for level in range(0, 10):
            output_file = os.path.join(
                self.temp_dir, f"test_xz_{level}.tar.xz")
            cmd = ["xz", f"-{level}", "-c", tar_file]

            try:
                with open(output_file, 'wb') as f:
                    subprocess.run(cmd, stdout=f, check=True)
                methods.append((f"xz -{level}", None, output_file))
            except subprocess.CalledProcessError:
                continue

        # Test extreme compression
        output_file = os.path.join(self.temp_dir, "test_xz_extreme.tar.xz")
        cmd = ["xz", "-9", "-e", "-c", tar_file]
        try:
            with open(output_file, 'wb') as f:
                subprocess.run(cmd, stdout=f, check=True)
            methods.append(("xz -9 -e (extreme)", None, output_file))
        except subprocess.CalledProcessError:
            pass

        # Clean up tar file
        if os.path.exists(tar_file):
            os.remove(tar_file)

        return methods

    def test_7z_variants(self):
        """Test 7z compression with various flags"""
        methods = []

        # Test different compression levels
        for level in range(0, 10):
            output_file = os.path.join(self.temp_dir, f"test_7z_{level}.7z")
            cmd = ["7z", "a", f"-mx={level}",
                   output_file, str(self.input_folder)]
            methods.append((f"7z -mx={level}", cmd, output_file))

        # Test different compression methods
        compression_methods = [
            ("LZMA", "0"),
            ("LZMA2", "1"),
            ("PPMd", "2"),
            ("BZip2", "3"),
            ("Deflate", "4"),
            ("Delta", "5"),
            ("BCJ", "6"),
            ("BCJ2", "7"),
        ]

        for method_name, method_id in compression_methods:
            output_file = os.path.join(
                self.temp_dir, f"test_7z_{method_name}.7z")
            cmd = ["7z", "a", f"-m0={method_id}", "-mx=9",
                   output_file, str(self.input_folder)]
            methods.append((f"7z {method_name} max", cmd, output_file))

        # Test ultra compression
        output_file = os.path.join(self.temp_dir, "test_7z_ultra.7z")
        cmd = ["7z", "a", "-mx=9", "-md=32m", "-mfb=64",
               "-ms=on", output_file, str(self.input_folder)]
        methods.append(("7z ultra", cmd, output_file))

        return methods

    def check_dependencies(self):
        """Check if required compression tools are available"""
        tools = ["gzip", "zip", "bzip2", "xz", "7z", "tar"]
        missing = []
        self.available_tools = []  # Store which tools are available

        for tool in tools:
            try:
                if tool == "7z":
                    # 7z doesn't support --version, just run it without args
                    result = subprocess.run(
                        [tool], capture_output=True, check=False)
                    # 7z exits with code 0 when showing help
                    if result.returncode == 0:
                        self.available_tools.append(tool)
                    else:
                        missing.append(tool)
                else:
                    subprocess.run([tool, "--version"],
                                   capture_output=True, check=True)
                    self.available_tools.append(tool)
            except (subprocess.CalledProcessError, FileNotFoundError):
                missing.append(tool)

        if missing:
            print(f"Warning: Missing compression tools: {', '.join(missing)}")
            print("Some compression methods will be skipped.")

        # Return True if at least some tools are available
        return len(missing) < len(tools)

    def optimize(self):
        """Run the optimization process"""
        print(f"Optimizing compression for: {self.input_folder}")
        print(f"Output file: {self.output_file}")

        if self.verbose:
            if self.timeout is None:
                self.log("Timeout: disabled")
            else:
                self.log(f"Timeout: {self.timeout} seconds")

        if not self.check_dependencies():
            print("Error: No compression tools found!")
            return False

        self.setup_temp_dir()

        try:
            start_time = time.time()
            total_tests = 0
            successful_tests = 0

            # Test all compression methods (only if tools are available)
            all_test_methods = [
                ("gzip", self.test_gzip_variants, ["gzip", "tar"]),
                ("zip", self.test_zip_variants, ["zip"]),
                ("bzip2", self.test_bzip2_variants, ["bzip2", "tar"]),
                ("xz", self.test_xz_variants, ["xz", "tar"]),
                ("7z", self.test_7z_variants, ["7z"]),
            ]

            # Filter to only test methods where all required tools are available
            test_methods = []
            for method_type, method_func, required_tools in all_test_methods:
                if all(tool in self.available_tools for tool in required_tools):
                    test_methods.append((method_type, method_func))
                else:
                    self.log(
                        f"Skipping {method_type} variants - missing required tools: {required_tools}")

            for method_type, method_func in test_methods:
                print(f"\nTesting {method_type} variants...")

                try:
                    variants = method_func()
                    for method_name, command, output_file in variants:
                        total_tests += 1
                        if command:  # Some methods handle compression internally
                            if self.test_compression(method_name, command, output_file):
                                successful_tests += 1
                        else:  # File was already created by the variant function
                            if os.path.exists(output_file):
                                size = self.get_file_size(output_file)
                                self.log(
                                    f"Testing: {method_name}, Size: {size:,} bytes")

                                if size < self.best_size:
                                    self.log(
                                        f"New best! {method_name}: {size:,} bytes")

                                    if self.output_file.exists():
                                        os.remove(self.output_file)

                                    shutil.copy2(output_file, self.output_file)
                                    self.best_size = size
                                    self.best_method = method_name
                                    successful_tests += 1

                                os.remove(output_file)

                except Exception as e:
                    self.log(f"Error testing {method_type}: {str(e)}")

            end_time = time.time()
            duration = end_time - start_time

            # Print results
            print(f"\n{'='*60}")
            print("OPTIMIZATION COMPLETE")
            print(f"{'='*60}")
            print(f"Total tests run: {total_tests}")
            print(f"Successful compressions: {successful_tests}")
            print(f"Time taken: {duration:.2f} seconds")

            if self.best_method:
                print(f"Best method: {self.best_method}")
                print(f"Final size: {self.best_size:,} bytes")
                print(f"Output file: {self.output_file}")

                # Calculate original size for comparison
                original_size = sum(
                    os.path.getsize(os.path.join(dirpath, filename))
                    for dirpath, dirnames, filenames in os.walk(self.input_folder)
                    for filename in filenames
                )

                if original_size > 0:
                    compression_ratio = (
                        1 - self.best_size / original_size) * 100
                    print(f"Original size: {original_size:,} bytes")
                    print(f"Compression ratio: {compression_ratio:.2f}%")

                return True
            else:
                print("No successful compressions found!")
                return False

        finally:
            self.cleanup_temp_dir()


def main():
    parser = argparse.ArgumentParser(
        description="Find the compression method that produces the smallest output",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s /path/to/folder
  %(prog)s /path/to/folder -o myarchive.zip -v
  %(prog)s documents --output backup.7z --verbose
  %(prog)s /path/to/folder --timeout 600  # 10 minute timeout
  %(prog)s /path/to/folder --timeout 0    # disable timeout
        """
    )

    parser.add_argument(
        "folder",
        help="Folder to compress"
    )

    parser.add_argument(
        "-o", "--output",
        default="output.zip",
        help="Output file name (default: output.zip)"
    )

    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable verbose output"
    )

    parser.add_argument(
        "-t", "--timeout",
        type=int,
        default=300,
        help="Timeout in seconds for each compression attempt (default: 300, use 0 to disable)"
    )

    args = parser.parse_args()

    try:
        # Convert timeout of 0 to None (disable timeout)
        timeout = None if args.timeout == 0 else args.timeout

        optimizer = CompressionOptimizer(
            input_folder=args.folder,
            output_file=args.output,
            verbose=args.verbose,
            timeout=timeout
        )

        success = optimizer.optimize()
        sys.exit(0 if success else 1)

    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
