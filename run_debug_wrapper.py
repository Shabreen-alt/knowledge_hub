import subprocess
import os
import sys

cmd = ["py", "auto_updater.py", "--once"]
print(f"Running: {' '.join(cmd)}")

try:
    process = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding='utf-8'
    )
    
    stdout, stderr = process.communicate(timeout=60)
    print("--- STDOUT ---")
    print(stdout)
    print("--- STDERR ---")
    print(stderr)
    print(f"Exit Code: {process.returncode}")
    
except subprocess.TimeoutExpired:
    process.kill()
    print("Process timed out and was killed.")
except Exception as e:
    print(f"Wrapper Error: {e}")
