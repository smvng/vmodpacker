from pathlib import Path

PROJECT_ROOT_PATH = Path(__file__).parent.resolve()

CLIENT_DEBUG_MODE = True # FIXME:this is bad but i dont know what to replace it with
CLIENT_VERSION = "1.2.0"

SERVER_DEBUG_PORT = 5555

VERSION_ACCEPTABLE_ROUTE = "/versionacceptable/"
VERSIONS_PAGE_ROUTE = "/versions"
MODPACK_LIST_ROUTE = "/modpacks"
MODPACK_DATA_ROUTE = "/modpackdata/"