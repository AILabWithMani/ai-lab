import re,sys
r=w=rt=wt=0
for l in open(sys.argv[1]):
    m=re.search(r'(prompt eval|\| +eval) time = +([\d.]+) ms / +(\d+) tokens',l)
    if not m: continue
    if 'prompt' in m.group(1): r+=float(m.group(2)); rt+=int(m.group(3))
    else: w+=float(m.group(2)); wt+=int(m.group(3))
print(f"read {r/60000:.1f} min {rt} tok ({rt/r*1000:.0f}/s)  write {w/60000:.1f} min {wt} tok ({wt/w*1000:.1f}/s)")
