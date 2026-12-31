# Schaltet auf die naechste Farbe des Skins weiter. Kodi laedt zum Thema
# die gleichnamige Datei aus colors/, damit wechselt auch der Hintergrund.
import json

import xbmc

FARBEN = ('SKINDEFAULT', 'CarbonGreen', 'CarbonRed', 'CarbonOrange', 'CarbonViolet', 'CarbonWhite')
NAME = 'lookandfeel.skintheme'


def rpc(method, **params):
    return json.loads(xbmc.executeJSONRPC(json.dumps(
        {'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params})))


jetzt = rpc('Settings.GetSettingValue', setting=NAME)['result']['value'].removesuffix('.xbt')
index = FARBEN.index(jetzt) if jetzt in FARBEN else -1
antwort = rpc('Settings.SetSettingValue', setting=NAME, value=FARBEN[(index + 1) % len(FARBEN)])
if 'error' in antwort:
    xbmc.log(f'Farbknopf: {antwort["error"]}', xbmc.LOGERROR)
