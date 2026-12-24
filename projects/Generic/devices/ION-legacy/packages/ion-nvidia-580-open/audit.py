# SPDX-License-Identifier: GPL-2.0-only
import sys,pathlib,subprocess,hashlib,collections,re
root,sym,nm,readelf=sys.argv[1:]; root=pathlib.Path(root)
names=['nvidia','nvidia-modeset','nvidia-drm','nvidia-uvm','nvidia-peermem']
mods=[root/(n+'.ko') for n in names]; failed=False
for p in mods:
    if not p.is_file(): raise SystemExit(f'Missing module: {p}')
extra=sorted(set(root.glob('*.ko'))-set(mods))
if extra: raise SystemExit(f'Unexpected modules: {extra}')
exports={}
def add(path):
    for line in path.read_text().splitlines():
        f=line.split()
        if len(f)>=4: exports.setdefault(f[1],[]).append((f[2],f[3]))
add(pathlib.Path(sym)); add(root/'Module.symvers')
for p in mods:
    # Read the actual ELF .modinfo section without host modinfo/kmod.
    raw=subprocess.check_output([readelf,'-p','.modinfo',str(p)],text=True,env={**__import__('os').environ,'LC_ALL':'C'})
    fields=collections.defaultdict(list)
    for line in raw.splitlines():
        match=re.match(r'^\s*\[\s*[0-9a-fA-F]+\]\s+([^=]+)=(.*)$',line)
        if match: fields[match[1]].append(match[2])
    for field in ('name','license','vermagic','version','depends'):
        if len(fields[field])!=1: raise SystemExit(f'{p.name}: expected one .modinfo {field}, got {fields[field]!r}')
    def info(f): return fields[f][0]
    license=info('license'); vermagic=info('vermagic'); version=info('version'); deps=info('depends')
    print(f'MODULE {p.name}: name={info("name")} license={license} vermagic={vermagic} depends={deps} version={version}')
    print('SHA256',hashlib.sha256(p.read_bytes()).hexdigest(),p.name)
    strong=set(); weak=set()
    for line in subprocess.check_output([nm,'-u',str(p)],text=True).splitlines():
        f=line.split()
        if len(f)>=2:
            if f[-2]=='U': strong.add(f[-1])
            elif f[-2] in ('w','v'): weak.add(f[-1])
    unresolved=sorted(strong-exports.keys()); weak_missing=sorted(weak-exports.keys())
    gpl=sorted(s for s in strong|weak if any('GPL' in t for _,t in exports.get(s,[])))
    # Linux modpost accepts GPL-compatible license strings; don't reject lawful GPL imports.
    compatible=license in {'GPL','GPL v2','GPL and additional rights','Dual BSD/GPL','Dual MIT/GPL','Dual MPL/GPL'}
    print(f'IMPORTS {p.name}: strong={len(strong)} weak={len(weak)} unresolved={len(unresolved)} weak_unresolved={len(weak_missing)} gpl_export={len(gpl)} gpl_compatible={compatible}')
    if unresolved: print('UNRESOLVED',*unresolved)
    if weak_missing: print('WEAK_UNRESOLVED',*weak_missing)
    if gpl: print('GPL_IMPORTS',*gpl)
    if unresolved or weak_missing or not compatible or not vermagic.startswith('7.4.0-rc6 ') or version!='580.196.11' or info('name')!=p.stem.replace('-','_'): failed=True
if failed: raise SystemExit('Module import/metadata audit failed')
print('MODULE_IMPORT_AUDIT=PASS')
