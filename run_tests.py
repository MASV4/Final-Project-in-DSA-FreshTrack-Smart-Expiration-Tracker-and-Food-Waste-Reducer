import subprocess, sys
r = subprocess.run([sys.executable, "-m", "pytest", "tests/test_icons.py", "-v", "--tb=short", "--no-header", "-q"], capture_output=True, text=True, cwd=r"c:\Users\MYK\OneDrive\Documents\freshtrack\FreshTrack")
print(r.stdout[-3000:])
if r.returncode != 0:
    print("STDERR:", r.stderr[-500:])
