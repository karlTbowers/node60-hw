#!/usr/bin/env python3
"""mini_netlist.py FULL.net OUT.net REF [REF ...] -- a netlist holding only the named parts and the nets they are on
(on a net with more than 8 nodes, GND for one, only the named parts' own nodes). add_missing_footprints.py and
apply_netlist.py then touch nothing else: the parts the schematic has and the board does not yet (the bring-up
test points and board-ID resistors, hand-placed by the user) stay off the board, and U401's pads keep their nets."""
import re, sys
s = open(sys.argv[1]).read(); refs = set(sys.argv[3:])
i = s.find('\n\t(components'); j = s.find('\n\t(libparts'); k = s.find('\n\t(nets')
assert 0 < i < j < k
comps = s[i:j].split('\n\t\t(comp\n')
keep = [c for c in comps[1:] if re.search(r'\(ref "([^"]+)"\)', c).group(1) in refs]
assert len(keep) == len(refs), 'a named part is not in the netlist'
last = keep[-1] if keep[-1].rstrip().endswith('\n\t)') else keep[-1].rstrip() + '\n\t)'
body = comps[0] + ''.join('\n\t\t(comp\n' + c for c in keep[:-1]) + '\n\t\t(comp\n' + last
nets = s[k:].split('\n\t\t(net\n'); out = []
for n in nets[1:]:
    nodes = re.findall(r'\n\t\t\t\(node\n(?:\t\t\t\t.*\n)+?\t\t\t\)', n)
    mine = [x for x in nodes if re.search(r'\(ref "([^"]+)"\)', x).group(1) in refs]
    if not mine: continue
    head = n[:n.find('\n\t\t\t(node')]
    out.append(head + ''.join(mine if len(nodes) > 8 else nodes) + '\n\t\t)')
open(sys.argv[2], 'w').write(s[:i] + body + s[j:k] + nets[0] + ''.join('\n\t\t(net\n' + n for n in out) + '\n\t)\n)\n')
print(len(keep), 'part(s),', len(out), 'net(s)')
