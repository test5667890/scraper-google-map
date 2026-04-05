import threading
import uuid
from datetime import datetime

# Global in-memory task store
task_store = {}
task_store_lock = threading.Lock()   # Thread-safe writes

# Global scraper lock
scraper_running = False
scraper_lock = threading.Lock()

class TaskStatus:
    PENDING   = 'pending'
    RUNNING   = 'running'
    COMPLETED = 'completed'
    FAILED    = 'failed'

class Task:
    def __init__(self, task_id, name, status, progress=0, message='', result=None, error=None, started_at=None, finished_at=None, logs=None):
        self.task_id = task_id
        self.name = name
        self.status = status
        self.progress = progress
        self.message = message
        self.result = result
        self.error = error
        self.started_at = started_at or datetime.now()
        self.finished_at = finished_at
        self.logs = logs or []

def create_task(name):
    task_id = str(uuid.uuid4())
    task = Task(
        task_id=task_id,
        name=name,
        status=TaskStatus.PENDING,
        progress=0,
        message='Task queued...',
    )
    with task_store_lock:
        task_store[task_id] = task
    return task_id

def update_task(task_id, progress=None, message=None, status=None, result=None, error=None):
    with task_store_lock:
        if task_id not in task_store:
            return
        task = task_store[task_id]
        if progress is not None:
            task.progress = progress
        if message:
            task.message = message
            timestamp = datetime.now().strftime('%H:%M:%S')
            task.logs.append(f"[{timestamp}] {message}")
        if status:
            task.status = status
        if result is not None:
            task.result = result
        if error:
            task.error = error

        if status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
            task.finished_at = datetime.now()

def get_task_as_dict(task_id):
    task = task_store.get(task_id)
    if not task:
        return None
    return {
        'task_id':  task.task_id,
        'name':     task.name,
        'status':   task.status,
        'progress': task.progress,
        'message':  task.message,
        'result':   task.result,
        'error':    task.error,
        'logs':     task.logs[-50:]   # Return last 50 entries
    }

def run_in_background(func, *args, **kwargs):
    thread = threading.Thread(target=func, args=args, kwargs=kwargs)
    thread.daemon = True
    thread.start()
    return thread

def is_scraper_running():
    with scraper_lock:
        return scraper_running

def set_scraper_running(state: bool):
    global scraper_running
    with scraper_lock:
        scraper_running = state
