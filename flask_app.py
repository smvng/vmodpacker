from flask import Flask, jsonify, render_template
from pathlib import Path
from os import environ
import json
import common

app = Flask(__name__)

REPO_LINK = "https://github.com/smvng/vmodpacker"
REPO_RELEASES_LINK = f"{REPO_LINK}/releases"
REPO_ISSUES_LINK = f"{REPO_LINK}/issues"
if app.static_folder is None:
    quit(64)
STATIC_PATH = Path(app.static_folder)
MODPACKS_PATH = STATIC_PATH / "modpacks"
VERSIONS_PATH = STATIC_PATH / "versions"

@app.route(f"{common.VERSION_ACCEPTABLE_ROUTE}<version>")
def getversionacceptable(version:str):
    acceptable = version == common.CLIENT_VERSION
    if not acceptable:
        acceptable = version in ["1.2.0", "1.2.1", "1.2.2"] # TODO:add version parsing
    return jsonify({
        "result": acceptable,
        "newestversion": common.CLIENT_VERSION
    }), 200

@app.route(common.VERSIONS_PAGE_ROUTE)
def versionspage():
    return render_template("redirect.html.jinja", redirect_name="Релизы VModPacker", redirect_link=REPO_RELEASES_LINK), 302
    # versions = []
    # for versionpath in VERSIONS_PATH.iterdir():
    #     if versionpath.is_file():
    #         if versionpath.name != ".gitignore":
    #             versions.append({
    #                 "name": versionpath.name,
    #                 "link": f"{app.static_url_path}/versions/{versionpath.name}"
    #             })
    # return render_template("versions.html.jinja",
    #                        repo_link=REPO_LINK,
    #                        noversions=len(versions) == 0,
    #                        versions=versions), 200

@app.route(common.ISSUES_PAGE_ROUTE)
def issuespage():
    return render_template("redirect.html.jinja", redirect_name="Проблемы VModPacker", redirect_link=REPO_ISSUES_LINK), 302

@app.route(common.MODPACK_LIST_ROUTE)
def getmodpacks():
    modpacks = []
    for modpackpath in MODPACKS_PATH.iterdir():
        if modpackpath.is_file():
            if modpackpath.name != ".gitignore":
                modpacks.append(modpackpath.name)
    return jsonify(modpacks), 200

@app.route(f"{common.MODPACK_DATA_ROUTE}<modpackname>")
def getmodpackdata(modpackname:str):
    modpackpath = MODPACKS_PATH / modpackname
    if not modpackpath.is_file():
        return jsonify({"message": "Модпак не найден"}), 404
    with open(modpackpath, "r", encoding=common.FILE_ENCODING) as f:
        raw = f.read()
        data = json.loads(raw)
        return jsonify(data), 200

if __name__ == "__main__":
    if "PYTHONANYWHERE_DOMAIN" not in environ: # we all start somewhere...
        app.run(debug=True, port=common.SERVER_DEBUG_PORT)