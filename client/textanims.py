from colorama import Fore
from time import sleep
from itertools import cycle
import sys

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
        
if __name__ == "__main__":
    p = 0
    while p <= 100:
        displaySpinnerProgressBar(p, suffix=" Делаю че то...")
        p += 4
        sleep(SPINNER_ANIM_SPEED)
    displayFinishedSpinnerProgressBar(suffix=" Делаю че то...")
    print("Готово")
    input()
    # while True:
    #     displaySpinner(suffix=" Загрузка чего то...")