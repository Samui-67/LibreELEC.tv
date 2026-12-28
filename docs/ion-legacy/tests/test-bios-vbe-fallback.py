#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
# Exercise the patched real setup function with simulated BIOS mode results.
# Usage: test-bios-vbe-fallback.py [/path/to/patched/linux/arch/x86/boot/video.c]
# Default: the kernel unpacked in the ION build directory.
import pathlib, subprocess, sys, tempfile
if len(sys.argv)>1:
    path=pathlib.Path(sys.argv[1])
else:
    found=sorted(pathlib.Path(__file__).resolve().parents[3].glob('build.*ION-legacy*/build/linux-[0-9]*/arch/x86/boot/video.c'),key=lambda p:p.stat().st_mtime)
    if not found: raise SystemExit('no unpacked ION kernel found')
    path=found[-1]
print('SOURCE',path)
source=path.read_text()
fn=source[source.index('void set_video(void)\n{'):]
assert 'automatic fallback' in fn
stub=r'''
#include <stdio.h>
#include <stdint.h>
#include <assert.h>
typedef uint16_t u16;
#define ASK_VGA 0xfffd
#define VIDEO_CURRENT_MODE 0x0f04
#define RESET_HEAP() ((void)0)
static struct { struct { u16 vid_mode; } hdr; } boot_params;
static int do_restore, menu_calls, mode_mask, failed_mask;
static unsigned bit(u16 m) {
    switch (m) {
    case 0x318: return 1;
    case 0x323: return 2;
    case 0x317: return 4;
    case 0x322: return 8;
    default: return 0;
    }
}
static int mode_defined(u16 m) { return !!(mode_mask & bit(m)); }
static int set_mode(u16 m) {
    return m == VIDEO_CURRENT_MODE || (mode_defined(m) && !(failed_mask & bit(m))) ? 0 : -1;
}
static u16 mode_menu(void) { ++menu_calls; return VIDEO_CURRENT_MODE; }
static void store_mode_params(void) {}
static void save_screen(void) {}
static void probe_cards(int unsafe) { (void)unsafe; }
static void vesa_store_edid(void) {}
static void restore_screen(void) {}
'''
main=r'''
static void check(u16 request, int modes, int fails, u16 want, int menus) {
    boot_params.hdr.vid_mode=request;
    mode_mask=modes; failed_mask=fails; menu_calls=0;
    set_video();
    assert(boot_params.hdr.vid_mode==want);
    assert(menu_calls==menus);
    printf("VBE_FALLBACK=PASS request=%x selected=%x menu_calls=%d\n",request,want,menus);
}
int main(void) {
    check(0x318,15,0,0x318,0);
    check(0x318,14,0,0x323,0);
    check(0x318,14,2,0x317,0);
    check(0x318,8,0,0x322,0);
    check(0x318,14,14,VIDEO_CURRENT_MODE,0);
    check(0x318,0,0,VIDEO_CURRENT_MODE,0);
    check(ASK_VGA,14,0,VIDEO_CURRENT_MODE,1);
    check(0x317,4,0,0x317,0);
    check(0x317,0,0,VIDEO_CURRENT_MODE,1);
}
'''
with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d)
    (p/'test.c').write_text(stub+fn+main)
    subprocess.run(['cc','-Wall','-Wextra','-Werror',str(p/'test.c'),'-o',str(p/'test')],check=True)
    subprocess.run([str(p/'test')],check=True)
