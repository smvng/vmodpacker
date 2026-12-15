from pathlib import Path
import logging
from os import environ
import json
import common
from typing import TypedDict

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

LEXPLOSION_LOADER_TYPE = {
    0: "vanilla",
    1: "forge",
    4: "fabric",
    5: "quilt",
    6: "neoforge"
}

class MalformedInstanceError(Exception):
    def __init__(self, message:str, expectedpath:Path) -> None:
        super().__init__(message)
        self.expectedpath = expectedpath # currently basically unused :/

class Instance:
    def __init__(self,
                 origin:str,
                 name:str,
                 resourcepacks:Path,
                 saves:Path,
                 mods:Path,
                 options:Path,
                 vmodpackerinfo:Path,
                 kubejs:Path) -> None:
        self.origin = origin
        self.name = name
        self.resourcepacks = resourcepacks
        self.saves = saves
        self.mods = mods
        self.options = options
        self.vmodpackerinfo = vmodpackerinfo
        self.kubejs = kubejs
        
    def __repr__(self) -> str:
        return f"[{self.origin}:{self.name} с {str(self.vmodpackerinfo)}]"
    
    def testAndThrow(self, needmods:bool) -> None:
        if not self.resourcepacks.is_dir():
            raise MalformedInstanceError(f"Отсутствует папка с ресурспаками", self.resourcepacks)
        if not self.saves.is_dir():
            raise MalformedInstanceError(f"Отсутствует папка с мирами", self.saves)
        if not self.options.is_file():
            raise MalformedInstanceError(f"Отсутствует файл с настройками", self.options)
        if needmods:
            if not self.mods.is_dir():
                raise MalformedInstanceError(f"Отсутствует папка с модами", self.mods)
            
class GetInstancesContext(TypedDict):
    loader: str
    mcversion: str

def getLexplosionInstances(ctx:GetInstancesContext) -> list[Instance]:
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
            try:
                manifestpath = instancepath / "manifest.nwdat"
                if not manifestpath.is_file():
                    continue
                with open(manifestpath, "r", encoding=common.FILE_ENCODING) as f:
                    manifestdata = json.load(f)
                imcversion = manifestdata["version"]["gameVersion"]
                iloader = LEXPLOSION_LOADER_TYPE[manifestdata["version"]["modloaderType"]]
                if imcversion == ctx["mcversion"] and iloader == ctx["loader"]:
                    logger.info(f"(Lexplosion) Добавляю инстанцию {instancepath.name}")
                    instances.append(Instance(
                        origin="Lexplosion",
                        name=instancepath.name,
                        resourcepacks=instancepath / "resourcepacks",
                        saves=instancepath / "saves",
                        mods=instancepath / "mods",
                        options=instancepath / "options.txt",
                        vmodpackerinfo=instancepath / "vmodpacker.info.json",
                        kubejs=instancepath / "kubejs"
                    ))
                else:
                    logger.info(f"(Lexplosion) Пропуская инстанцию {iloader} {imcversion}, требуется {ctx["loader"]} {ctx["mcversion"]}")
            except Exception as e:
                logger.error(f"(Lexplosion) Ошибка при обработке инстанции {instancepath.name}", exc_info=e)
                continue
    return instances

def getMinecraftLauncherInstances(ctx:GetInstancesContext) -> list[Instance]: # TODO
    return []

def getTLauncherInstances(ctx:GetInstancesContext) -> list[Instance]: # TODO
    return []

def getPrismLauncherInstances(ctx:GetInstancesContext) -> list[Instance]: # TODO
    return []

GETTERS = [
    getLexplosionInstances,
    getMinecraftLauncherInstances,
    getTLauncherInstances,
    getPrismLauncherInstances
]

def getInstancesList(ctx:GetInstancesContext) -> list[Instance]:
    instances = []
    for getter in GETTERS:
        instances = instances + getter(ctx)
    return instances