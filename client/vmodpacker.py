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
from enum import StrEnum, auto
from typing import TypedDict

import common
import client.textutils
import client.optionsmodifier
import client.instanceslocator

class QuitCodes(StrEnum):
    MISSING_INSTANCES = auto()
    ACCEPTABLE_VERSION_REQUEST_FAIL = auto()
    ACCEPTABLE_VERSION_PROCESS_FAIL = auto()
    MODPACK_LIST_REQUEST_FAIL = auto()
    MODPACK_LIST_PROCESS_FAIL = auto()
    MODPACK_DATA_REQUEST_FAIL = auto()
    MODPACK_DATA_PROCESS_FAIL = auto()
    MISSING_RESOURCEPACK_INSTALL_STRATEGY = auto()
    MISSING_DATAPACK_INSTALL_STRATEGY = auto()
    MISSING_MODFILE_INSTALL_STRATEGY = auto()

class QuitRequest(BaseException):
    def __init__(self, quitcodename:str, exc_info:logging._ExcInfoType, message:str) -> None:
        super().__init__(message)
        self.message = message
        self.quitcodename = quitcodename
        self.exc_info = exc_info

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
CLIENT_DATA_PATH = Path(environ["APPDATA"]) / "vmodpackerdata"
if DEBUG_MODE:
    CLIENT_DATA_PATH = ROOT_PATH / "vmodpackerdata"
CLIENT_DATA_PATH.mkdir(parents=True, exist_ok=True)
LOG_PATH = CLIENT_DATA_PATH / f"vmodpacker-{common.CLIENT_VERSION}.log"

logger = logging.getLogger("client.vmodpacker")
logger.setLevel(logging.INFO)
        
def requestAcceptableVersion() -> dict|None:
    url = f"{APP_URL}{common.VERSION_ACCEPTABLE_ROUTE}{common.CLIENT_VERSION}"
    try:
        response = requests.get(url)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        raise QuitRequest(QuitCodes.ACCEPTABLE_VERSION_REQUEST_FAIL, e,
                   f"Не удалось получить данные о версиях ({url})")
        
def checkAcceptableVersion() -> dict|None:
    logger.info("Получаю обновления")
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(requestAcceptableVersion)
        while not future.done():
            client.textutils.displaySpinner(suffix=" Ищу обновления...")
            client.textutils.spinnerSleep()
        client.textutils.displayFinishedSpinner(suffix=" Ищу обновления...")
        try:
            return future.result()
        except Exception as e:
            raise QuitRequest(QuitCodes.ACCEPTABLE_VERSION_PROCESS_FAIL, e,
                       "Произошла ошибка при получении обновления")
            
def safeName(name:str) -> str: # TODO:move to common.py
    return name.replace(" ","-").replace("_","-").replace("-","")

def versionMatchesPredicate(version:str, versionpredicate:str) -> bool: # TODO
    if versionpredicate == "":
        return True
    
    doesmatch = True
    
    return doesmatch

def getModJarInfos(modfilepath:Path) -> list[dict]|None:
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
        sleep(3)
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
        
def requestModpackList() -> list[str]|None:
    url = f"{APP_URL}{common.MODPACK_LIST_ROUTE}"
    try:
        modpacks = []
        modpacksresponse = requests.get(url)
        modpacksresponse.raise_for_status()
        modpacksdata = modpacksresponse.json()
        for modpackname in modpacksdata:
            modpacks.append(modpackname)
        return modpacks
    except Exception as e:
        raise QuitRequest(QuitCodes.MODPACK_LIST_REQUEST_FAIL, e,
                   f"Не удалось получить список паков ({url})")
        
def getModpackList() -> list[str]|None:
    logger.info("Получаю список паков")
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(requestModpackList)
        while not future.done():
            client.textutils.displaySpinner(suffix=" Получаю список паков...")
            client.textutils.spinnerSleep()
        client.textutils.displayFinishedSpinner(suffix=" Получаю список паков...")
        try:
            return future.result()
        except Exception as e:
            raise QuitRequest(QuitCodes.MODPACK_LIST_PROCESS_FAIL, e,
                       "Произошла ошибка при получении списка паков")
        
def requestModpackData(targetmodpackname:str) -> common.ModpackData|None:
    url = f"{APP_URL}{common.MODPACK_DATA_ROUTE}{targetmodpackname}"
    try:
        modpackresponse = requests.get(url)
        modpackresponse.raise_for_status()
        return modpackresponse.json()
    except Exception as e:
        raise QuitRequest(QuitCodes.MODPACK_DATA_REQUEST_FAIL, e,
                   f"Не удалось получить данные о модпаке {targetmodpackname} ({url})")
        
def getModpackData(targetmodpackname:str) -> common.ModpackData|None:
    logger.info(f"Получаю данные о модпаке {targetmodpackname}")
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(requestModpackData, targetmodpackname)
        while not future.done():
            client.textutils.displaySpinner(suffix=" Получаю данные о модпаке...")
            client.textutils.spinnerSleep()
        client.textutils.displayFinishedSpinner(suffix=" Получаю данные о модпаке...")
        logger.info(f"Получены данные о модпаке {targetmodpackname}")
        try:
            return future.result()
        except Exception as e:
            raise QuitRequest(QuitCodes.MODPACK_DATA_PROCESS_FAIL, e,
                       f"Произошла ошибка при получении данные о паке {targetmodpackname}")

# def pickModpackName(modpacks:list[str]) -> str:
#     logger.info("Выбор пака")
#     print("Какой пак: (введите только номер без пробелов)")
#     for i in range(len(modpacks)):
#         modpackname = modpacks[i]
#         print(f"{str(i)} : {modpackname}")
#     targetmodpackname = modpacks[int(input("> "))]
#     logger.info(f"Выбран модпак {targetmodpackname}")
#     return targetmodpackname

# def pickInstance(instanceslist:list[client.instanceslocator.Instance]) -> client.instanceslocator.Instance:
#     while True:
#         logger.info("Выбор инстанции")
#         print("В какую сборку: (введите только номер без пробелов)")
#         instances = []
#         for instance in instanceslist:
#             instances.append(instance)
#             print(f"{str(len(instances)-1)} : {instance.origin} : {instance.name}")
#         print(f"{Fore.RED}ВНИМАНИЕ: ВСЕ НЕПОДХОДЯЩИЕ МОДЫ БУДУТ УДАЛЕНЫ{Fore.RESET}")
#         try:
#             targetinstance = instances[int(input("> "))]
#         except IndexError as e:
#             continue
#         logger.info(f"Выбрана инстанция {targetinstance}")
#         return targetinstance

class VModPackerInfoData(TypedDict):
    kubejs: None|common.VersionedDownloadableData
    resourcepacks: list[common.VersionedDownloadableData]
    datapacks: list[common.VersionedDownloadableData]

# returns packs that arent already installed
def getNecessaryResourcepacks(progressoutput:dict,
                              vmodpackerinfo:VModPackerInfoData,
                              targetresourcepacks:list[common.VersionedDownloadableData],
                              resourcepacksfolder:Path,
                              candeleteunnecessary:bool) -> list[common.VersionedDownloadableData]:
    necessaryresourcepacks:list[common.VersionedDownloadableData] = deepcopy(targetresourcepacks)
    for existingresourcepackpath in resourcepacksfolder.iterdir():
        if existingresourcepackpath.is_file():
            if existingresourcepackpath.name.split(".")[-1] == "zip":
                packid = existingresourcepackpath.name
                for necessaryresourcepack in necessaryresourcepacks:
                    if necessaryresourcepack["id"] == packid and False: # TODO:implement
                        # installedpack = None
                        # for potentialpackdata in vmodpackerinfo["resourcepacks"]:
                        #     if potentialpackdata["id"] == packid:
                        #         installedpack = potentialpackdata
                        #         break
                        # if installedpack is not None and necessaryresourcepack["build_time"] >= installedpack["build_time"]:
                        #     continue
                        # for potentialpackdata in vmodpackerinfo["resourcepacks"]:
                        #     if potentialpackdata["id"] == packid:
                        #         vmodpackerinfo["resourcepacks"].remove(potentialpackdata)
                        #         break
                        # vmodpackerinfo["resourcepacks"].append({
                        #     "id": packid,
                        #     "build_time": necessaryresourcepack["build_time"]
                        # })
                        necessaryresourcepacks.remove(necessaryresourcepack)
                        logger.info(f"Ресурспак {packid} подходит")
                        break
                else:
                    logger.warning(f"Ресурспак {packid} не подходит")
                    if candeleteunnecessary:
                        existingresourcepackpath.unlink(missing_ok=True)
                progressoutput["current"] += 1
    return necessaryresourcepacks
                        
def installResourcepacks(progressoutput:dict,
                         resourcepackdatas:list[common.VersionedDownloadableData],
                         resourcepacksfolder:Path,
                         loader:str,
                         mcversion:str) -> None:
    for resourcepackdata in resourcepackdatas:
        packid:str = resourcepackdata["id"]
        logger.info(f"Пытаюсь скачать ресурспак {packid}")
        packsource = resourcepackdata["source"]
        match packsource:
            case "vmodpacker":
                installVModPackerResourcepack(packid, resourcepacksfolder, loader, mcversion)
            case _:
                raise QuitRequest(QuitCodes.MISSING_RESOURCEPACK_INSTALL_STRATEGY, None,
                           f"Не найдена стратегия установки ресурспака из источника {packsource}")
        progressoutput["current"] += 1
        
def getNecessaryModFiles(progressoutput:dict, targetmods:list[common.PredicatedDownloadableData], modsfolder:Path, candeleteunnecessary:bool) -> list[dict]:
    necessarymods:list[dict] = deepcopy(targetmods) #type:ignore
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
                
def installModFiles(progressoutput:dict,
                    moddatas:list[dict],
                    modsfolder:Path,
                    loader:str,
                    mcversion:str):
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
                raise QuitRequest(QuitCodes.MISSING_MODFILE_INSTALL_STRATEGY, None,
                           f"Не найдена стратегия установки мода из источника {modsource}")
        progressoutput["current"] += 1
            
def main():
    just_fix_windows_console()
    
    if DEBUG_MODE:
        logger.info("ДЕБАГ МОД")
        print(f"{Fore.RED}Дебаг мод включен, работаю с локальным сервером ({APP_URL}){Fore.RESET}")
    
    print(f"Клиент VModPacker {common.CLIENT_VERSION}")
    
    acceptableversiondata = checkAcceptableVersion()
    if acceptableversiondata is None:
        return
    print(f"Новейшая версия: {acceptableversiondata["newestversion"]}")
    if acceptableversiondata["result"]:
        print(f"{Fore.GREEN}Обновление не требуется{Fore.RESET}")
    else:
        logger.info("Требуется обновить")
        print(f"{Fore.RED}Необходимо обновить VModPacker, открыть сайт с новыми версиями?{Fore.RESET}")
        if client.textutils.yesNo(False):
            logger.info("Пытаюсь обновить")
            webbrowser.open(f"{APP_URL}{common.VERSIONS_PAGE_ROUTE}")
        quit(0)

    print("\n", end="", flush=True)
    modpacks = getModpackList()
    if modpacks is None:
        return

    #targetmodpackname = pickModpackName(modpacks)
    logger.info("Выбор модпака")
    targetmodpackname:str = client.textutils.pickFromDict(
        {str(v): v for v in modpacks},
        "Выберите модпак"
    )
    logger.info(f"Выбран модпак {targetmodpackname}")

    print("\n", end="", flush=True)
    modpackdata = getModpackData(targetmodpackname)
    if modpackdata is None:
        return
    
    loader:str = modpackdata["loader"]
    mcversion:str = modpackdata["mcversion"]
    targetmods:list[common.PredicatedDownloadableData] = modpackdata["mods"]
    targetresourcepacks:list[common.VersionedDownloadableData] = modpackdata["resourcepacks"]
    targetdatapacks:list[common.VersionedDownloadableData] = modpackdata["datapacks"]
    targetkubejs:None|common.VersionedDownloadableData = modpackdata["kubejs"]
    print(f"Получены данные о модпаке {targetmodpackname} для {loader} {mcversion} с {len(targetmods)} модами")

    instanceslist = client.instanceslocator.getInstancesList({
        "loader": loader,
        "mcversion": mcversion
    })
    if len(instanceslist) == 0:
        raise QuitRequest(QuitCodes.MISSING_INSTANCES, None,
                        "Не найдена ни одна инстанция")
    for i in instanceslist:
        try:
            i.testAndThrow(len(targetmods) > 0)
        except client.instanceslocator.MalformedInstanceError as e:
            logger.warning(f"({i.origin}) Ошибочная инстанция {i.name} из-за пути {e.expectedpath}", exc_info=e)
            instanceslist.remove(i)
    
    print("\n", end="", flush=True)
    #targetinstance = pickInstance(instanceslist)
    targetinstance:client.instanceslocator.Instance = client.textutils.pickFromDict(
        {f"{i.origin} : {i.name}": i for i in instanceslist},
        "В какую сборку",
        F"{Fore.RED}ВНИМАНИЕ: ВСЕ НЕПОДХОДЯЩИЕ МОДЫ БУДУТ УДАЛЕНЫ{Fore.RESET}"
    )

    try:
        with open(targetinstance.vmodpackerinfo, "r", encoding=common.FILE_ENCODING) as f:
            vmodpackerinfo:VModPackerInfoData = json.load(f)
    except FileNotFoundError, json.JSONDecodeError:
        vmodpackerinfo:VModPackerInfoData = {
            "kubejs": None,
            "resourcepacks": [],
            "datapacks": []
        }
    
    print("\n", end="", flush=True)
    logger.info(f"Проверка существующих ресурспаков")
    with ThreadPoolExecutor(max_workers=1) as executor:
        progressoutput = {"current":0}
        future = executor.submit(getNecessaryResourcepacks, progressoutput, vmodpackerinfo, targetresourcepacks, targetinstance.resourcepacks, True)
        while not future.done():
            progress = int(100 * progressoutput["current"] / len(targetresourcepacks))
            client.textutils.displaySpinnerProgressBar(progress, suffix=" Проверяю существующие ресурспаки...")
            client.textutils.spinnerSleep()
        client.textutils.displayFinishedSpinnerProgressBar(suffix=" Проверяю существующие ресурспаки...")
        necessaryresourcepacks = future.result()
    
    if len(necessaryresourcepacks) == 0:
        print(f"{Fore.GREEN}{client.textutils.SPINNER_FINISHED_CHAR} Все подходящие ресурспаки уже установлены{Fore.RESET}")
    else:
        with ThreadPoolExecutor(max_workers=1) as executor:
            progressoutput = {"current":0}
            future = executor.submit(installResourcepacks, progressoutput, necessaryresourcepacks, targetinstance.resourcepacks, loader, mcversion)
            totalnecessaryresourcepacks = len(necessaryresourcepacks)
            while not future.done():
                progress = int(100 * progressoutput["current"] / totalnecessaryresourcepacks)
                client.textutils.displaySpinnerProgressBar(progress, suffix=f" Устанавливаю {totalnecessaryresourcepacks} отсутсвующих ресурспаков")
                client.textutils.spinnerSleep()
            client.textutils.displayFinishedSpinnerProgressBar(suffix=f" Устанавливаю {totalnecessaryresourcepacks} отсутсвующих ресурспаков")
        client.optionsmodifier.insertResourcepacks(targetinstance.options, necessaryresourcepacks)

    with open(targetinstance.vmodpackerinfo, "w", encoding=common.FILE_ENCODING) as f:
        json.dump(vmodpackerinfo, f, indent=common.JSON_INDENT)
    
    print("\n", end="", flush=True)
    logger.info(f"Проверка существующих модов")
    with ThreadPoolExecutor(max_workers=1) as executor:
        progressoutput = {"current":0}
        future = executor.submit(getNecessaryModFiles, progressoutput, targetmods, targetinstance.mods, True)
        while not future.done():
            progress = int(100 * progressoutput["current"] / len(targetmods))
            client.textutils.displaySpinnerProgressBar(progress, suffix=" Проверяю существующие моды...")
            client.textutils.spinnerSleep()
        client.textutils.displayFinishedSpinnerProgressBar(suffix=" Проверяю существующие моды...")
        necessarymods = future.result()
    
    if len(necessarymods) == 0:
        print(f"{Fore.GREEN}{client.textutils.SPINNER_FINISHED_CHAR} Все подходящие моды уже установлены{Fore.RESET}")
    else:
        with ThreadPoolExecutor(max_workers=1) as executor:
            progressoutput = {"current":0}
            future = executor.submit(installModFiles, progressoutput, necessarymods, targetinstance.mods, loader, mcversion)
            totalnecessarymods = len(necessarymods)
            while not future.done():
                progress = int(100 * progressoutput["current"] / totalnecessarymods)
                client.textutils.displaySpinnerProgressBar(progress, suffix=f" Устанавливаю {totalnecessarymods} отсутсвующих модов...")
                client.textutils.spinnerSleep()
            client.textutils.displayFinishedSpinnerProgressBar(suffix=f" Устанавливаю {totalnecessarymods} отсутсвующих модов...")

if __name__ == "__main__":
    try:
        logging.basicConfig(
            filename=LOG_PATH,
            encoding="utf-8",
            filemode="w",
            level=logging.INFO,
            force=True,
            format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        )
        main()
        print("\nТеперь можно закрыть это окно")
        input()
    except KeyboardInterrupt:
        quit(0)
    except QuitRequest as e:
        logger.critical(f"Произошел запрос на выход с кодом {e.quitcodename}:\n\"{e.message}\"", exc_info=e.exc_info)
        print(f"\n{Fore.RED}Произошла критическая ошибка приложения ({e.quitcodename}):\n")
        print(f"\"{e.message}\"")
        print(f"\nДетали ошибки сохранены в лог ({str(LOG_PATH)})")
        print(f"{Fore.RESET}Открыть сайт с репортом ошибок? Это сильно поможет нам починить ошибку")
        if client.textutils.yesNo(False):
            webbrowser.open(f"{APP_URL}{common.ISSUES_PAGE_ROUTE}")
        print("Можно закрыть это окно")
        input()
    except Exception as e:
        logger.critical("Произошла неизвестная ошибка", exc_info=e)
        print(f"{Fore.RED}Ошибка {e.__class__.__name__}{Fore.RESET}")