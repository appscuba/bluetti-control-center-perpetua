#!/usr/bin/env python3
"""Patch the 3.4.0 APK to ignore only the local expiry date branch."""
from __future__ import annotations
import argparse
import re
import shutil
import subprocess
from pathlib import Path

OLD_PACKAGE = "com.daikel.bluettielite"
NEW_PACKAGE = "com.daikel.bluettielite.perpetua"
VERSION_CODE = "356"
VERSION_NAME = "3.4.1-perpetua"
METHOD_HEADER = ".method public final b()Lb0/h;"


def run(cmd: list[str]) -> None:
    print("+", " ".join(map(str, cmd)))
    subprocess.run(cmd, check=True)


def patch_method(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    start = text.find(METHOD_HEADER)
    if start < 0:
        raise SystemExit(f"No se encontró {METHOD_HEADER} en {path}")
    end = text.find(".end method", start)
    if end < 0:
        raise SystemExit("Método b() sin cierre .end method")
    end += len(".end method")
    method = text[start:end]
    expiry = method.find("    instance-of v0, v1, Ls1/k;")
    caducada = method.find('const-string v1, "caducada"')
    if expiry < 0 or caducada < expiry or "    return-object v0" not in method[expiry:]:
        raise SystemExit("La estructura esperada de validación/caducidad no coincide; no se aplicó ningún parche")
    replacement = method[:expiry] + (
        "    # Variante local permanente: se conserva el resultado del validador; "
        "se omite solo la comparación de fecha.\n"
        "    return-object v1\n"
        ".end method"
    )
    path.write_text(text[:start] + replacement + text[end:], encoding="utf-8")


def patch_identity(decoded: Path) -> None:
    manifest = decoded / "AndroidManifest.xml"
    text = manifest.read_text(encoding="utf-8")
    if f'package="{OLD_PACKAGE}"' not in text:
        raise SystemExit("El paquete del APK de entrada no coincide con 3.4.0 esperado")
    text = text.replace(f'package="{OLD_PACKAGE}"', f'package="{NEW_PACKAGE}"', 1)
    text = text.replace(f'{OLD_PACKAGE}.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION', f'{NEW_PACKAGE}.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION')
    text = text.replace(f'{OLD_PACKAGE}.fileprovider', f'{NEW_PACKAGE}.fileprovider')
    text = text.replace(f'{OLD_PACKAGE}.androidx-startup', f'{NEW_PACKAGE}.androidx-startup')
    text = text.replace('android:label="Bluetti Control Center"', 'android:label="Bluetti Control Center - Perpetua"', 1)
    manifest.write_text(text, encoding="utf-8")

    yml = decoded / "apktool.yml"
    ytext = yml.read_text(encoding="utf-8")
    ytext, count_code = re.subn(r"(?m)^  versionCode: 355$", f"  versionCode: {VERSION_CODE}", ytext, count=1)
    ytext, count_name = re.subn(r"(?m)^  versionName: 3\.4\.0$", f"  versionName: {VERSION_NAME}", ytext, count=1)
    if count_code != 1 or count_name != 1:
        raise SystemExit("No se pudo fijar versionCode/versionName del APK base")
    yml.write_text(ytext, encoding="utf-8")

    # Distinct custom broadcast actions let the original and clone coexist.
    for smali in decoded.rglob("*.smali"):
        source = smali.read_text(encoding="utf-8")
        updated = re.sub(
            r'(?<=")com\.daikel\.bluettielite\.(?=(?:notif|widget|alerts)\.)',
            NEW_PACKAGE + ".",
            source,
        )
        if updated != source:
            smali.write_text(updated, encoding="utf-8")


def verify_decoded(decoded: Path) -> None:
    manifest = (decoded / "AndroidManifest.xml").read_text(encoding="utf-8")
    if f'package="{NEW_PACKAGE}"' not in manifest or f'{NEW_PACKAGE}.fileprovider' not in manifest:
        raise SystemExit("Falló la comprobación estática de paquete/autoridad del APK reconstruido")
    smali = next(decoded.rglob("s1/e.smali"), None)
    if smali is None:
        raise SystemExit("No se encontró la clase de licencia en el APK reconstruido")
    text = smali.read_text(encoding="utf-8")
    start = text.find(METHOD_HEADER)
    end = text.find(".end method", start)
    method = text[start:end]
    if '"caducada"' in method or "    instance-of v0, v1, Ls1/k;" in method:
        raise SystemExit("La verificación estática detectó que la rama de caducidad sigue presente")
    if "Ls1/i;->d(Ljava/lang/String;Ljava/lang/String;J)Lb0/h;" not in method:
        raise SystemExit("La llamada al validador de firma/dispositivo no está presente")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--apktool", required=True, type=Path)
    parser.add_argument("--aapt", required=True, type=Path, help="AAPT2 externo para la recompilación")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    for p in (args.input, args.apktool, args.aapt):
        if not p.is_file():
            raise SystemExit(f"Falta el archivo requerido: {p}")
    shutil.rmtree(args.work, ignore_errors=True)
    decoded = args.work / "decoded"
    run(["java", "-jar", str(args.apktool), "d", "-f", str(args.input), "-o", str(decoded)])
    smali = next(decoded.rglob("s1/e.smali"), None)
    if smali is None:
        raise SystemExit("No se encontró la clase de licencia esperada")
    patch_method(smali)
    patch_identity(decoded)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    run(["java", "-jar", str(args.apktool), "b", str(decoded), "--aapt", str(args.aapt), "-o", str(args.output)])

    verify_dir = args.work / "verify"
    run(["java", "-jar", str(args.apktool), "d", "-f", str(args.output), "-o", str(verify_dir)])
    verify_decoded(verify_dir)
    print(f"Verificación estática aprobada: {args.output}")


if __name__ == "__main__":
    main()
