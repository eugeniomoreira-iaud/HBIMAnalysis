import pymeshlab
import sys
import io

# Capture stdout
old_stdout = sys.stdout
sys.stdout = mystdout = io.StringIO()

ms = pymeshlab.MeshSet()
ms.print_filter_list()

sys.stdout = old_stdout

# Filter output
print("Searching for filters...")
for line in mystdout.getvalue().split('\n'):
    if 'smooth' in line.lower() and 'scalar' in line.lower():
        print(line)
