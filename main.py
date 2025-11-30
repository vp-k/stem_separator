import os
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import List

from fastapi import FastAPI, File, UploadFile, BackgroundTasks, HTTPException, Form
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import json
import time
import threading
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

# Load config
CONFIG_FILE = Path("config.json")
DEFAULT_CONFIG = {"retention_minutes": 30, "cleanup_interval_seconds": 60}

def load_config():
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except:
            pass
    return DEFAULT_CONFIG

config = load_config()

def cleanup_old_results():
    """Background thread to clean up old results."""
    while True:
        try:
            retention_minutes = config.get("retention_minutes", 30)
            interval = config.get("cleanup_interval_seconds", 60)
            
            cutoff_time = datetime.now() - timedelta(minutes=retention_minutes)
            
            if RESULTS_DIR.exists():
                for task_dir in RESULTS_DIR.iterdir():
                    if task_dir.is_dir():
                        # Check modification time
                        mtime = datetime.fromtimestamp(task_dir.stat().st_mtime)
                        if mtime < cutoff_time:
                            print(f"Cleaning up old result: {task_dir.name}")
                            shutil.rmtree(task_dir)
                            
            time.sleep(interval)
        except Exception as e:
            print(f"Error in cleanup thread: {e}")
            time.sleep(60)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start cleanup thread
    cleanup_thread = threading.Thread(target=cleanup_old_results, daemon=True)
    cleanup_thread.start()
    print("Cleanup thread started")
    yield

app = FastAPI(lifespan=lifespan)

# Directories
UPLOAD_DIR = Path("uploads")
RESULTS_DIR = Path("results")

# Create directories if they don't exist
UPLOAD_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

# Mount static files for frontend
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/results", StaticFiles(directory="results"), name="results")

@app.get("/")
async def read_index():
    return FileResponse("static/index.html")

def run_demucs(file_path: Path, task_id: str, model: str = "htdemucs"):
    """
    Runs Demucs on the given file.
    """
    output_dir = RESULTS_DIR / task_id
    output_dir.mkdir(parents=True, exist_ok=True)
    log_file = output_dir / "progress.log"

    try:
        # Simplified command for stability first
        command = [
            "demucs",
            "-n", model,
            "-o", str(output_dir),
            str(file_path)
        ]

        print(f"Starting Demucs for {task_id}...")
        
        with open(log_file, "w") as f:
            # Run with stdout/stderr redirected to the log file
            process = subprocess.Popen(
                command, 
                stdout=f, 
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            process.wait()
        
        if process.returncode != 0:
            print(f"Demucs failed for {task_id}")
            # Rename progress log to error log or just keep it
            (output_dir / "error.log").write_text("Process failed. Check progress.log")
        else:
            print(f"Demucs finished for {task_id}")
            # Create a success marker
            (output_dir / "done").touch()

    except Exception as e:
        print(f"Exception running Demucs: {e}")
        (output_dir / "error.log").write_text(str(e))
    finally:
        # Clean up upload
        if file_path.exists():
            file_path.unlink()

@app.post("/upload")
async def upload_file(background_tasks: BackgroundTasks, file: UploadFile = File(...), model: str = Form("htdemucs")):
    task_id = str(uuid.uuid4())
    file_ext = Path(file.filename).suffix
    saved_filename = f"{task_id}{file_ext}"
    file_path = UPLOAD_DIR / saved_filename

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Start processing in background
    background_tasks.add_task(run_demucs, file_path, task_id, model)

    return {"task_id": task_id, "filename": file.filename}

@app.get("/status/{task_id}")
async def get_status(task_id: str):
    task_dir = RESULTS_DIR / task_id
    
    if not task_dir.exists():
        return JSONResponse(status_code=404, content={"status": "not_found"})

    # Read the last few lines of the log file
    log_message = ""
    log_file = task_dir / "progress.log"
    if log_file.exists():
        try:
            with open(log_file, "r") as f:
                lines = f.readlines()
                log_message = "".join(lines[-3:]) # Get last 3 lines
        except:
            pass

    if (task_dir / "error.log").exists():
        return {"status": "error", "message": (task_dir / "error.log").read_text(), "log": log_message}

    if (task_dir / "done").exists():
        # Find the model directory (it could be htdemucs or htdemucs_6s)
        # Structure: task_dir / model_name / task_id
        found_dirs = list(task_dir.glob(f"*/{task_id}"))
        
        if not found_dirs:
             return {"status": "processing", "log": log_message}

        model_dir = found_dirs[0]
        model_name = model_dir.parent.name

        stems = {}
        for stem_file in model_dir.glob("*.wav"):
            stems[stem_file.stem] = f"/results/{task_id}/{model_name}/{task_id}/{stem_file.name}"

        return {"status": "completed", "stems": stems, "log": "Completed!"}

    return {"status": "processing", "log": log_message}
