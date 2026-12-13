from pathlib import Path
from os import environ
import json
import common

class Instance:
    def __init__(self, origin:str, name:str, resourcepacks:Path, saves:Path, mods:Path, options:Path, vmodpackerinfo:Path) -> None:
        self.origin = origin
        self.name = name
        self.resourcepacks = resourcepacks
        self.saves = saves
        self.mods = mods
        self.options = options
        self.vmodpackerinfo = vmodpackerinfo

def getLexplosionInstances() -> list[Instance]:
    lexplosiondata = Path(environ["APPDATA"]) / "lexplosion-data"
    if not lexplosiondata.is_dir():
        return []
    lexplosionsettings = lexplosiondata / "settings.json"
    if not lexplosionsettings.is_file():
        return []
    try:
        with open(lexplosionsettings, "r", encoding=common.FILE_ENCODING) as f:
            data = json.load(f)
        gamepaths = data.get("GamePath")
        if gamepaths is None:
            return []
    except Exception as e:
        return []
    gamepath = Path(gamepaths)
    if not gamepath.is_dir():
        return []
    instancespath = gamepath / "instances"
    if not instancespath.is_dir():
        return []
    instances = []
    for instancepath in instancespath.iterdir():
        if instancepath.is_dir():
            instances.append(Instance(
                origin="Lexplosion",
                name=instancepath.name,
                resourcepacks=instancepath / "resourcepacks",
                saves=instancepath / "saves",
                mods=instancepath / "mods",
                options=instancepath / "options.txt",
                vmodpackerinfo=instancepath / "vmodpacker.info.json"
            ))
    return instances

def getInstancesList() -> list[Instance]:
    lexplosion = getLexplosionInstances()
    return lexplosion