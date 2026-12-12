#!/usr/bin/env python3
"""Deterministyczny build zipa release'owego rozszerzenia arkadia_truwer (WWW).

Wejscie: katalog zrodlowy zawierajacy arkadia_truwer/{truwer.js,manifest.json}
(zrodlo prawdy zyje w zipach w releases/; ten skrypt je odtwarza).
Wyjscie: releases/arkadia_truwer_<wersja>.zip (WYŁACZNIE zip — wejscie dla
podpisu AMO). Nie wolno tu tworzyc .xpi: niepodpisany plik o tej nazwie
jest odrzucany przez Firefoksa jako "uszkodzony dodatek" (incydent
2026-12-12). Podpisany XPI z AMO do releases/ wstawia workflow
(job sync-xpi po deployu na Pages), spojnosc pilnuje
tests/release_xpi_signed.test.mjs. Wpisy sortowane, timestampy sztywne
(1980-01-01), stale uprawnienia, STORED; podwojny build =
identyczny SHA-256.

Uzycie:
  python3 scripts/make_release_zip.py <katalog_zrodlowy> <wersja>
Przyklad (nowa wersja 1.0.9):
  mkdir src && cp -r arkadia_truwer src/   # po edycji truwer.js/manifest.json
  python3 scripts/make_release_zip.py src 1.0.9
  -> releases/arkadia_truwer_1_0_9.zip; potem: git add releases/*.zip && push
     (workflow Pages zbuduje dist/, podpisze XPI i zsynchronizuje go
     z powrotem do releases/ sam)
"""
import hashlib
import os
import re
import sys
import zipfile

PKG = "arkadia_truwer"
FILES = ["truwer.js", "manifest.json"]
FIXED_DATE = (1980, 1, 1, 0, 0, 0)
DIR_ATTR = 0o40775 << 16
FILE_ATTR = 0o100644 << 16


def write_entry(zf, arcname, data=None):
    zi = zipfile.ZipInfo(arcname, date_time=FIXED_DATE)
    if data is None:
        zi.external_attr = DIR_ATTR
        zf.writestr(zi, b"")
    else:
        zi.external_attr = FILE_ATTR
        zi.compress_type = zipfile.ZIP_STORED
        zf.writestr(zi, data)


def build(src_root, version, out_path):
    pkg_dir = os.path.join(src_root, PKG)
    for name in FILES:
        if not os.path.isfile(os.path.join(pkg_dir, name)):
            raise SystemExit("BLAD: brak " + os.path.join(pkg_dir, name))
    with zipfile.ZipFile(out_path, "w") as zf:
        write_entry(zf, PKG + "/")
        for name in sorted(FILES):
            with open(os.path.join(pkg_dir, name), "rb") as f:
                write_entry(zf, PKG + "/" + name, f.read())
    h = hashlib.sha256()
    with open(out_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    print(h.hexdigest() + "  " + out_path)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src_root, version = sys.argv[1], sys.argv[2]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit("BLAD: wersja ma byc w formacie X.Y.Z, dostalem: " + version)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(here, "releases"), exist_ok=True)
    base = os.path.join(here, "releases", PKG + "_" + version.replace(".", "_"))
    build(src_root, version, base + ".zip")
    # Uwaga: celowo BRAK kopii .xpi — patrz docstring. XPI = tylko
    # podpisany artefakt z AMO, wstawiany przez job sync-xpi w workflow.


if __name__ == "__main__":
    main()
