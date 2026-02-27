import sys
print(f"Python Executable: {sys.executable}")
try:
    import bs4
    print("[OK] bs4 is installed!")
    print(f"bs4 version: {bs4.__version__}")
except ImportError as e:
    print(f"[ERROR] bs4 is NOT installed. Error: {e}")
    sys.exit(1)
