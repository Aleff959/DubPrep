# -*- coding: utf-8 -*-
"""
Script de Build Automatizado do DubPrep (.exe autossuficiente via PyInstaller)
- Compacta a build anterior em Documentos\\builds\\ antes de compilar a nova.
- Embute patches_capitalismo_e_liberdade.json dentro do .exe (--add-data).
- Controla numeração de compilação, alteração máxima de 1 versão por dia e codinomes A-Z
  (personagens com habilidade de raio, prioritariamente personagens negros).
"""

import os
import re
import sys
import json
import shutil
import zipfile
import subprocess
from datetime import datetime, date

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = r"c:\Users\Alpha\OneDrive\Documentos"
BUILDS_ARCHIVE_DIR = os.path.join(DOCS_DIR, "builds")
DUB_DIR = r"D:\Desktop\Dub"
APP_SCRIPT = os.path.join(PROJ_DIR, "dubprep_app.py")
STATE_FILE = os.path.join(PROJ_DIR, "version_state.json")
PATCHES_SRC = os.path.join(DUB_DIR, "patches_capitalismo_e_liberdade.json")
OCR_DICT_SRC = os.path.join(DUB_DIR, "dicionario_ocr_ptbr.json")
DIST_EXE = os.path.join(PROJ_DIR, "dist", "DubPrep.exe")
FINAL_EXE = os.path.join(DUB_DIR, "DubPrep.exe")

# Codinomes A-Z: personagens com habilidade de raio (prioritariamente personagens negros)
LIGHTNING_CODENAMES = {
    1: "Aqualad",            # A - Kaldur'ahm (negro, bioeletricidade/raios)
    2: "Black Lightning",    # B - Jefferson Pierce / Raio Negro (negro, raios)
    3: "Coldcast",           # C - Nathan Jones (negro, eletromagnetismo/raios)
    4: "Darui",              # D - Ninja da Nuvem, Raiton / Raio Negro (negro)
    5: "Electro",            # E - Eletricidade pura / raios
    6: "Feedback",           # F - Condutor e disparo de raios
    7: "Grid",               # G - Contraparte cibernética de Victor Stone (descargas elétricas)
    8: "Heihachi",           # H - Aura de trovão/raio
    9: "Indra",              # I - Divindade/criador da flecha de raio
    10: "Jennifer Pierce",   # J - Lightning (negra, filha do Raio Negro)
    11: "Killer Bee",        # K - Ninja da Nuvem, Liberação de Raio (negro)
    12: "Lightning",         # L - Jennifer Pierce (negra, eletricidade pura)
    13: "Miles Morales",     # M - Homem-Aranha (negro, Venom Blast bioelétrico)
    14: "Nubia",             # N - Amazona negra (armas/relâmpagos de Zeus)
    15: "Ororo Munroe",      # O - Tempestade (negra, domínio dos raios)
    16: "Pulse",             # P - Pulsos elétricos
    17: "Quetzalcoatl",      # Q - Serpente emplumada dos ventos e trovões
    18: "Raikage",           # R - A, Quarto Raikage (negro, armadura de raio)
    19: "Static",            # S - Super Choque / Virgil Hawkins (negro, eletromagnetismo/raios)
    20: "Tempestade",        # T - Ororo Munroe (negra, raios)
    21: "Urien",             # U - Trovões e Aegis/relâmpagos metálicos
    22: "Virgil Hawkins",    # V - Super Choque (negro, raios)
    23: "Wallace West",      # W - Kid Flash (negro, raios da Força de Aceleração)
    24: "Xango",             # X - Orixá dos raios e trovões
    25: "Yoruichi",          # Y - Shunko Raijin Senkei (deusa do trovão)
    26: "Zeus",              # Z - Raios
}


def get_codename(build_num: int) -> str:
    idx = ((build_num - 1) % 26) + 1
    return LIGHTNING_CODENAMES[idx]


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        return json.load(open(STATE_FILE, "r", encoding="utf-8"))
    # Estado da build anterior já lançada (1.0.0 | Comp. 1 | Aqualad)
    return {
        "version": "1.0.0",
        "build": 1,
        "codename": "Aqualad",
        "last_version_bump_date": "",
    }


def bump_version(ver: str, level: str) -> str:
    major, minor, patch = [int(x) for x in ver.split(".")]
    if level == "major":
        return f"{major + 1}.0.0"
    if level == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def archive_previous_build(prev_state: dict):
    if not os.path.exists(FINAL_EXE):
        return
    os.makedirs(BUILDS_ARCHIVE_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_code = prev_state.get("codename", "Anterior").replace(" ", "_")
    zip_name = f"DubPrep_{prev_state['version']}_Comp{prev_state['build']}_{safe_code}_{ts}.zip"
    zip_path = os.path.join(BUILDS_ARCHIVE_DIR, zip_name)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(FINAL_EXE, arcname="DubPrep.exe")
        manifest_p = os.path.join(DUB_DIR, "update_manifest.json")
        if os.path.exists(manifest_p):
            zf.write(manifest_p, arcname="update_manifest.json")
    print(f"Build anterior compactada em Documentos\\builds: {zip_path}")


def sync_app_constants(version: str, build_num: int, codename: str):
    code = open(APP_SCRIPT, "r", encoding="utf-8").read()
    code = re.sub(r'^APP_VERSION\s*=\s*".*"', f'APP_VERSION = "{version}"', code, flags=re.M)
    code = re.sub(r"^APP_BUILD\s*=\s*\d+", f"APP_BUILD = {build_num}", code, flags=re.M)
    code = re.sub(r'^APP_CODENAME\s*=\s*".*"', f'APP_CODENAME = "{codename}"', code, flags=re.M)
    open(APP_SCRIPT, "w", encoding="utf-8").write(code)


def main():
    level = "minor"
    for arg in sys.argv[1:]:
        if arg in ("major", "minor", "patch"):
            level = arg

    prev = load_state()
    archive_previous_build(prev)

    today = date.today().isoformat()
    new_build = int(prev["build"]) + 1
    if prev.get("last_version_bump_date") != today:
        new_version = bump_version(prev["version"], level)
        bump_date = today
    else:
        new_version = prev["version"]
        bump_date = prev["last_version_bump_date"]

    new_codename = get_codename(new_build)
    sync_app_constants(new_version, new_build, new_codename)

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name", "DubPrep",
    ]
    if os.path.exists(PATCHES_SRC):
        cmd.extend(["--add-data", f"{PATCHES_SRC};."])
    if os.path.exists(OCR_DICT_SRC):
        cmd.extend(["--add-data", f"{OCR_DICT_SRC};."])
    cmd.append(APP_SCRIPT)

    print(f"Compilando DubPrep ({new_version} | Comp. {new_build}) — Codinome: {new_codename} ...")
    subprocess.run(cmd, cwd=PROJ_DIR, check=True)

    os.makedirs(DUB_DIR, exist_ok=True)
    shutil.copy2(DIST_EXE, FINAL_EXE)

    new_state = {
        "version": new_version,
        "build": new_build,
        "codename": new_codename,
        "last_version_bump_date": bump_date,
    }
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(new_state, f, ensure_ascii=False, indent=2)

    manifest = {
        "app": "DubPrep",
        "version": new_version,
        "build": new_build,
        "codename": new_codename,
        "exe_path": FINAL_EXE,
        "updated_at": datetime.now().isoformat(timespec="seconds"),
    }
    with open(os.path.join(DUB_DIR, "update_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(f"\nOK! Executável ({new_version} | Comp. {new_build}) [{new_codename}] salvo em: {FINAL_EXE}")


if __name__ == "__main__":
    main()
