import subprocess
import sys

print("Running tests...", flush=True)
res = subprocess.run([sys.executable, '-m', 'unittest', '-v', 'test_rules'], capture_output=True, text=True)
with open('test_results.txt', 'w', encoding='utf-8') as f:
    f.write("STDOUT:\n")
    f.write(res.stdout)
    f.write("\nSTDERR:\n")
    f.write(res.stderr)
print("Done writing to test_results.txt")
