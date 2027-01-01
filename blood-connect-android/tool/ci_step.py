"""Keep failure diagnostics visible in GitHub Checks and preserve exit status."""
import collections
import subprocess
import sys

command = sys.argv[1:]
recent = collections.deque(maxlen=140)
with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as process:
    for line in process.stdout:
        print(line, end='', flush=True)
        recent.append(line)
    status = process.wait()
if status:
    message = ''.join(recent)[-15000:]
    message = message.replace('%', '%25').replace('\r', '%0D').replace('\n', '%0A')
    print('::error title=Build step failed::' + message)
sys.exit(status)
