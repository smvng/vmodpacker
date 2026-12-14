from pathlib import Path
from typing import TypedDict

PROJECT_ROOT_PATH = Path(__file__).parent.resolve()
JSON_INDENT = 4
FILE_ENCODING = "utf-8"

CLIENT_VERSION = "1.2.3"

SERVER_DEBUG_PORT = 5555

VERSION_ACCEPTABLE_ROUTE = "/versionacceptable/"
VERSIONS_PAGE_ROUTE = "/versions"
ISSUES_PAGE_ROUTE = "/issues"
MODPACK_LIST_ROUTE = "/modpacks"
MODPACK_DATA_ROUTE = "/modpackdata/"

class DownloadableData(TypedDict):
    id: str
    source: str
    sourceid: str
    
class VersionedDownloadableData(DownloadableData):
    version: int
    
class PredicatedDownloadableData(DownloadableData):
    version_predicate: str
    
class ModpackData(TypedDict):
    loader: str
    mcversion: str
    kubejs: None|VersionedDownloadableData
    resourcepacks: list[VersionedDownloadableData]
    datapacks: list[VersionedDownloadableData]
    mods: list[PredicatedDownloadableData]