"""
Watch Mode

Auto-reexecute UNI documents on file changes.
"""

import os
import time
from pathlib import Path
from typing import Callable, Optional

from uni.engine import UniEngine
from uni.llm import LLMConfig


class FileWatcher:
    """Watch files for changes."""

    def __init__(
        self,
        filepath: str,
        callback: Callable,
        interval: float = 1.0,
    ):
        self.filepath = filepath
        self.callback = callback
        self.interval = interval
        self.last_mtime = 0
        self.running = False

    def start(self):
        """Start watching."""
        self.running = True
        self.last_mtime = self._get_mtime()

        print(f"👁️  Watching {self.filepath} for changes...")
        print("Press Ctrl+C to stop\n")

        try:
            while self.running:
                current_mtime = self._get_mtime()

                if current_mtime != self.last_mtime:
                    self.last_mtime = current_mtime
                    print(f"\n📝 File changed at {time.strftime('%H:%M:%S')}")
                    self.callback()

                time.sleep(self.interval)

        except KeyboardInterrupt:
            print("\n\n👋 Stopped watching.")
            self.running = False

    def _get_mtime(self) -> float:
        """Get file modification time."""
        try:
            return os.path.getmtime(self.filepath)
        except OSError:
            return 0


class UniWatchMode:
    """Watch mode for UNI documents."""

    def __init__(
        self,
        filepath: str,
        api_key: Optional[str] = None,
        on_success: Optional[Callable] = None,
        on_error: Optional[Callable] = None,
    ):
        self.filepath = filepath
        self.api_key = api_key
        self.on_success = on_success
        self.on_error = on_error

    def run(self):
        """Run watch mode."""

        def execute_callback():
            self._execute_document()

        watcher = FileWatcher(self.filepath, execute_callback)

        # Execute once immediately
        self._execute_document()

        # Then watch for changes
        watcher.start()

    def _execute_document(self):
        """Execute the document."""
        try:
            with open(self.filepath, "r") as f:
                content = f.read()

            if not self.api_key:
                print("❌ API key required for execution")
                return

            config = LLMConfig(api_key=self.api_key)
            engine = UniEngine(config)

            parsed = engine.parse_document(content)
            engine.validate_document(parsed)
            executed = engine.execute_document(parsed)

            print("✅ Execution successful!")
            print(f"   Confidence: {executed.result.confidence.value}")
            print(
                f"   Constraints: {sum(1 for r in executed.result.constraints_report if r.status == 'pass')}/{len(executed.result.constraints_report)} passed"
            )

            if self.on_success:
                self.on_success(executed)

        except Exception as e:
            print(f"❌ Error: {e}")
            if self.on_error:
                self.on_error(e)


class BatchWatcher:
    """Watch a directory for UNI files."""

    def __init__(
        self,
        directory: str,
        api_key: Optional[str] = None,
        pattern: str = "*.uni",
    ):
        self.directory = Path(directory)
        self.api_key = api_key
        self.pattern = pattern
        self.file_mtimes: dict = {}

    def run(self):
        """Run batch watch mode."""
        print(f"👁️  Watching {self.directory} for {self.pattern} files...")
        print("Press Ctrl+C to stop\n")

        # Initial scan
        self._scan_files()

        try:
            while True:
                self._check_for_changes()
                time.sleep(1.0)
        except KeyboardInterrupt:
            print("\n\n👋 Stopped watching.")

    def _scan_files(self):
        """Scan for files and store mtimes."""
        for filepath in self.directory.glob(self.pattern):
            self.file_mtimes[filepath] = filepath.stat().st_mtime

    def _check_for_changes(self):
        """Check for file changes."""
        for filepath in self.directory.glob(self.pattern):
            if filepath not in self.file_mtimes:
                # New file
                print(f"\n🆕 New file detected: {filepath.name}")
                self.file_mtimes[filepath] = filepath.stat().st_mtime
                self._execute_file(filepath)
            else:
                # Check modification
                current_mtime = filepath.stat().st_mtime
                if current_mtime != self.file_mtimes[filepath]:
                    self.file_mtimes[filepath] = current_mtime
                    print(f"\n📝 Modified: {filepath.name}")
                    self._execute_file(filepath)

    def _execute_file(self, filepath: Path):
        """Execute a single file."""
        try:
            with open(filepath, "r") as f:
                content = f.read()

            config = LLMConfig(api_key=self.api_key)
            engine = UniEngine(config)

            parsed = engine.parse_document(content)
            engine.validate_document(parsed)
            executed = engine.execute_document(parsed)

            print(f"✅ {filepath.name}: {executed.result.confidence.value}")

        except Exception as e:
            print(f"❌ {filepath.name}: {e}")
