#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Read-only PCI eligibility candidate; never selects or loads a kernel module."""
import argparse
import collections
import json
import re
from pathlib import Path

PROTECTED = {0x0874, 0x0876, 0x087d}

def pci(value):
    if not isinstance(value, str) or not re.fullmatch(r'0x[0-9a-fA-F]{4}', value):
        raise ValueError(f'Invalid PCI ID: {value!r}')
    return int(value, 16)

def category(row):
    features = row['features']
    branch = row.get('legacybranch')
    if not isinstance(features, list) or not all(isinstance(x, str) for x in features):
        raise ValueError('Invalid feature list')
    if 'kernelopen' in features:
        if branch:
            raise ValueError('Conflicting open/legacy metadata')
        return '580-open-candidate'
    if branch == '340.xx':
        return '340-candidate'
    if not branch:
        return '580-proprietary-only-candidate'
    return 'other-legacy-candidate'

def index(data):
    entries = {}
    for row in data['chips']:
        dev = pci(row['devid'])
        if ('subvendorid' in row) != ('subdevid' in row):
            raise ValueError('Incomplete subsystem pair')
        key = (dev, pci(row['subvendorid']), pci(row['subdevid'])) if 'subdevid' in row else (dev, None, None)
        if key in entries:
            raise ValueError(f'Duplicate PCI key: {key}')
        entries[key] = category(row)
    return entries

def lookup(entries, vendor, dev, sv=None, sd=None):
    if vendor != 0x10de:
        return 'not-nvidia'
    if dev in PROTECTED:
        return '340-protected-ion'
    if (sv is None) != (sd is None):
        return 'unknown'
    if sv is not None and (dev, sv, sd) in entries:
        return entries[dev, sv, sd]
    base = entries.get((dev, None, None), 'unknown')
    # With no subsystem information, do not ignore conflicting specific rows.
    if sv is None and any(k[0] == dev and k[1] is not None and v != base for k,v in entries.items()):
        return 'unknown'
    return base

def audit(entries):
    for (dev,sv,sd), expected in entries.items():
        if dev in PROTECTED:
            assert expected == '340-candidate'
            assert lookup(entries,0x10de,dev,sv,sd) == '340-protected-ion'
        elif sv is not None:
            assert lookup(entries,0x10de,dev,sv,sd) == expected
        else:
            # Select an unused subsystem pair to test the generic rule.
            pair = next((0xffff,i) for i in range(65536) if (dev,0xffff,i) not in entries)
            assert lookup(entries,0x10de,dev,*pair) == expected
    fixture = {(1,None,None):'340-candidate',(1,2,3):'580-open-candidate',(4,5,6):'580-open-candidate'}
    assert lookup(fixture,0x10de,1,2,3) == '580-open-candidate'
    assert lookup(fixture,0x10de,1,2,4) == '340-candidate'
    assert lookup(fixture,0x10de,1) == 'unknown'
    assert lookup(fixture,0x10de,4,5,7) == 'unknown'
    assert lookup(fixture,0x10de,4) == 'unknown'
    assert lookup(fixture,0x8086,1,2,3) == 'not-nvidia'
    assert lookup(fixture,0x10de,0x0874) == '340-protected-ion'
    assert lookup(fixture,0x10de,1,2,None) == 'unknown'
    print('GPU_ELIGIBILITY_TESTS=PASS', len(entries))
    for name,count in sorted(collections.Counter(entries.values()).items()):
        print('GPU_CATEGORY',name,count,'unique_device_ids',len({k[0] for k,v in entries.items() if v==name}))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('metadata',type=Path)
    p.add_argument('--audit',action='store_true')
    p.add_argument('--emit-table',type=Path)
    p.add_argument('--query',nargs='+',metavar='PCI_ID')
    args=p.parse_args()
    entries=index(json.loads(args.metadata.read_text()))
    if args.audit: audit(entries)
    if args.emit_table:
        def fmt(x): return '-' if x is None else f'0x{x:04x}'
        lines=sorted('\t'.join([fmt(d),fmt(sv),fmt(sd),v]) for (d,sv,sd),v in entries.items())
        with args.emit_table.open('x') as out:
            out.write('\n'.join(lines)+'\n')

    if args.query:
        if len(args.query) not in (2,4): p.error('--query requires vendor device [subvendor subdevice]')
        print(lookup(entries,*map(pci,args.query)))

if __name__=='__main__': main()
