#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Read Xorg module ABI metadata from an x86-64 ELF, without loading it."""
import argparse
import pathlib
import re
import struct
import subprocess


class ELF:
    def __init__(self, path):
        self.data = pathlib.Path(path).read_bytes()
        b = self.data
        if b[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<HH', b, 16) != (3, 62):
            raise ValueError('Expected little-endian x86-64 ET_DYN')
        phoff, shoff = struct.unpack_from('<QQ', b, 32)
        pe, pn, se, sn = struct.unpack_from('<HHHH', b, 54)
        if pe != 56 or se != 64 or not sn:
            raise ValueError('Unsupported ELF table layout')
        self.segs = [struct.unpack_from('<IIQQQQQQ', b, phoff+i*pe) for i in range(pn)]
        self.sections = [struct.unpack_from('<IIQQQQIIQQ', b, shoff+i*se) for i in range(sn)]
        self.relocs = {}
        for sh in self.sections:
            _, typ, flags, _, off, size, link, _, _, ent = sh
            if not flags & 2 or typ not in (4, 9, 19):
                continue
            expected = {4:24, 9:16, 19:8}[typ]
            if ent != expected or size % ent or off+size > len(b):
                raise ValueError('Invalid relocation table')
            if typ == 19:
                base = None
                for (word,) in struct.iter_unpack('<Q', b[off:off+size]):
                    if not word & 1:
                        if word % 8: raise ValueError('Unaligned RELR')
                        self.add(word, ('RELR', 0, 0, None)); base = word+8
                    else:
                        if base is None: raise ValueError('RELR bitmap without base')
                        for bit in range(1,64):
                            if word & (1<<bit): self.add(base+(bit-1)*8, ('RELR',0,0,None))
                        base += 63*8
            else:
                for i in range(off, off+size, ent):
                    addr, info = struct.unpack_from('<QQ', b, i)
                    addend = struct.unpack_from('<q', b, i+16)[0] if typ==4 else None
                    self.add(addr, ('RELA' if typ==4 else 'REL', info & 0xffffffff, (link,info>>32), addend))

    def add(self, addr, record):
        self.relocs.setdefault(addr, []).append(record)

    def read(self, addr, length):
        for typ, flags, off, va, _, fs, _, _ in self.segs:
            if typ==1 and va<=addr and addr+length<=va+fs and off+addr-va+length<=len(self.data):
                return self.data[off+addr-va:off+addr-va+length]
        raise ValueError(f'Address {addr:x} outside file-backed PT_LOAD')

    def ptr(self, addr, nullable=False):
        hits = self.relocs.get(addr, [])
        if not hits:
            raw = struct.unpack('<Q', self.read(addr,8))[0]
            print(f'ABI_POINTER_RAW {addr:x} value={raw:x} relocations=0')
            if nullable and raw == 0:
                return None
        if len(hits)!=1:
            raise ValueError(f'Expected one dynamic relocation at {addr:x}; found {hits!r}')
        kind, typ, sym, addend = hits[0]
        if addend is None: addend = struct.unpack('<q', self.read(addr,8))[0]
        if kind=='RELR' or (typ==8 and sym[1]==0):
            value=addend
        elif typ in (1,6):
            link, idx = sym
            sh=self.sections[link]
            if sh[1] not in (2,11) or sh[9]!=24 or (idx+1)*24>sh[5]:
                raise ValueError('Invalid relocation symbol table')
            _, info, other, ndx, value, _ = struct.unpack_from('<IBBHQQ',self.data,sh[4]+24*idx)
            if not 0<ndx<len(self.sections) or info&15 not in (0,1,2):
                raise ValueError(f'External/special relocation at {addr:x}')
            value += addend if typ==1 else 0
        else:
            raise ValueError(f'Unsupported relocation at {addr:x}: {hits!r}')
        self.read(value,1)
        print(f'ABI_POINTER {addr:x} {kind} type={typ} target={value:x}')
        return value

    def symbol(self, name):
        hits=set()
        for sh in self.sections:
            if sh[1]!=11: continue
            if sh[9]!=24 or sh[5]%24: raise ValueError('Invalid dynsym')
            st=self.sections[sh[6]]; strings=self.data[st[4]:st[4]+st[5]]
            for i in range(sh[4],sh[4]+sh[5],24):
                no,info,other,ndx,val,size=struct.unpack_from('<IBBHQQ',self.data,i)
                if strings[no:].split(b'\0',1)[0]==name.encode() and 0<ndx<len(self.sections) and info&15==1 and info>>4==1:
                    hits.add((val,size))
        if len(hits)!=1: raise ValueError(f'Expected one defined object {name}: {hits}')
        return hits.pop()


def inspect(elf, offsets, symbol='nvidiaModuleData'):
    a,v,size=offsets
    addr,length=elf.symbol(symbol)
    if length<8 or a+8>size or v+4>size: raise ValueError('Invalid ABI structure bounds')
    vers=elf.ptr(addr); elf.read(vers,size)
    print('ABI_LAYOUT',a,v,size,'version_address',hex(vers))
    print('ABI_VERSION_RAW',elf.read(vers,size).hex())
    print('ABI_VERSION_RELOCATIONS',[(hex(k-vers),records) for k,records in sorted(elf.relocs.items()) if vers<=k<vers+size])
    cls=elf.ptr(vers+a,nullable=True)
    value=struct.unpack('<I',elf.read(vers+v,4))[0]
    if cls is None:
        print('ABI_CLASS=NULL','ABI_VERSION_FIELD',value>>16,value&0xffff)
        return None
    label=b'X.Org Video Driver\0'
    if elf.read(cls,len(label))!=label: raise ValueError('Unexpected ABI class')
    return value>>16,value&0xffff


def layout(header,prefix,out):
    h=pathlib.Path(header).read_text()
    def decl(name):
        m=re.search(r'typedef\s+struct(?:\s+\w+)?\s*\{[^{}]*\}\s*'+name+r'\s*;',h,re.S)
        if not m: raise ValueError('Missing Xorg typedef '+name)
        return m.group()
    if not re.search(r'\{\s*XF86ModuleVersionInfo\s*\*\s*vers\s*;',decl('XF86ModuleData')):
        raise ValueError('Unexpected module data layout')
    vi=decl('XF86ModuleVersionInfo')
    src=out/'abi-layout.c'; obj=out/'abi-layout.o'; raw=out/'abi-layout.bin'
    src.write_text('#include <stddef.h>\n#include <stdint.h>\ntypedef uint32_t CARD32; typedef uint16_t CARD16; typedef uint8_t CARD8;\n'+vi+'\n__attribute__((used,section(".ion_abi"))) const unsigned int offsets[]={offsetof(XF86ModuleVersionInfo,abiclass),offsetof(XF86ModuleVersionInfo,abiversion),sizeof(XF86ModuleVersionInfo)};\n')
    subprocess.run([prefix+'gcc','-c',str(src),'-o',str(obj)],check=True)
    subprocess.run([prefix+'objcopy','-O','binary','--only-section=.ion_abi',str(obj),str(raw)],check=True)
    m=re.search(r'#define\s+ABI_VIDEODRV_VERSION\s+SET_ABI_VERSION\((\d+),\s*(\d+)\)',h)
    if not m: raise ValueError('Missing server ABI')
    return struct.unpack('<III',raw.read_bytes()),tuple(map(int,m.groups()))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('module'); p.add_argument('header'); p.add_argument('tool_prefix'); p.add_argument('workspace',type=pathlib.Path)
    a=p.parse_args(); offsets,server=layout(a.header,a.tool_prefix,a.workspace)
    driver=inspect(ELF(a.module),offsets)
    if driver is None:
        print('XORG_SERVER_ABI',*server)
        print('XORG_STATIC_ABI=UNDECLARED_CLASS_RUNTIME_REQUIRED')
        return
    print('XORG_DRIVER_ABI',*driver,'XORG_SERVER_ABI',*server)
    print('XORG_STATIC_ABI='+('PASS_MAJOR_AND_MINOR' if driver[0]==server[0] and driver[1]<=server[1] else 'MISMATCH'))

if __name__=='__main__': main()
