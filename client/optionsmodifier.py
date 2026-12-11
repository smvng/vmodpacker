from pathlib import Path

def insertResourcepacks(optionspath:Path, targetpacks:list[dict]):
    raw = ""
    with open(optionspath, "r") as f:
        raw = f.read()
    starti = raw.find("resourcePacks")
    if starti == -1:
        return
    endi = raw.find("\n", starti)
    newdata = "resourcePacks:[\"vanilla\",\"mod_resources\""
    for pack in targetpacks:
        newdata = newdata + f",\"file/{pack["id"]}\""
    new = raw[:starti] + newdata + "]" + raw[endi:]
    with open(optionspath, "w") as f:
        f.write(new)