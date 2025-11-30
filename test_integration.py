import subprocess
import time
import sys
import os
import json
import urllib.request
import urllib.parse

def run_test():
    print("Starting server...")
    server_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "main:app", "--port", "8001"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    try:
        time.sleep(10)  # Wait longer for server to start

        if server_process.poll() is not None:
            print("Server exited prematurely.")
            print("Stdout:", server_process.stdout.read().decode())
            print("Stderr:", server_process.stderr.read().decode())
            return

        print("Uploading file...")
        # We use curl for simplicity in multipart upload without requests lib
        curl_cmd = [
            "curl", 
            "-X", "POST",
            "-F", "file=@test.wav",
            "-F", "model=htdemucs_6s",
            "http://localhost:8001/upload"
        ]
        
        result = subprocess.run(curl_cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            print(f"Upload failed: {result.stderr}")
            print("Server Stdout:", server_process.stdout.read().decode())
            print("Server Stderr:", server_process.stderr.read().decode())
            return

        print(f"Upload response: {result.stdout}")
        
        # Print server stdout to check for the log message
        # We need to read non-blocking or just read what's available
        # Since we can't easily do non-blocking read here without complex logic,
        # we'll rely on the fact that the log message is printed immediately.
        # But server_process.stdout.read() will block until EOF (server stop).
        # So we won't read it here. We will read it at the end or if we stop the server.
        
        try:
            response = json.loads(result.stdout)
        except json.JSONDecodeError:
            print("Failed to decode JSON response")
            print("Server Stdout:", server_process.stdout.read().decode())
            print("Server Stderr:", server_process.stderr.read().decode())
            return

        task_id = response.get("task_id")
        
        if not task_id:
            print("No task_id returned")
            return

        print(f"Task ID: {task_id}")
        
        # Check for log file creation and content
        log_path = os.path.join("results", task_id, "progress.log")
        
        print("Waiting for processing to start...")
        for _ in range(20):
            if os.path.exists(log_path):
                break
            time.sleep(1)
            
        print("Waiting for log content...")
        for _ in range(30):
            if os.path.exists(log_path) and os.path.getsize(log_path) > 0:
                break
            time.sleep(1)

        if not os.path.exists(log_path):
            print("Log file not created")
            # Check error log
            error_log = os.path.join("results", task_id, "error.log")
            if os.path.exists(error_log):
                 with open(error_log, "r") as f:
                    print(f"Error log content: {f.read()}")
            return
        
        if os.path.getsize(log_path) == 0:
             print("Log file is empty after waiting.")
             return

        print("Log file found and has content. Checking content...")
        with open(log_path, "r") as f:
            content = f.read()
            print(f"Log content:\n{content}")
            
            if "htdemucs_6s" in content:
                print("SUCCESS: htdemucs_6s model was used.")
            else:
                print("FAILURE: htdemucs_6s model was NOT found in logs.")

    finally:
        print("Stopping server...")
        server_process.terminate()
        try:
            server_process.wait(timeout=5)
        except:
            server_process.kill()
            
        print("Server Stdout:", server_process.stdout.read().decode())
        print("Server Stderr:", server_process.stderr.read().decode())

if __name__ == "__main__":
    run_test()
