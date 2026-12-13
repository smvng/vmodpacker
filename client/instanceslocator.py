from pathlib import Path
from os import environ
import json
import common

def getLexplosionInstances() -> Path|None:
    lexplosiondata = Path(environ["APPDATA"]) / "lexplosion-data"
    if not lexplosiondata.is_dir():
        return
    lexplosionsettings = lexplosiondata / "settings.json"
    if not lexplosionsettings.is_file():
        return
    try:
        with open(lexplosionsettings, "r", encoding=common.FILE_ENCODING) as f:
            data = json.load(f)
        gamepaths = data.get("GamePath")
        if gamepaths is None:
            return
    except Exception as e:
        return
    gamepath = Path(gamepaths)
    if not gamepath.is_dir():
        return
    instancespath = gamepath / "instances"
    if not instancespath.is_dir():
        return
    return instancespath

def tryGetInstancesPath() -> Path|None:
    lexplosion = getLexplosionInstances()
    if lexplosion is not None:
        return lexplosion