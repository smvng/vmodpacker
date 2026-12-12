from colorama import Fore, just_fix_windows_console
import logging
from pathlib import Path
from os import environ
import json
import zipfile
import tomllib
import requests
from copy import deepcopy
from time import sleep
from concurrent.futures import ThreadPoolExecutor
import webbrowser
import sys
from enum import IntEnum, auto

import common
import client.textanims
import client.optionsmodifier

class QuitCodes(IntEnum):
    INSTANCESPATH_LOCATE = auto()
    ACCEPTABLE_VERSION_REQUEST = auto()
    ACCEPTABLE_VERSION = auto()
    MODPACK_LIST_REQUEST = auto()
    MODPACK_LIST = auto()
    MODPACK_DATA_REQUEST = auto()
    MODPACK_DATA = auto()
    RESOURCEPACK_INSTALL_STRATEGY = auto()
    DATAPACK_INSTALL_STRATEGY = auto()
    MODFILE_INSTALL_STRATEGY = auto()

DEBUG_MODE = "-d" in sys.argv

if DEBUG_MODE:
    APP_URL = f"http://127.0.0.1:{common.SERVER_DEBUG_PORT}"
else:
    APP_URL = "https://somevanguy.pythonanywhere.com"

STATIC_URL = APP_URL + "/static"
REQUEST_TIMEOUT = 180
REQUEST_CHUNK_SIZE = 8192
MODRINTH_HEADERS = {
    "User-Agent": f"vmodpacker/{common.CLIENT_VERSION} (sbkereborn@gmail.com)"
}
ROOT_PATH = Path(__file__).resolve().parent

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

def addLogger():
    logging.basicConfig(filename=ROOT_PATH / f"vmodpacker-{common.CLIENT_VERSION}.log", encoding="utf-8", filemode="w", level=logging.INFO)

def quitAndLog(exitcode:int, exc_info:logging._ExcInfoType, message:str):
    # if exc_info is None:
    #     exc_info = RuntimeError(message)
    logger.critical(message, exc_info=exc_info)
    print(f"{Fore.RED}{message}{Fore.RESET}")
    quit(exitcode)

try:
    instancespath = Path(environ["APPDATA"]) / ".lexplosion" / "instances"
except Exception as e:
    if __name__ == "__main__":
        quitAndLog(QuitCodes.INSTANCESPATH_LOCATE, e,
                   "Не удалось найти папку с инстанциями (%APPDATA%/.lexplosion/instances)")
        
def requestAcceptableVersion() -> dict:
    try:
        response = requests.get(f"{APP_URL}{common.VERSION_ACCEPTABLE_ROUTE}{common.CLIENT_VERSION}")
        response.raise_for_status()
        return response.json()
    except Exception as e:
        quitAndLog(QuitCodes.ACCEPTABLE_VERSION_REQUEST, e,
                   f"Не удалось получить данные о версиях (сервер:{APP_URL}{common.VERSION_ACCEPTABLE_ROUTE})", exc_info=e)
        
def checkAcceptableVersion() -> dict:
    logger.info("Получаю обновления")
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(requestAcceptableVersion)
        while not future.done():
            client.textanims.displaySpinner(suffix=" Ищу обновления...")
            client.textanims.spinnerSleep()
        client.textanims.displayFinishedSpinner(suffix=" Ищу обновления...")
        try:
            return future.result()
        except Exception as e:
            quitAndLog(QuitCodes.ACCEPTABLE_VERSION, e,
                       "Произошла ошибка при получении обновления")
            
def safeName(name:str) -> str: # TODO:move to common.py
    return name.replace(" ","-").replace("_","-").replace("-","")

def versionMatchesPredicate(version:str, versionpredicate:str) -> bool: # TODO
    if versionpredicate == "":
        return True
    
    doesmatch = True
    
    return doesmatch

def getModJarInfos(modfilepath:Path) -> list[dict]:
    modsinfos = []
    with zipfile.ZipFile(modfilepath, "r") as modjar:
        files = modjar.namelist()
        
        tomlpath = "META-INF/neoforge.mods.toml"
        if tomlpath not in files:
            metadatapath = "META-INF/jarjar/metadata.json"
            if metadatapath not in files:
                logger.error(f"Информация о моде не найдена ({modfilepath})")
                return
            with modjar.open(metadatapath) as f:
                data = json.load(f)
                for modinfo in data["jars"]:
                    modsinfos.append({
                        "modid": modinfo["identifier"]["artifact"].split("-")[0],
                        "modversion": modinfo["version"]["artifactVersion"]
                    })
        else:
            with modjar.open(tomlpath) as f:
                data = tomllib.load(f)
                for modinfo in data["mods"]:
                    modsinfos.append({
                        "modid": modinfo["modId"],
                        "modversion": modinfo["version"]
                    })
    return modsinfos

def installVModPackerResourcepack(packid:str, packdir:Path, loader:str, mcversion:str) -> None:
    logger.info(f"Пытаюсь установить ресурспак {packid} в {packdir} для {loader} {mcversion} из VModPacker")
    fileoutpath = packdir / packid
    packfileurl = STATIC_URL + f"/{loader}/{mcversion}/resourcepacks/{packid}"
    with requests.get(packfileurl, stream=True, timeout=REQUEST_TIMEOUT) as fileresp:
        fileresp.raise_for_status()
        with open(fileoutpath, "wb") as f:
            for chunk in fileresp.iter_content(chunk_size=REQUEST_CHUNK_SIZE):
                f.write(chunk)
            logger.info(f"Установлен ресурспак {packid} из VModPacker")

def installVModPackerModFile(modid:str, moddir:Path, loader:str, mcversion:str) -> None:
    logger.info(f"Пытаюсь установить мод {modid} в {moddir} для {loader} {mcversion} из VModPacker")
    fileoutpath = moddir / f"v-vmodpacker-{modid}.jar"
    packfileurl = STATIC_URL + f"/{loader}/{mcversion}/mods/{modid}.jar"
    with requests.get(packfileurl, stream=True, timeout=REQUEST_TIMEOUT) as fileresp:
        fileresp.raise_for_status()
        with open(fileoutpath, "wb") as f:
            for chunk in fileresp.iter_content(chunk_size=REQUEST_CHUNK_SIZE):
                f.write(chunk)
            logger.info(f"Установлен мод {modid} из VModPacker")

def installModrinthModFile(modid:str, moddir:Path, loader:str, mcversion:str, modversionpredicate:str) -> None:
    sleep(3)
    if DEBUG_MODE:
        logger.info(f"ДЕБАГ Пытаюсь установить мод {modid} в {moddir} для {loader} {mcversion} с версией {modversionpredicate} из Modrinth")
        sleep(5)
        return
    logger.info(f"Пытаюсь установить мод {modid} в {moddir} для {loader} {mcversion} с версией {modversionpredicate} из Modrinth")
    targeturl = f"https://api.modrinth.com/v2/project/{modid}/version"
    targetparams = {
        "game_versions": json.dumps([mcversion]),
        "loaders": json.dumps([loader]),
        "include_changelog": "false"
    }
    response = requests.get(targeturl, params=targetparams, headers=MODRINTH_HEADERS)
    response.raise_for_status()
    versions = response.json()
    for versiondata in versions:
        version = versiondata["version_number"]
        if versionMatchesPredicate(version, modversionpredicate):
            filedata = versiondata["files"][0]
            fileurl = filedata["url"]
            fileoutpath = moddir / f"v-modrinth-{modid}-{version}.jar"
            
            with requests.get(fileurl, stream=True, timeout=REQUEST_TIMEOUT) as fileresp:
                fileresp.raise_for_status()
                with open(fileoutpath, "wb") as f:
                    for chunk in fileresp.iter_content(chunk_size=REQUEST_CHUNK_SIZE):
                        f.write(chunk)
                        
            logger.info(f"Установлен мод {modid} с версией {version} для теста {modversionpredicate} из Modrinth")
            break
        
def requestModpackList() -> list[str]:
    try:
        modpacks = []
        modpacksresponse = requests.get(f"{APP_URL}{common.MODPACK_LIST_ROUTE}")
        modpacksresponse.raise_for_status()
        modpacksdata = modpacksresponse.json()
        for modpackname in modpacksdata:
            modpacks.append(modpackname)
        return modpacks
    except Exception as e:
        quitAndLog(QuitCodes.MODPACK_LIST_REQUEST, e,
                   f"Не удалось получить список паков ({APP_URL}{common.MODPACK_LIST_ROUTE})")
        
def getModpackList() -> list[str]:
    logger.info("Получаю список паков")
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(requestModpackList)
        while not future.done():
            client.textanims.displaySpinner(suffix=" Получаю список паков...")
            client.textanims.spinnerSleep()
        client.textanims.displayFinishedSpinner(suffix=" Получаю список паков...")
        try:
            return future.result()
        except Exception as e:
            quitAndLog(QuitCodes.MODPACK_LIST, e,
                       "Произошла ошибка при получении списка паков")
        
def requestModpackData(targetmodpackname:str) -> dict:
    try:
        modpackresponse = requests.get(f"{APP_URL}{common.MODPACK_DATA_ROUTE}{targetmodpackname}")
        modpackresponse.raise_for_status()
        return modpackresponse.json()
    except Exception as e:
        quitAndLog(QuitCodes.MODPACK_DATA_REQUEST, e,
                   f"Не удалось получить данные о модпаке {targetmodpackname}")
        
def getModpackData(targetmodpackname:str) -> dict:
    logger.info(f"Получаю данные о модпаке {targetmodpackname}")
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(requestModpackData, targetmodpackname)
        while not future.done():
            client.textanims.displaySpinner(suffix=" Получаю данные о модпаке...")
            client.textanims.spinnerSleep()
        client.textanims.displayFinishedSpinner(suffix=" Получаю данные о модпаке...")
        logger.info(f"Получены данные о модпаке {targetmodpackname}")
        try:
            return future.result()
        except Exception as e:
            quitAndLog(QuitCodes.MODPACK_DATA, e,
                       f"Произошла ошибка при получении данные о паке {targetmodpackname}")

def pickModpackName(modpacks:list[str]) -> str:
    logger.info("Выбор пака")
    print("Какой пак: (введите только номер без пробелов)")
    for i in range(len(modpacks)):
        modpackname = modpacks[i]
        print(f"{str(i)} : {modpackname}")
    targetmodpackname = modpacks[int(input("> "))]
    logger.info(f"Выбран модпак {targetmodpackname}")
    return targetmodpackname

def pickInstance(instancespath:Path) -> Path:
    logger.info("Выбор инстанции")
    print("В какую сборку: (введите только номер без пробелов)")
    instances:list[Path] = []
    for instance in instancespath.iterdir():
        if instance.is_dir():
            instances.append(instance)
            print(f"{str(len(instances)-1)} : {instance.name}")
    print(f"{Fore.RED}ВНИМАНИЕ: ВСЕ НЕПОДХОДЯЩИЕ МОДЫ БУДУТ УДАЛЕНЫ{Fore.RESET}")
    targetinstance = instances[int(input("> "))]
    logger.info(f"Выбрана инстанция {targetinstance}")
    return targetinstance

# returns packs that arent already installed
def getNecessaryResourcepacks(progressoutput:dict, targetresourcepacks:list[dict], resourcepacksfolder:Path, candeleteunnecessary:bool) -> list[dict]:
    necessaryresourcepacks:list[dict] = deepcopy(targetresourcepacks)
    for existingresourcepackpath in resourcepacksfolder.iterdir():
        if existingresourcepackpath.is_file():
            if existingresourcepackpath.name.split(".")[-1] == "zip":
                packid = existingresourcepackpath.name
                for necessaryresourcepack in necessaryresourcepacks:
                    if necessaryresourcepack["id"] == packid:
                        if necessaryresourcepack["build_time"] > 0: # TODO compare to something!!
                            necessaryresourcepacks.remove(necessaryresourcepack)
                            logger.info(f"Ресурспак {packid} подходит")
                            break
                else:
                    logger.warning(f"Ресурспак {packid} не подходит")
                    if candeleteunnecessary:
                        existingresourcepackpath.unlink(missing_ok=True)
                progressoutput["current"] += 1
    return necessaryresourcepacks
                        
def installResourcepacks(progressoutput:dict, resourcepackdatas:list[dict], resourcepacksfolder:Path, loader:str, mcversion:str) -> None:
    for resourcepackdata in resourcepackdatas:
        packid:str = resourcepackdata["id"]
        logger.info(f"Пытаюсь скачать ресурспак {packid}")
        packsource = resourcepackdata["source"]
        match packsource:
            case "vmodpacker":
                installVModPackerResourcepack(packid, resourcepacksfolder, loader, mcversion)
            case _:
                quitAndLog(QuitCodes.RESOURCEPACK_INSTALL_STRATEGY, None,
                           f"Не найдена стратегия установки ресурспака из источника {packsource}")
        progressoutput["current"] += 1
        
def getNecessaryModFiles(progressoutput:dict, targetmods:list[dict], modsfolder:Path, candeleteunnecessary:bool) -> list[dict]:
    necessarymods:list[dict] = deepcopy(targetmods)
    for existingmodfilepath in modsfolder.iterdir():
        if existingmodfilepath.is_file():
            if existingmodfilepath.name.split(".")[-1] == "jar":
                logger.info(f"Проверяю мод {existingmodfilepath.name}")
                modsinfos = getModJarInfos(existingmodfilepath)
                if modsinfos is None:
                    logger.error(f"Невозможно прочитать данные о моде {existingmodfilepath.name}")
                    continue
                for modinfo in modsinfos:
                    modid = safeName(modinfo["modid"])
                    for necessarymod in necessarymods:
                        if safeName(necessarymod["id"]) == modid:
                            if versionMatchesPredicate(modinfo["modversion"], necessarymod["version_predicate"]):
                                necessarymods.remove(necessarymod)
                                logger.info(f"Мод {modid} подходит")
                                break
                    else:
                        logger.warning(f"Мод {modid} не подходит")
                        if candeleteunnecessary:
                            existingmodfilepath.unlink(missing_ok=True)
                progressoutput["current"] += 1
    return necessarymods
                
def installModFiles(progressoutput:dict, moddatas:list[dict], modsfolder:Path, loader:str, mcversion:str):
    for moddata in moddatas:
        modid = moddata["id"]
        sourceid = moddata["sourceid"]
        logger.info(f"Пытаюсь скачать мод {modid} ({sourceid})")
        modversionpredicate = moddata["version_predicate"]
        modsource = moddata["source"]
        match modsource:
            case "vmodpacker":
                installVModPackerModFile(sourceid, modsfolder, loader, mcversion)
            case "modrinth":
                installModrinthModFile(sourceid, modsfolder, loader, mcversion, modversionpredicate)
            case _:
                quitAndLog(QuitCodes.MODFILE_INSTALL_STRATEGY, None,
                           f"Не найдена стратегия установки мода из источника {modsource}")
        progressoutput["current"] += 1
            
def main():
        
    just_fix_windows_console()
    
    if DEBUG_MODE:
        logger.info("ДЕБАГ МОД")
        print(f"{Fore.RED}Дебаг мод включен, работаю с локальным сервером ({APP_URL}){Fore.RESET}")
    
    print(f"Клиент VModPacker {common.CLIENT_VERSION}")
    
    acceptableversiondata = checkAcceptableVersion()
    print(f"Новейшая версия: {acceptableversiondata["newestversion"]}")
    if acceptableversiondata["result"]:
        print(f"{Fore.GREEN}Обновление не требуется{Fore.RESET}")
    else:
        logger.info("Требуется обновить")
        print(f"{Fore.RED}Необходимо обновить VModPacker, открыть сайт с новыми версиями?{Fore.RESET}")
        shouldupdate = input("(да/нет)> ")
        if shouldupdate.lower() == "да":
            logger.info("Пытаюсь обновить")
            webbrowser.open(f"{APP_URL}{common.VERSIONS_PAGE_ROUTE}")
        quit(0)

    print("\n", end="", flush=True)
    modpacks = getModpackList()

    targetmodpackname = pickModpackName(modpacks)

    print("\n", end="", flush=True)
    modpackdata = getModpackData(targetmodpackname)
    
    loader = modpackdata["loader"]
    mcversion = modpackdata["version"]
    targetmods = modpackdata["mods"]
    targetresourcepacks = modpackdata["resourcepacks"]
    targetdatapacks = modpackdata["datapacks"]
    modcount = len(targetmods)
    print(f"Получены данные о модпаке {targetmodpackname} для {loader} {mcversion} с {modcount} модами")

    print("\n", end="", flush=True)
    targetinstance = pickInstance(instancespath)
    modsfolder = targetinstance / "mods"
    resourcepacksfolder = targetinstance / "resourcepacks"
    optionspath = targetinstance / "options.txt"
    
    print("\n", end="", flush=True)
    logger.info(f"Проверка существующих ресурспаков")
    with ThreadPoolExecutor(max_workers=1) as executor:
        progressoutput = {"current":0}
        future = executor.submit(getNecessaryResourcepacks, progressoutput, targetresourcepacks, resourcepacksfolder, True)
        while not future.done():
            progress = int(100 * progressoutput["current"] / len(targetresourcepacks))
            client.textanims.displaySpinnerProgressBar(progress, suffix=" Проверяю существующие ресурспаки...")
            client.textanims.spinnerSleep()
        client.textanims.displayFinishedSpinnerProgressBar(suffix=" Проверяю существующие ресурспаки...")
        necessaryresourcepacks = future.result()
    
    if len(necessaryresourcepacks) == 0:
        print(f"{Fore.GREEN}{client.textanims.SPINNER_FINISHED_CHAR} Все подходящие ресурспаки уже установлены{Fore.RESET}")
    else:
        with ThreadPoolExecutor(max_workers=1) as executor:
            progressoutput = {"current":0}
            future = executor.submit(installResourcepacks, progressoutput, necessaryresourcepacks, resourcepacksfolder, loader, mcversion)
            totalnecessaryresourcepacks = len(necessaryresourcepacks)
            while not future.done():
                progress = int(100 * progressoutput["current"] / totalnecessaryresourcepacks)
                client.textanims.displaySpinnerProgressBar(progress, suffix=f" Устанавливаю {totalnecessaryresourcepacks} отсутсвующих ресурспаков")
                client.textanims.spinnerSleep()
            client.textanims.displayFinishedSpinnerProgressBar(suffix=f" Устанавливаю {totalnecessaryresourcepacks} отсутсвующих ресурспаков")
        client.optionsmodifier.insertResourcepacks(optionspath, necessaryresourcepacks)
    
    print("\n", end="", flush=True)
    logger.info(f"Проверка существующих модов")
    with ThreadPoolExecutor(max_workers=1) as executor:
        progressoutput = {"current":0}
        future = executor.submit(getNecessaryModFiles, progressoutput, targetmods, modsfolder, True)
        while not future.done():
            progress = int(100 * progressoutput["current"] / len(targetmods))
            client.textanims.displaySpinnerProgressBar(progress, suffix=" Проверяю существующие моды...")
            client.textanims.spinnerSleep()
        client.textanims.displayFinishedSpinnerProgressBar(suffix=" Проверяю существующие моды...")
        necessarymods = future.result()
    
    if len(necessarymods) == 0:
        print(f"{Fore.GREEN}{client.textanims.SPINNER_FINISHED_CHAR} Все подходящие моды уже установлены{Fore.RESET}")
    else:
        with ThreadPoolExecutor(max_workers=1) as executor:
            progressoutput = {"current":0}
            future = executor.submit(installModFiles, progressoutput, necessarymods, modsfolder, loader, mcversion)
            totalnecessarymods = len(necessarymods)
            while not future.done():
                progress = int(100 * progressoutput["current"] / totalnecessarymods)
                client.textanims.displaySpinnerProgressBar(progress, suffix=f" Устанавливаю {totalnecessarymods} отсутсвующих модов...")
                client.textanims.spinnerSleep()
            client.textanims.displayFinishedSpinnerProgressBar(suffix=f" Устанавливаю {totalnecessarymods} отсутсвующих модов...")

if __name__ == "__main__":
    try:
        addLogger()
        main()
        print("\nТеперь можно закрыть это окно")
        input()
    except KeyboardInterrupt:
        quit(0)
    except Exception as e:
        print(f"Ошибка {e.__class__.__name__}")
        logger.critical("Произошла неизвестная ошибка", exc_info=e)