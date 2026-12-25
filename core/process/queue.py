import subprocess
from collections import deque


class ProcessQueue:
    """Run commands in separate processes, a limited number at a time.

    It never waits and uses no thread: `update` has to be called regularly until `is_finished`.
    """

    def __init__(self, commands, max_running, start_process=subprocess.Popen):
        """commands: (label, list of arguments) pairs. The label identifies the command in the results."""
        self.total = len(commands)
        self.succeeded = []  # Labels
        self.failed = []  # (label, reason) pairs
        self._waiting = deque(commands)
        self._running = []
        self._max_running = max_running
        self._start_process = start_process

    @property
    def done_count(self):
        return len(self.succeeded) + len(self.failed)

    @property
    def is_finished(self):
        return self.done_count == self.total

    def update(self):
        self._collect_finished_processes()
        while self._waiting and len(self._running) < self._max_running:
            self._start(*self._waiting.popleft())

    def _collect_finished_processes(self):
        still_running = []
        for label, process in self._running:
            exit_code = process.poll()
            if exit_code is None:
                still_running.append((label, process))
            elif exit_code == 0:
                self.succeeded.append(label)
            else:
                self.failed.append((label, f"exit code {exit_code}"))
        self._running = still_running

    def _start(self, label, command):
        try:
            self._running.append((label, self._start_process(command)))
        except OSError as error:
            self.failed.append((label, str(error)))
