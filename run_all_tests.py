import subprocess, sys
r = subprocess.run(
    [sys.executable, "-m", "pytest", "-q", "--tb=short", "--no-header"],
    capture_output=True, text=True,
    cwd=r"c:\Users\MYK\OneDrive\Documents\freshtrack\FreshTrack"
)
print((r.stdout + r.stderr)[-4000:])
print("returncode:", r.returncode)
