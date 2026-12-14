from colorama import Fore
from time import sleep
from itertools import cycle
import sys
from typing import Any

SPINNER_FINISHED_CHAR = "*"
SPINNER_ANIM_SEQ = cycle(["|","/","-","\\"])
SPINNER_ANIM_SPEED = 0.2

def spinnerSleep():
    sleep(SPINNER_ANIM_SPEED)

def displaySpinner(prefix:str="", suffix:str=""):
    sys.stdout.write(f"\r{Fore.YELLOW}{prefix}{next(SPINNER_ANIM_SEQ)}{suffix}{Fore.RESET}")
    sys.stdout.flush()
    
def displayFinishedSpinner(prefix:str="", suffix:str=""):
    sys.stdout.write(f"\r{Fore.GREEN}{prefix}{SPINNER_FINISHED_CHAR}{suffix}{Fore.RESET}\n")
    sys.stdout.flush()

PROGRESS_BAR_CHAR_COUNT = 35
PROGRESS_BAR_FILL_CHAR = "-"

def displaySpinnerProgressBar(progress:int=0, prefix:str="", suffix:str=""):
    charcnt = int(progress * PROGRESS_BAR_CHAR_COUNT / 100)
    sys.stdout.write(f"\r{Fore.YELLOW}{prefix}{next(SPINNER_ANIM_SEQ)} [{PROGRESS_BAR_FILL_CHAR*charcnt}{" "*(PROGRESS_BAR_CHAR_COUNT-charcnt)}]{suffix}{Fore.RESET}")
    sys.stdout.flush()
    
def displayFinishedSpinnerProgressBar(prefix:str="", suffix:str=""):
    sys.stdout.write(f"\r{Fore.GREEN}{prefix}{SPINNER_FINISHED_CHAR} [{PROGRESS_BAR_FILL_CHAR*PROGRESS_BAR_CHAR_COUNT}]{suffix}{Fore.RESET}\n")
    sys.stdout.flush()
    
def yesNo(preferyes:bool) -> bool:
    yesv = "да"
    nov = "нет"
    ans = input(f"({yesv}/{nov})> ")
    v = ans.lower().rstrip().lstrip()
    if preferyes:
        if v == nov:
            return False
        return True
    else:
        if v == yesv:
            return True
        return False
    
def pickFromDict(d:dict[str, Any], text:str, suffix:str="") -> Any:
    while True:
        print(f"{text}: (введите только номер без пробелов)")
        values = []
        for name, value in d.items():
            values.append(value)
            print(f"{str(len(values)-1)} : {name}")
        if suffix != "":
            print(suffix)
        try:
            target = values[int(input("> "))]
        except IndexError as e:
            continue
        return target
        
if __name__ == "__main__":
    print(yesNo(False))
    print(yesNo(True))
    print(pickFromDict({
        "a : B": "123",
        "a : C": "574"
    }, "Выбери че то", "Внимание какое то"))
    # while True:
    #     displaySpinner(suffix=" Загрузка чего то...")