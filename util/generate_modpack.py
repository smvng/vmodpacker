TARGET_NAME = "syncorigin" # insert your instance name here

import client.vmodpacker
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from time import time

RESOURCEPACK_PACKFORMATS = {
    "1.21.1": 34
}
DATAPACK_PACKFORMATS = {
    
}

VMODPACKER_MODIDS = [
    "arselemental"
]

MODRINTH_SOURCEID_REMAPS = {
    "arsnouveau": "ars-nouveau",
    "chatheads": "chat-heads",
    "dynamicfps": "dynamic-fps",
    "ferritecore": "ferrite-core",
    "lambdynlights": "lambdynamiclights",
    "skinlayers3d": "3dskinlayers",
    "xaerominimap": "xaeros-minimap",
    "xaeroworldmap": "xaeros-world-map"
}

TARGET = client.vmodpacker.instancespath / TARGET_NAME
TARGET_MODS = TARGET / "mods"
TARGET_RESOURCEPACKS = TARGET / "resourcepacks"
TARGET_SAVES = TARGET / "saves"
OUT_PATH = Path(__file__).resolve().parent / "generate_modpack_out"
OUT_FILE = OUT_PATH / TARGET_NAME
OUT_REPACKED_PACKS = OUT_PATH / "repacked_packs"

REPACKED_PACK_NAME = f"v-repackaged-{client.vmodpacker.safeName(TARGET_NAME)}.zip"

OUT_PATH.mkdir(exist_ok=True, parents=True)
OUT_REPACKED_PACKS.mkdir(exist_ok=True, parents=True)

LOADER = "neoforge"
MCVERSION = "1.21.1"

def main():
    mods = []
    for existingmodfilepath in TARGET_MODS.iterdir():
        if existingmodfilepath.is_file():
            if existingmodfilepath.name.split(".")[-1] == "jar":
                modsinfos = client.vmodpacker.getModJarInfos(existingmodfilepath)
                if modsinfos is None:
                    print(f"failed to find mod info for {existingmodfilepath.name}")
                    continue
                for moddata in modsinfos:
                    modid = client.vmodpacker.safeName(moddata["modid"])
                    modversion = ""#moddata["modversion"]
                    if modversion == "${file.jarVersion}":
                        modversion = ""
                    sourceid = modid
                    source = "modrinth"
                    if modid in VMODPACKER_MODIDS:
                        source = "vmodpacker"
                    if source == "modrinth":
                        if MODRINTH_SOURCEID_REMAPS.get(modid) is not None:
                            sourceid = MODRINTH_SOURCEID_REMAPS.get(modid)
                    print(modid, modversion)
                    mods.append({
                        "id": modid,
                        "version_predicate": modversion,
                        "source": source,
                        "sourceid": sourceid
                    })

    # for savepath in TARGET_SAVES.iterdir():
    #     if savepath.is_dir():
    #         datapackspath = savepath / "datapacks"
    #         for datapackpath in datapackspath.iterdir():
    #             if datapackpath.is_file():
    #                 print(f"ziplike datapack {datapackpath.name}")
    #                 datapacks.append({
    #                     "id": datapackpath.name,
    #                     "source": "vmodpacker"
    #                 })
    #             elif datapackpath.is_dir():
    #                 print(f"folderlike datapack {datapackpath.name}")
    #                 packid = f"{datapackpath.name}.zip"
    #                 datapacks.append({
    #                     "id": packid,
    #                     "source": "vmodpacker"
    #                 })
    #                 with ZipFile(OUT_REPACKED_PACKS / "datapack" / packid, "w", ZIP_DEFLATED) as zf:
    #                     for content in datapackpath.rglob("*"):
    #                         if content.is_file():
    #                             zf.write(content, arcname=content.relative_to(datapackpath))

    hasanyresourcepacks = False
    for existingresourcepackpath in TARGET_RESOURCEPACKS.iterdir():
        if existingresourcepackpath.is_file():
            if existingresourcepackpath.name.split(".")[-1] == "zip":
                hasanyresourcepacks = True
                break
        elif existingresourcepackpath.is_dir():
            hasanyresourcepacks = True
            break
    resourcepackcount = 0
    if hasanyresourcepacks:
        with ZipFile(OUT_REPACKED_PACKS / REPACKED_PACK_NAME, "w", ZIP_DEFLATED) as zf:
            containedpacks = []
            for existingresourcepackpath in TARGET_RESOURCEPACKS.iterdir():
                if existingresourcepackpath.is_file():
                    if existingresourcepackpath.name.split(".")[-1] == "zip":
                        print(f"packaging ziplike resourcepack {existingresourcepackpath.name}") # TODO
                        resourcepackcount += 1
                elif existingresourcepackpath.is_dir():
                    print(f"packaging folderlike resourcepack {existingresourcepackpath.name}")
                    resourcepackcount += 1
                    assetspath = existingresourcepackpath / "assets"
                    for content in assetspath.rglob("*"):
                        if content.is_file():
                            zf.write(content, arcname=content.relative_to(existingresourcepackpath))
            zf.writestr("pack.mcmeta", json.dumps({
                "pack_format": RESOURCEPACK_PACKFORMATS[MCVERSION],
                "description": f"VModPacker Репак с {resourcepackcount} ресурспаками"
            }, ensure_ascii=False))
            zf.writestr("contained resourcepacks.txt", "Contained Packs:") # TODO
            
    if resourcepackcount > 0:
        finalresourcepacks = [
            {
                "id": REPACKED_PACK_NAME,
                "source": "vmodpacker",
                "build_time": int(time())
            }
        ]
    else:
        finalresourcepacks = []
    finaldatapacks = []
            
    with open(OUT_FILE, "w") as f:
        json.dump({
            "loader": LOADER,
            "version": MCVERSION,
            "resourcepacks": finalresourcepacks,
            "datapacks": finaldatapacks,
            "mods": mods
        }, f, indent=4)

if __name__ == "__main__":
    main()