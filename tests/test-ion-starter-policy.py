#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import ast, pathlib, sys

def load_functions(path,names,namespace):
    tree=ast.parse(pathlib.Path(path).read_text())
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert {n.name for n in nodes} == set(names)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),namespace)
    return namespace

u=sys.argv[1] if len(sys.argv)>1 else 'packages/addons/tools/externalhelper/source/resources/lib/externalhelper/utils.py'
e=sys.argv[2] if len(sys.argv)>2 else 'projects/Generic/devices/ION-legacy/filesystem/usr/lib/ion-legacy/external-session'
ns=load_functions(u,['choose_external_alsa','starter_display_policy'],dict(DISPLAYCONFIG_HD='1920x1080',DISPLAYCONFIG_720='1280x720',DISPLAYCONFIG_4K='3840x2160'))
a=ns['choose_external_alsa']; d=ns['starter_display_policy']
assert a('nvidia-340','auto','ALSA:sysdefault')=='hdmi:CARD=NVidia,DEV=0'
for device in ['sysdefault:CARD=PCH','front:CARD=Generic_1,DEV=0','hw:CARD=USB,DEV=0','iec958:CARD=Audigy,DEV=0']:
    assert a('mesa','auto','ALSA:'+device)==device
    assert a('mesa','kodi','ALSA:'+device)==device
assert a('mesa','auto','PULSE:bluez_sink') is None
assert a('mesa','pulse','ALSA:sysdefault') is None
one='hdmi:CARD=Generic,DEV=0'; two='hdmi:CARD=Generic,DEV=1'
# A saved HDMI PCM is only used if this machine lists it; never a stale one.
stale='hdmi:CARD=PCH,DEV=3'
for preference in ('auto','kodi'):
    assert a('mesa',preference,'ALSA:'+two,[one,two])==two
    assert a('mesa',preference,'ALSA:'+stale,[one])==one
    assert a('mesa',preference,'ALSA:'+stale,[one,two]) is None
    assert a('mesa',preference,'ALSA:'+stale) is None
assert a('mesa','hdmi','ALSA:'+two,[one,two])==two
assert a('mesa','hdmi','ALSA:sysdefault',[one,one])==one
for names in [[],[one,two]]:
    assert a('mesa','hdmi','ALSA:sysdefault',names) is None, 'ambiguous HDMI selected'
for app in ['com.google.Chrome','org.mozilla.firefox','rocks.shy.VacuumTube','org.libretro.RetroArch']:
    assert d('mesa','auto','auto',app,'default')=={}
    assert d('nvidia-340','auto','auto',app,'default')=={'KODI_DISPLAY_CONFIG':'1920x1080','ION_EXTERNAL_REFRESH':'59.94' if app=='org.mozilla.firefox' else '60.00'}
assert d('mesa','1280x720','50.00','app','default')=={'KODI_DISPLAY_CONFIG':'1280x720','ION_EXTERNAL_REFRESH':'50.00'}
assert d('mesa','default','current','app','3840x2160')=={'KODI_DISPLAY_CONFIG':'3840x2160'}
sel=load_functions(e,['select_external_mode'],{})['select_external_mode']
h={'output':'HDMI-1','active':True}; p={'output':'DP-1','active':True}; v={'output':'eDP-1','active':True}
assert sel([p],'mesa')==p
assert sel([v],'mesa')==v
assert sel([p,h],'mesa','DP-1')==p
assert sel([p,h],'mesa') is None
assert sel([p,h],'nvidia-340')==h
assert sel([],'mesa') is None
print('STARTER_POLICY_TESTS=PASS')
