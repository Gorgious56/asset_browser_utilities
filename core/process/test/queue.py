# Regression guard for: a file that could not be processed left the progress stuck, and its error was lost
# Structural cause: fixed at core/process/queue.py::ProcessQueue
from asset_browser_utilities.core.process.queue import ProcessQueue


class FakeProcess:
    exit_code = None  # Still running

    def poll(self):
        return self.exit_code


def _make_queue(labels, max_running):
    """A queue of fake processes, and the ones it started by label."""
    processes = {}

    def start_process(command):
        label = command[0]
        if label == "cannot start":
            raise FileNotFoundError(label)
        processes[label] = FakeProcess()
        return processes[label]

    return ProcessQueue([(label, [label]) for label in labels], max_running, start_process), processes


def test_no_more_than_the_maximum_run_at_the_same_time(filepath):
    queue, processes = _make_queue("abc", max_running=2)

    queue.update()
    queue.update()
    assert set(processes) == {"a", "b"}

    processes["b"].exit_code = 0
    queue.update()
    assert set(processes) == {"a", "b", "c"}
    assert not queue.is_finished


def test_failures_count_as_done_and_are_told_apart(filepath):
    queue, processes = _make_queue(["good", "cannot start", "bad"], max_running=3)

    queue.update()
    processes["good"].exit_code = 0
    processes["bad"].exit_code = 1
    queue.update()

    assert queue.is_finished
    assert queue.succeeded == ["good"]
    assert {label for label, _ in queue.failed} == {"cannot start", "bad"}
