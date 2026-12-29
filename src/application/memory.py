"""Process RSS sampling for a shared-process experiment."""

import threading

import psutil


class Peak:
    def __init__(self):
        self.process = psutil.Process()
        self.stop = threading.Event()
        self.baseline = self.peak = self.process.memory_info().rss
        self.worker = threading.Thread(target=self.sample, daemon=True)
        self.worker.start()

    def sample(self):
        while not self.stop.wait(0.01):
            self.peak = max(self.peak, self.process.memory_info().rss)

    def finish(self):
        self.stop.set()
        self.worker.join()
        peak = max(self.peak, self.process.memory_info().rss)
        return {"peak_rss_mb": peak / 1e6, "delta_rss_mb": (peak - self.baseline) / 1e6}
