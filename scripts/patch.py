#!/usr/bin/env python3
"""Build the 3.4.3 local-full-access variant with relay disabled."""
from __future__ import annotations
import argparse
import re
import shutil
import subprocess
from pathlib import Path

OLD_PACKAGE = "com.daikel.bluettielite"
NEW_PACKAGE = "com.daikel.bluettielite.perpetua"
VERSION_CODE = "358"
VERSION_NAME = "3.4.3-perpetua"
LOCAL_STATE_HEADER = ".method public final e()Ls1/d;"
REMOTE_STATE_HEADER = ".method public final remoteState()Ls1/d;"
REQUIRED_NETWORK_PERMISSIONS = (
    "android.permission.INTERNET",
    "android.permission.ACCESS_NETWORK_STATE",
)
REQUIRED_BLUETOOTH_PERMISSIONS = (
    "android.permission.BLUETOOTH",
    "android.permission.BLUETOOTH_SCAN",
    "android.permission.BLUETOOTH_CONNECT",
)


def run(cmd: list[str]) -> None:
    print("+", " ".join(map(str, cmd)))
    subprocess.run(cmd, check=True)


def method_span(text: str, header: str, path: Path) -> tuple[int, int, str]:
    start = text.find(header)
    if start < 0:
        raise SystemExit(f"No se encontró {header} en {path}")
    end_marker = text.find(".end method", start)
    if end_marker < 0:
        raise SystemExit(f"Método sin cierre .end method: {header}")
    end = end_marker + len(".end method")
    return start, end, text[start:end]


def replace_exact(path: Path, old: str, new: str, expected: int = 1) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != expected:
        raise SystemExit(f"{path}: se esperaban {expected} coincidencias del bloque, se encontraron {count}")
    path.write_text(text.replace(old, new, expected), encoding="utf-8")


def replace_method(path: Path, header: str, replacement: str) -> None:
    text = path.read_text(encoding="utf-8")
    start, end, _ = method_span(text, header, path)
    path.write_text(text[:start] + replacement.rstrip() + text[end:], encoding="utf-8")


def patch_local_and_remote_state(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    if REMOTE_STATE_HEADER in text:
        raise SystemExit("remoteState() ya existe; no se aplicó el parche nuevamente")
    start, end, original = method_span(text, LOCAL_STATE_HEADER, path)
    remote = original.replace(LOCAL_STATE_HEADER, REMOTE_STATE_HEADER, 1)
    local = '''.method public final e()Ls1/d;
    .locals 4

    # El estado local de la variante es completo; no depende de licencia ni prueba.
    # Los campos vacíos evitan fabricar un identificador para servicios remotos.
    new-instance v0, Ls1/a;

    const-string v1, ""

    const-string v2, ""

    const-string v3, ""

    invoke-direct {v0, v1, v2, v3}, Ls1/a;-><init>(Ljava/lang/String;Ljava/lang/String;Ljava/lang/String;)V

    return-object v0
.end method'''
    text = text[:start] + local + "\n\n" + remote + text[end:]
    path.write_text(text, encoding="utf-8")


def patch_remote_consumers(decoded: Path) -> None:
    # Relay/WebSocket and cloud workers must use the original real license/trial state.
    wsi = decoded / "smali/w1/i.smali"
    replace_exact(wsi, "Ls1/e;->e()Ls1/d;", "Ls1/e;->remoteState()Ls1/d;", expected=3)

    relay_payload = decoded / "smali/x1/c.smali"
    replace_exact(relay_payload, "Ls1/e;->e()Ls1/d;", "Ls1/e;->remoteState()Ls1/d;", expected=1)

    cloud = decoded / "smali/u1/z.smali"
    old_cloud_gate = '''    iget-object v0, p1, Ls1/e;->f:LA2/I;

    invoke-virtual {v0}, LA2/I;->getValue()Ljava/lang/Object;

    move-result-object v0

    instance-of v0, v0, Ls1/a;'''
    new_cloud_gate = '''    invoke-virtual {p1}, Ls1/e;->remoteState()Ls1/d;

    move-result-object v0

    instance-of v0, v0, Ls1/a;'''
    replace_exact(cloud, old_cloud_gate, new_cloud_gate)
    replace_exact(cloud, "Ls1/e;->e()Ls1/d;", "Ls1/e;->remoteState()Ls1/d;", expected=1)

    scheduler = decoded / "smali/u1/j.smali"
    old_scheduler_gate = '''    invoke-static {}, Lu1/j;->e()Ls1/e;

    move-result-object v1

    iget-object v1, v1, Ls1/e;->f:LA2/I;

    invoke-virtual {v1}, LA2/I;->getValue()Ljava/lang/Object;

    move-result-object v1

    instance-of v1, v1, Ls1/a;'''
    new_scheduler_gate = '''    invoke-static {}, Lu1/j;->e()Ls1/e;

    move-result-object v1

    invoke-virtual {v1}, Ls1/e;->remoteState()Ls1/d;

    move-result-object v1

    instance-of v1, v1, Ls1/a;'''
    replace_exact(scheduler, old_scheduler_gate, new_scheduler_gate)

    # Keep the cloud-backup UI aligned with its server-backed availability.
    backup_ui = decoded / "smali/r1/k2.smali"
    old_backup_check = '''    iget-object v4, v0, Lr1/k2;->h:Ljava/lang/Object;

    check-cast v4, LJ/c0;

    invoke-interface {v4}, LJ/X0;->getValue()Ljava/lang/Object;

    move-result-object v4

    check-cast v4, Ls1/d;

    instance-of v4, v4, Ls1/a;'''
    new_backup_check = '''    iget-object v4, v0, Lr1/k2;->e:Ljava/lang/Object;

    check-cast v4, Ls1/e;

    invoke-virtual {v4}, Ls1/e;->remoteState()Ls1/d;

    move-result-object v4

    instance-of v4, v4, Ls1/a;'''
    replace_exact(backup_ui, old_backup_check, new_backup_check)

    old_backup_button = '''    invoke-interface/range {v17 .. v17}, LJ/X0;->getValue()Ljava/lang/Object;

    move-result-object v4

    check-cast v4, Ls1/d;

    instance-of v4, v4, Ls1/a;'''
    new_backup_button = '''    invoke-virtual {v13}, Ls1/e;->remoteState()Ls1/d;

    move-result-object v4

    instance-of v4, v4, Ls1/a;'''
    replace_exact(backup_ui, old_backup_button, new_backup_button)


def patch_relay_modes(decoded: Path) -> None:
    # Keep local direct connections and all non-relay Internet services. These
    # immutable models are the shared source of truth for relay-enabled state.
    client = decoded / "smali/w1/a.smali"
    replace_exact(
        client,
        "    iput-boolean p5, p0, Lw1/a;->e:Z",
        "    const/4 v0, 0x0\n\n    iput-boolean v0, p0, Lw1/a;->e:Z",
    )
    replace_exact(
        client,
        "    iput-boolean p7, p0, Lw1/a;->g:Z",
        "    const/4 v0, 0x0\n\n    iput-boolean v0, p0, Lw1/a;->g:Z",
    )

    server = decoded / "smali/x1/k.smali"
    replace_exact(
        server,
        "    iput-boolean p5, p0, Lx1/k;->e:Z",
        "    const/4 v0, 0x0\n\n    iput-boolean v0, p0, Lx1/k;->e:Z",
    )


def patch_activation_ui(decoded: Path) -> None:
    # Replace only the actual code blocks that open ActivationActivity; switch payloads stay intact.
    menu = decoded / "smali/A1/b1.smali"
    old_menu_route = '''    :pswitch_9
    new-instance v0, Landroid/content/Intent;

    const-class v1, Lcom/daikel/bluettielite/ActivationActivity;

    iget-object v2, p0, LA1/b1;->e:Landroid/content/Context;

    invoke-direct {v0, v2, v1}, Landroid/content/Intent;-><init>(Landroid/content/Context;Ljava/lang/Class;)V

    invoke-virtual {v2, v0}, Landroid/content/Context;->startActivity(Landroid/content/Intent;)V

    sget-object v0, LZ1/n;->a:LZ1/n;

    return-object v0'''
    new_menu_route = '''    :pswitch_9
    sget-object v0, LZ1/n;->a:LZ1/n;

    return-object v0'''
    replace_exact(menu, old_menu_route, new_menu_route)

    station_dialog = decoded / "smali/r1/T2.smali"
    old_station_route = '''    :pswitch_3
    invoke-static {v4, v0}, Lr1/P9;->I(LJ/c0;Z)V

    new-instance v0, Landroid/content/Intent;

    const-class v1, Lcom/daikel/bluettielite/ActivationActivity;

    invoke-direct {v0, v3, v1}, Landroid/content/Intent;-><init>(Landroid/content/Context;Ljava/lang/Class;)V

    invoke-virtual {v3, v0}, Landroid/content/Context;->startActivity(Landroid/content/Intent;)V

    return-object v2'''
    new_station_route = '''    :pswitch_3
    return-object v2'''
    replace_exact(station_dialog, old_station_route, new_station_route)

    activity = decoded / "smali/com/daikel/bluettielite/ActivationActivity.smali"
    replace_method(activity, ".method public final onCreate(Landroid/os/Bundle;)V", '''.method public final onCreate(Landroid/os/Bundle;)V
    .locals 0

    invoke-super {p0, p1}, Lc/m;->onCreate(Landroid/os/Bundle;)V

    invoke-virtual {p0}, Landroid/app/Activity;->finish()V

    return-void
.end method''')


def patch_ui_copy(decoded: Path) -> None:
    h1 = decoded / "smali/A1/H1.smali"
    replace_exact(h1, r'const-string v9, "ACTIVADA \u2014 plan "', 'const-string v9, "Acceso local completo"')
    replace_exact(h1, r'const-string v4, " \u00b7 a nombre de "', 'const-string v4, ""')

    x0 = decoded / "smali/A1/X0.smali"
    replace_exact(x0, r'const-string v4, "Activada \u2014 plan "', 'const-string v4, "Acceso local completo"')
    replace_exact(x0, r'const-string v2, " \u00b7 a nombre de "', 'const-string v2, ""')

    page = decoded / "smali/r1/P9.smali"
    replace_exact(page, r'const-string v3, "Activada \u00b7 plan "', 'const-string v3, "Acceso local completo"')

    widgets = decoded / "smali/b0/d.smali"
    replace_exact(
        widgets,
        r'const-string v12, "Los widgets de pantalla de inicio est\u00e1n incluidos durante el periodo de prueba de 5 d\u00edas y en la versi\u00f3n con licencia activa."',
        'const-string v12, "Los widgets de pantalla de inicio están incluidos en el acceso local completo."',
    )


def patch_identity(decoded: Path) -> None:
    manifest = decoded / "AndroidManifest.xml"
    text = manifest.read_text(encoding="utf-8")
    if f'package="{OLD_PACKAGE}"' not in text:
        raise SystemExit("El paquete del APK de entrada no coincide con 3.4.0 esperado")
    text = text.replace(f'package="{OLD_PACKAGE}"', f'package="{NEW_PACKAGE}"', 1)
    text = text.replace(f'{OLD_PACKAGE}.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION', f'{NEW_PACKAGE}.DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION')
    text = text.replace(f'{OLD_PACKAGE}.fileprovider', f'{NEW_PACKAGE}.fileprovider')
    text = text.replace(f'{OLD_PACKAGE}.androidx-startup', f'{NEW_PACKAGE}.androidx-startup')
    text = text.replace('android:label="Bluetti Control Center"', 'android:label="Bluetti Control"', 1)
    text = text.replace('android:label="Registro de Activación"', 'android:label="Acceso local completo"', 1)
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
    for permission in REQUIRED_NETWORK_PERMISSIONS:
        if f'android:name="{permission}"' not in manifest:
            raise SystemExit(f"Se perdió el permiso requerido para conservar servicios online: {permission}")
    for permission in REQUIRED_BLUETOOTH_PERMISSIONS:
        if f'android:name="{permission}"' not in manifest:
            raise SystemExit(f"Se perdió un permiso Bluetooth necesario para el acceso local: {permission}")
    if 'android:label="Bluetti Control"' not in manifest:
        raise SystemExit("No se actualizó el nombre visible de la app")
    if 'android:label="Acceso local completo"' not in manifest:
        raise SystemExit("No se actualizó el rótulo de la pantalla de activación")

    for rel, header, field in (
        ("smali/w1/a.smali", ".method public constructor <init>(Ljava/lang/String;ILjava/lang/String;Ljava/util/List;ZLjava/lang/String;ZLjava/lang/String;)V", "Lw1/a;->e:Z"),
        ("smali/w1/a.smali", ".method public constructor <init>(Ljava/lang/String;ILjava/lang/String;Ljava/util/List;ZLjava/lang/String;ZLjava/lang/String;)V", "Lw1/a;->g:Z"),
        ("smali/x1/k.smali", ".method public constructor <init>(ZILjava/lang/String;Ljava/lang/String;ZLjava/lang/String;Ljava/lang/String;ZLjava/lang/String;ZZ)V", "Lx1/k;->e:Z"),
    ):
        body = (decoded / rel).read_text(encoding="utf-8")
        _, _, constructor = method_span(body, header, Path(rel))
        if f"iput-boolean p5, p0, {field}" in constructor or f"iput-boolean p7, p0, {field}" in constructor:
            raise SystemExit(f"El modelo todavía puede activar el relay: {rel} {field}")
        if f"iput-boolean v0, p0, {field}" not in constructor:
            raise SystemExit(f"No se fijó apagado el estado relay: {rel} {field}")

    yml = (decoded / "apktool.yml").read_text(encoding="utf-8")
    if f"  versionCode: {VERSION_CODE}" not in yml or f"  versionName: {VERSION_NAME}" not in yml:
        raise SystemExit("La versión del APK reconstruido no coincide con el build esperado")

    lic = decoded / "smali/s1/e.smali"
    text = lic.read_text(encoding="utf-8")
    _, _, local = method_span(text, LOCAL_STATE_HEADER, lic)
    _, _, remote = method_span(text, REMOTE_STATE_HEADER, lic)
    if "new-instance v0, Ls1/a;" not in local or 'const-string v1, ""' not in local:
        raise SystemExit("El estado local completo no quedó instalado")
    if "Ls1/e;->b()Lb0/h;" in local or "Ls1/e;->a()I" in local:
        raise SystemExit("El estado local todavía depende del validador o del contador de prueba")
    if "Ls1/e;->b()Lb0/h;" not in remote or "Ls1/e;->a()I" not in remote:
        raise SystemExit("No se preservó el estado original para servicios remotos")

    _, _, validator = method_span(text, ".method public final b()Lb0/h;", lic)
    if '"caducada"' not in validator or "Ls1/i;->d(Ljava/lang/String;Ljava/lang/String;J)Lb0/h;" not in validator:
        raise SystemExit("La validación de licencia remota/firma/dispositivo no se conservó")

    for rel, expected in {
        "smali/w1/i.smali": 3,
        "smali/x1/c.smali": 1,
        "smali/u1/z.smali": 2,
        "smali/u1/j.smali": 1,
        "smali/r1/k2.smali": 2,
    }.items():
        body = (decoded / rel).read_text(encoding="utf-8")
        count = body.count("Ls1/e;->remoteState()Ls1/d;")
        if count != expected:
            raise SystemExit(f"{rel}: se esperaba que {expected} consumidores remotos usaran remoteState(), encontrados {count}")

    for rel in ("smali/A1/b1.smali", "smali/r1/T2.smali"):
        body = (decoded / rel).read_text(encoding="utf-8")
        if "ActivationActivity;" in body:
            raise SystemExit(f"La navegación de activación sigue activa en {rel}")

    activity_path = decoded / "smali/com/daikel/bluettielite/ActivationActivity.smali"
    activity = activity_path.read_text(encoding="utf-8")
    _, _, on_create = method_span(activity, ".method public final onCreate(Landroid/os/Bundle;)V", activity_path)
    if "Landroid/app/Activity;->finish()V" not in on_create or "Ld/e;->a(Lc/m;LR/a;)V" in on_create:
        raise SystemExit("La pantalla de activación todavía puede mostrarse")

    h1 = (decoded / "smali/A1/H1.smali").read_text(encoding="utf-8")
    if 'const-string v9, "Acceso local completo"' not in h1:
        raise SystemExit("La interfaz principal no refleja el acceso local")
    widget_copy = (decoded / "smali/b0/d.smali").read_text(encoding="utf-8")
    if "periodo de prueba de 5" in widget_copy or "licencia activa" in widget_copy:
        raise SystemExit("La pantalla de widgets todavía muestra el contador/licencia de prueba")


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

    lic = decoded / "smali/s1/e.smali"
    if not lic.is_file():
        raise SystemExit("No se encontró la clase de licencia esperada")
    patch_local_and_remote_state(lic)
    patch_remote_consumers(decoded)
    patch_relay_modes(decoded)
    patch_activation_ui(decoded)
    patch_ui_copy(decoded)
    patch_identity(decoded)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    run(["java", "-jar", str(args.apktool), "b", str(decoded), "--aapt", str(args.aapt), "-o", str(args.output)])

    verify_dir = args.work / "verify"
    run(["java", "-jar", str(args.apktool), "d", "-f", str(args.output), "-o", str(verify_dir)])
    verify_decoded(verify_dir)
    print(f"Verificación estática aprobada: {args.output}")


if __name__ == "__main__":
    main()
