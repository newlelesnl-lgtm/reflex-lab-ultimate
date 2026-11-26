"""One ongoing CPU task per AI scene; all pygame calls stay on main thread."""
from concurrent.futures import ThreadPoolExecutor

class ThinkingTask:
    def __init__(self):
        self.pool = ThreadPoolExecutor(max_workers=1,thread_name_prefix='ReflexAI')
        self.future = None
        self.token = 0
        self.closed = False

    def submit(self,fn,*args):
        if self.closed or self.future is not None:
            return False
        self.future=self.pool.submit(fn,*args)
        return True

    def poll(self):
        if self.future is None or not self.future.done():
            return None
        task=self.future
        self.future=None
        try:
            return ('ok', task.result())
        except Exception as exc:
            return ('error',str(exc))

    def invalidate(self):
        # A running job cannot be terminated safely; its result is discarded.
        self.token += 1
        if self.future and self.future.cancel():
            self.future=None

    def close(self):
        self.closed=True
        self.invalidate()
        self.pool.shutdown(wait=False,cancel_futures=True)
