"""Remove this computer's folder names from the Blender file, so it can be shared. Changes no geometry or settings."""
import re, subprocess, sys
f = sys.argv[1]
raw = subprocess.run(['zstd', '-dcq', f], capture_output=True, check=True).stdout
new = re.sub(rb'/Users/[^\x00]*', lambda m: (b'//' + m.group(0).split(b'/')[-1]).ljust(len(m.group(0)), b'\0'), raw)
assert len(new) == len(raw)
if new != raw: open(f, 'wb').write(subprocess.run(['zstd', '-q', '-10', '-c'], input=new, capture_output=True, check=True).stdout)
