#!/usr/bin/env python3
"""Add explicit Specctra trace-to-pad rules matching the KiCad 0.15-mm rule.

The original DSN and all physical copper are unchanged. This only corrects the
router import's default wire/pad matrix. Does not relax the 0.15-mm requirement.
"""
import argparse,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
s=a.input.read_text();pattern=r'(?m)^(\s*)\(clearance 150\)\s*$'
def rep(m):
 i=m.group(1)
 return i+'(clearance 150)\n'+i+'(clearance 150 (type wire_smd))\n'+i+'(clearance 150 (type wire_pin))'
s,n=re.subn(pattern,rep,s)
if n!=2:raise ValueError(f'Expected two 150-um rules, got {n}; inspect changed DSN before patching.')
a.output.write_text(s)
print(f'Patched {n} rule scopes: {a.output}')
