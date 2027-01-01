"""
Gera o manifesto e o delta (arquivos mudados vs versao anterior) p/ auto-update. ADR-0004.

Uso:
    python build/make_delta.py <versao>                  # baseline: so escreve o manifesto
    python build/make_delta.py <versao> <versao_anterior># gera delta-<versao>.zip + update.json
    python build/make_delta.py --variant cpu <versao> [<versao_anterior>]
    python build/make_delta.py <versao> <versao_anterior> --from-dir PASTA
        # compara com a versao anterior instalada em PASTA (sem o manifesto dela) e confere que
        # anterior + delta = versao nova. Aplica o delta em PASTA. E o que o workflow de release usa.

A variante CPU tem trilha propria (dist/Ditar-CPU, manifest-cpu-*, delta-cpu-*, update-cpu.json).
Os nomes sem sufixo sao os da CUDA: e o que os clientes ja instalados procuram.

Le o bundle de build/dist/Ditar. Guarda manifestos em build/manifests/ (precisam persistir
entre releases p/ calcular o proximo delta). Saidas de publicacao em build/delta-output/.
"""

import argparse
import hashlib
import json
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))  # .../build
DIST = os.path.join(ROOT, "dist")
MANI_DIR = os.path.join(ROOT, "manifests")
OUT = os.path.join(ROOT, "delta-output")
SKIP = {"ditar.log", "config.json"}  # dados locais, fora do bundle


def fhash(p: str) -> str:
    m = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            m.update(c)
    return m.hexdigest()


def build_manifest(dist: str) -> dict:
    mani = {}
    for dp, _, fns in os.walk(dist):
        for fn in fns:
            if fn in SKIP:
                continue
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, dist)
            mani[rel] = {"sha256": fhash(full), "size": os.path.getsize(full)}
    return mani


def apply_and_check(zip_path: str, prev_dir: str, mani: dict) -> None:
    """Aplica o delta sobre a versao anterior e exige o bundle novo, arquivo por arquivo."""
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(prev_dir)
    got = build_manifest(prev_dir)
    bad = [r for r, i in mani.items() if got.get(r) != i]
    if bad:
        sys.exit(f"ERRO: anterior + delta difere da versao nova em {len(bad)} arquivos: {bad[:10]}")
    print(f"anterior + delta = versao nova, conferido por hash em {len(mani)} arquivos")


def main() -> None:
    ap = argparse.ArgumentParser(description="Gera o manifesto e o delta de uma versao (ADR-0004).")
    ap.add_argument("version", metavar="versao")
    ap.add_argument("from_version", metavar="versao_anterior", nargs="?")
    ap.add_argument("--variant", choices=["cuda", "cpu"], default="cuda")
    ap.add_argument("--from-dir", metavar="PASTA", help="versao anterior instalada, no lugar do manifesto dela")
    args = ap.parse_args()
    if args.from_dir and not args.from_version:
        ap.error("--from-dir exige a versao_anterior")
    version, from_version = args.version, args.from_version
    dist = os.path.join(DIST, "Ditar-CPU" if args.variant == "cpu" else "Ditar")
    tag = "cpu-" if args.variant == "cpu" else ""
    if not os.path.isdir(dist):
        sys.exit(f"ERRO: bundle nao encontrado: {dist}")
    os.makedirs(MANI_DIR, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)

    mani = build_manifest(dist)
    json.dump(mani, open(os.path.join(MANI_DIR, f"manifest-{tag}{version}.json"), "w"))
    print(f"manifest-{tag}{version}.json: {len(mani)} arquivos")

    if not from_version:
        print("(baseline — sem delta)")
        return

    if args.from_dir:
        prev = build_manifest(args.from_dir)
        if not prev:
            sys.exit(f"ERRO: versao anterior nao encontrada em {args.from_dir}")
    else:
        prevp = os.path.join(MANI_DIR, f"manifest-{tag}{from_version}.json")
        if not os.path.exists(prevp):
            sys.exit(f"ERRO: manifesto anterior nao encontrado: {prevp}")
        prev = json.load(open(prevp))
    changed = [r for r, i in mani.items() if prev.get(r, {}).get("sha256") != i["sha256"]]

    zp = os.path.join(OUT, f"delta-{tag}{version}.zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in changed:
            z.write(os.path.join(dist, rel), rel)
    json.dump(
        {"version": version, "from_version": from_version, "delta": f"delta-{tag}{version}.zip"},
        open(os.path.join(OUT, "update-cpu.json" if tag else "update.json"), "w"),
    )
    print(f"delta-{tag}{version}.zip: {len(changed)} arquivos, {os.path.getsize(zp)/1048576:.1f} MB (de {from_version})")
    for rel in changed[:10]:
        print("   +", rel)
    if args.from_dir:
        apply_and_check(zp, args.from_dir, mani)


if __name__ == "__main__":
    main()
