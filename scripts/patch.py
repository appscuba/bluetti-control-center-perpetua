#!/usr/bin/env python3
"""Build the 3.4.8 local-full-access variant with guarded BLE callbacks."""
from __future__ import annotations
import argparse
import re
import shutil
import subprocess
from pathlib import Path

OLD_PACKAGE = "com.daikel.bluettielite"
NEW_PACKAGE = "com.daikel.bluettielite.perpetua"
VERSION_CODE = "363"
VERSION_NAME = "3.4.8-perpetua"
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
ICON_DENSITIES = ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi")
ICON_BITMAPS = ("ic_launcher.png", "ic_launcher_round.png", "ic_launcher_foreground.png", "ic_launcher_monochrome.png")
ICON_ASSET_FILES = (
    "res/drawable/ic_launcher_background.xml",
    *(f"res/mipmap-{density}/{name}" for density in ICON_DENSITIES for name in ICON_BITMAPS),
    "assets/app_icon.png",
    "assets/web/icon-192.png",
    "assets/web/icon-512.png",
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


def patch_ble_defense(decoded: Path) -> None:
    h = decoded / "smali/v1/H.smali"
    replace_exact(
        h,
        '''    invoke-static {p2, v7}, Lq2/a;->x(Landroid/content/Context;Ljava/lang/String;)I

    move-result v7

    if-nez v7, :cond_4''',
        '''    invoke-static {p2, v7}, Lv1/H;->hasBluetoothPermissionSafely(Landroid/content/Context;Ljava/lang/String;)Z

    move-result v7

    if-eqz v7, :cond_4''',
    )
    replace_exact(
        h,
        '''    invoke-virtual {p2}, Landroid/bluetooth/BluetoothAdapter;->isEnabled()Z

    move-result v3

    if-nez v3, :cond_b''',
        '''    :try_start_ble_enabled
    invoke-virtual {p2}, Landroid/bluetooth/BluetoothAdapter;->isEnabled()Z

    move-result v3
    :try_end_ble_enabled
    .catch Ljava/lang/SecurityException; {:try_start_ble_enabled .. :try_end_ble_enabled} :catch_ble_enabled

    goto :ble_enabled_checked

    :catch_ble_enabled
    move-exception v6

    const-string v7, "BluettiControl"

    const-string v4, "BluetoothAdapter.isEnabled failed"

    invoke-static {v7, v4, v6}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    iget-object p1, p0, Lv1/H;->C:LA2/I;

    new-instance v6, Lv1/M;

    const-string v4, "No se pudo comprobar el estado de Bluetooth. Revisa el permiso Dispositivos cercanos."

    invoke-direct {v6, v4}, Lv1/M;-><init>(Ljava/lang/String;)V

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {p1, v2, v6}, LA2/I;->j(Ljava/lang/Object;Ljava/lang/Object;)Z

    return-void

    :ble_enabled_checked
    if-nez v3, :cond_b''',
    )
    replace_exact(
        h,
        '''    invoke-virtual {v0, p1, v5, p2, v4}, Landroid/bluetooth/BluetoothDevice;->connectGatt(Landroid/content/Context;ZLandroid/bluetooth/BluetoothGattCallback;I)Landroid/bluetooth/BluetoothGatt;

    move-result-object p1

    iput-object p1, p0, Lv1/H;->b:Landroid/bluetooth/BluetoothGatt;

    return-void''',
        '''    :try_start_ble_connect
    invoke-virtual {v0, p1, v5, p2, v4}, Landroid/bluetooth/BluetoothDevice;->connectGatt(Landroid/content/Context;ZLandroid/bluetooth/BluetoothGattCallback;I)Landroid/bluetooth/BluetoothGatt;

    move-result-object p1
    :try_end_ble_connect
    .catch Ljava/lang/SecurityException; {:try_start_ble_connect .. :try_end_ble_connect} :catch_ble_connect
    .catch Ljava/lang/IllegalStateException; {:try_start_ble_connect .. :try_end_ble_connect} :catch_ble_connect

    iput-object p1, p0, Lv1/H;->b:Landroid/bluetooth/BluetoothGatt;

    if-nez p1, :ble_connect_started

    const-string v7, "BluettiControl"

    const-string v4, "BluetoothDevice.connectGatt returned null"

    invoke-static {v7, v4}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I

    goto :ble_connect_failure

    :ble_connect_started
    return-void

    :catch_ble_connect
    move-exception v6

    const-string v7, "BluettiControl"

    const-string v4, "BluetoothDevice.connectGatt failed"

    invoke-static {v7, v4, v6}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :ble_connect_failure
    const/4 v5, 0x0

    iput-object v2, p0, Lv1/H;->b:Landroid/bluetooth/BluetoothGatt;

    iput-boolean v5, p0, Lv1/H;->o:Z

    invoke-virtual {p0}, Lv1/H;->y()Lv1/l0;

    move-result-object v7

    iput-boolean v5, v7, Lv1/l0;->g:Z

    iget-object p1, p0, Lv1/H;->C:LA2/I;

    new-instance v6, Lv1/M;

    const-string v7, "No se pudo iniciar la conexión Bluetooth. Revisa el permiso Dispositivos cercanos y vuelve a intentarlo."

    invoke-direct {v6, v7}, Lv1/M;-><init>(Ljava/lang/String;)V

    invoke-virtual {p1}, Ljava/lang/Object;->getClass()Ljava/lang/Class;

    invoke-virtual {p1, v2, v6}, LA2/I;->j(Ljava/lang/Object;Ljava/lang/Object;)Z

    return-void''',
    )

    text = h.read_text(encoding="utf-8")
    if ".method private static final hasBluetoothPermissionSafely(" in text:
        raise SystemExit("El helper BLE ya existe; se esperaba una decodificación limpia")
    helper = '''

.method private static final hasBluetoothPermissionSafely(Landroid/content/Context;Ljava/lang/String;)Z
    .locals 3

    :try_start_ble_permission
    invoke-static {p0, p1}, Lq2/a;->x(Landroid/content/Context;Ljava/lang/String;)I

    move-result v0
    :try_end_ble_permission
    .catch Ljava/lang/RuntimeException; {:try_start_ble_permission .. :try_end_ble_permission} :catch_ble_permission

    if-nez v0, :ble_permission_denied

    const/4 v0, 0x1

    return v0

    :ble_permission_denied
    const/4 v0, 0x0

    return v0

    :catch_ble_permission
    move-exception v1

    const-string v0, "BluettiControl"

    const-string v2, "Bluetooth permission check failed; treating as denied"

    invoke-static {v0, v2, v1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    const/4 v0, 0x0

    return v0
.end method
'''
    h.write_text(text.rstrip() + helper, encoding="utf-8")


def patch_ble_callback_parser(decoded: Path) -> None:
    callback = decoded / "smali/v1/F.smali"
    text = callback.read_text(encoding="utf-8")
    methods = (
        (
            ".method public final onCharacteristicChanged(Landroid/bluetooth/BluetoothGatt;Landroid/bluetooth/BluetoothGattCharacteristic;)V",
            "    invoke-virtual {p2, p1}, Lv1/C0;->f([B)V",
            "ble_payload_value",
        ),
        (
            ".method public final onCharacteristicChanged(Landroid/bluetooth/BluetoothGatt;Landroid/bluetooth/BluetoothGattCharacteristic;[B)V",
            "    invoke-virtual {p1, p3}, Lv1/C0;->f([B)V",
            "ble_payload_value_api33",
        ),
    )
    for header, invocation, label in methods:
        start, end, method = method_span(text, header, callback)
        if "    .locals 1\n" not in method:
            raise SystemExit(f"Se esperaba un único registro local en {header}")
        method = method.replace("    .locals 1\n", "    .locals 3\n", 1)
        if method.count(invocation + "\n\n    :cond_0") != 1:
            raise SystemExit(f"No se encontró el parseo BLE esperado en {header}")
        protected = f'''    :try_start_{label}
{invocation}
    :try_end_{label}
    .catch Ljava/lang/Exception; {{:try_start_{label} .. :try_end_{label}}} :catch_{label}

    goto :cond_0

    :catch_{label}
    move-exception v2

    const-string v0, "BluettiControl"

    const-string v1, "Ignoring invalid BLE payload"

    invoke-static {{v0, v1, v2}}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    :cond_0'''
        method = method.replace(invocation + "\n\n    :cond_0", protected, 1)
        text = text[:start] + method + text[end:]
    callback.write_text(text, encoding="utf-8")



def patch_ble_callback_guards(decoded: Path) -> None:
    """Contain unexpected exceptions escaping any BluetoothGattCallback override."""
    callback = decoded / "smali/v1/F.smali"
    text = callback.read_text(encoding="utf-8")
    headers = re.findall(r"(?m)^\.method public final (on[A-Za-z0-9_]+)\([^\n]*$", text)
    if not headers:
        raise SystemExit("No se encontraron callbacks BLE en F.smali")

    for index, name in enumerate(headers):
        header_match = re.search(
            rf"(?m)^\.method public final {re.escape(name)}\([^\n]*$", text
        )
        if not header_match:
            raise SystemExit(f"No se pudo localizar el callback BLE {name}")
        header = header_match.group(0)
        start, end, method = method_span(text, header, callback)
        if "BLE_CALLBACK_OUTER_GUARD" in method:
            continue

        locals_match = re.search(r"(?m)^    \.locals (\d+)$", method)
        if not locals_match:
            raise SystemExit(f"El callback BLE {name} no usa .locals")
        local_count = int(locals_match.group(1))
        log_tag = local_count
        log_message = local_count + 1
        exception_reg = local_count + 2
        guard_id = f"ble_callback_outer_{index}"

        method = method[:locals_match.start()] + (
            f"    .locals {local_count + 3}\n\n"
            f"    :try_start_{guard_id}\n"
        ) + method[locals_match.end():]

        end_marker = " .end method"
        if method.count(end_marker) != 1:
            raise SystemExit(f"Formato inesperado al proteger el callback {name}")
        handler = f'''    :try_end_{guard_id}
    .catch Ljava/lang/Exception; {{:try_start_{guard_id} .. :try_end_{guard_id}}} :catch_{guard_id}

    :catch_{guard_id}
    move-exception v{exception_reg}

    const-string v{log_tag}, "BluettiControl"

    const-string v{log_message}, "BLE callback {name} failed; exception contained"

    invoke-static/range {{v{log_tag} .. v{exception_reg}}}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    return-void

    # BLE_CALLBACK_OUTER_GUARD
'''
        method = method.replace(end_marker, handler + end_marker, 1)
        text = text[:start] + method + text[end:]

    callback.write_text(text, encoding="utf-8")

def patch_ble_discovery_guard(decoded: Path) -> None:
    path = decoded / "smali/v1/H.smali"
    text = path.read_text(encoding="utf-8")
    header = ".method public static final a(Lv1/H;Landroid/bluetooth/BluetoothGatt;)V"
    start, end, method = method_span(text, header, path)
    old = '''    invoke-virtual {p1}, Landroid/bluetooth/BluetoothGatt;->discoverServices()Z

    move-result v1

    if-nez v1, :cond_1'''
    new = '''    :try_start_discover_services
    invoke-virtual {p1}, Landroid/bluetooth/BluetoothGatt;->discoverServices()Z

    move-result v1
    :try_end_discover_services
    .catch Ljava/lang/Exception; {:try_start_discover_services .. :try_end_discover_services} :catch_discover_services

    if-nez v1, :cond_1

    goto :discover_services_failed

    :catch_discover_services
    move-exception v1

    :discover_services_failed'''
    if method.count(old) != 1:
        raise SystemExit("No se encontró la llamada discoverServices() esperada en H.a")
    method = method.replace(old, new, 1)
    text = text[:start] + method + text[end:]
    path.write_text(text, encoding="utf-8")


def patch_dc_nullable_result(decoded: Path) -> None:
    path = decoded / "smali/v1/l0.smali"
    text = path.read_text(encoding="utf-8")
    header = ".method public final c0(II)Z"
    start, end, method = method_span(text, header, path)
    old = '''    check-cast v0, Ljava/lang/Boolean;

    invoke-virtual {v0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v0

    if-eqz v0, :cond_2'''
    new = '''    check-cast v0, Ljava/lang/Boolean;

    if-nez v0, :dc_result_non_null

    const/4 v0, 0x0

    goto :cond_2

    :dc_result_non_null
    invoke-virtual {v0}, Ljava/lang/Boolean;->booleanValue()Z

    move-result v0

    if-eqz v0, :cond_2'''
    if method.count(old) != 1:
        raise SystemExit("No se encontró el desempaquetado Boolean esperado en l0.c0")
    method = method.replace(old, new, 1)
    text = text[:start] + method + text[end:]
    path.write_text(text, encoding="utf-8")


def patch_offline_empty_history(decoded: Path) -> None:
    path = decoded / "smali/v/v.smali"
    text = path.read_text(encoding="utf-8")
    header = ".method public static c(Lv1/H0;ZLt1/w;Lt1/l;Ljava/util/List;Ljava/util/List;Lz1/b;J)Lv1/i;"
    start, end, method = method_span(text, header, path)
    old = '''    :cond_9f
    new-instance v0, Ljava/util/NoSuchElementException;

    invoke-direct {v0}, Ljava/util/NoSuchElementException;-><init>()V

    throw v0

    :cond_a0'''
    new = '''    :cond_9f

    const-string v0, "BluettiOffline"

    const-string v1, "Empty offline event group; using the local-history fallback"

    invoke-static {v0, v1}, Landroid/util/Log;->w(Ljava/lang/String;Ljava/lang/String;)I

    goto :cond_a0

    :cond_a0'''
    if method.count(old) != 1:
        raise SystemExit("No se encontró la rama vacía esperada en el analizador offline")
    method = method.replace(old, new, 1)
    text = text[:start] + method + text[end:]
    path.write_text(text, encoding="utf-8")


def patch_offline_defensive_inputs(decoded: Path) -> None:
    offline_path = decoded / "smali/v/v.smali"
    offline_text = offline_path.read_text(encoding="utf-8")
    offline_header = ".method public static c(Lv1/H0;ZLt1/w;Lt1/l;Ljava/util/List;Ljava/util/List;Lz1/b;J)Lv1/i;"
    start, end, offline_method = method_span(offline_text, offline_header, offline_path)
    old_event_filter = '''    move-result-object v2

    move-object v4, v2

    check-cast v4, Lv1/s;

    invoke-virtual {v4}, Lv1/s;->c()J

    move-result-wide v4

    sub-long v4, p7, v4

    const-wide/32 v12, 0x240c8400

    cmp-long v4, v4, v12

    if-gtz v4, :cond_99'''
    new_event_filter = '''    move-result-object v2

    move-object v4, v2

    instance-of v4, v4, Lv1/s;

    if-eqz v4, :goto_77

    move-object v4, v2

    check-cast v4, Lv1/s;

    invoke-virtual {v4}, Lv1/s;->c()J

    move-result-wide v4

    cmp-long v60, p7, v4

    if-ltz v60, :cond_99

    sub-long v4, p7, v4

    const-wide/32 v12, 0x240c8400

    cmp-long v4, v4, v12

    if-gtz v4, :cond_99'''
    if offline_method.count(old_event_filter) != 1:
        raise SystemExit("No se encontró el filtro esperado para eventos offline recientes")
    offline_method = offline_method.replace(old_event_filter, new_event_filter, 1)
    offline_text = offline_text[:start] + offline_method + offline_text[end:]
    offline_path.write_text(offline_text, encoding="utf-8")

    worker_path = decoded / "smali/A1/T1.smali"
    worker_text = worker_path.read_text(encoding="utf-8")
    worker_header = ".method public final n(Ljava/lang/Object;)Ljava/lang/Object;"
    start, end, worker_method = method_span(worker_text, worker_header, worker_path)
    old_start = '''    :goto_0
    iget-boolean p1, p0, LA1/T1;->k:Z'''
    new_start = '''    :try_start_offline_analysis

    :goto_0
    iget-boolean p1, p0, LA1/T1;->k:Z'''
    if worker_method.count(old_start) != 1:
        raise SystemExit("No se encontró el inicio esperado de la consulta offline en T1.n")
    worker_method = worker_method.replace(old_start, new_start, 1)

    old_call = '''    invoke-static/range {v4 .. v12}, Lv/v;->c(Lv1/H0;ZLt1/w;Lt1/l;Ljava/util/List;Ljava/util/List;Lz1/b;J)Lv1/i;

    move-result-object p1

    iget-object v0, p0, LA1/T1;->t:LJ/c0;'''
    new_call = '''    invoke-static/range {v4 .. v12}, Lv/v;->c(Lv1/H0;ZLt1/w;Lt1/l;Ljava/util/List;Ljava/util/List;Lz1/b;J)Lv1/i;

    move-result-object p1

    :try_end_offline_analysis
    .catch Ljava/lang/RuntimeException; {:try_start_offline_analysis .. :try_end_offline_analysis} :catch_offline_analysis

    goto :offline_analysis_done

    :catch_offline_analysis
    move-exception v0

    instance-of v4, v0, Ljava/util/concurrent/CancellationException;

    if-eqz v4, :offline_runtime_failure

    throw v0

    :offline_runtime_failure
    const-string v1, "BluettiOffline"

    const-string v2, "Offline analysis failed; returning safe fallback"

    invoke-static {v1, v2, v0}, Landroid/util/Log;->e(Ljava/lang/String;Ljava/lang/String;Ljava/lang/Throwable;)I

    new-instance v0, Lv1/i;

    sget-object v1, Lv1/j;->e:Lv1/j;

    const-string v2, "No se pudo analizar el historial local"

    const-string v3, "La consulta local no pudo completarse. Intenta de nuevo o conecta la estación por Bluetooth."

    new-instance v6, Ljava/util/ArrayList;

    invoke-direct {v6}, Ljava/util/ArrayList;-><init>()V

    new-instance v9, Ljava/util/ArrayList;

    invoke-direct {v9}, Ljava/util/ArrayList;-><init>()V

    new-instance v10, Lv1/g;

    const-string v11, "Consulta sin conexión"

    const-string v12, "No se pudo procesar el historial guardado."

    const/4 v4, 0x1

    invoke-direct {v10, v11, v12, v4}, Lv1/g;-><init>(Ljava/lang/String;Ljava/lang/String;Z)V

    invoke-virtual {v9, v10}, Ljava/util/ArrayList;->add(Ljava/lang/Object;)Z

    const/4 v4, 0x0

    const/4 v5, 0x0

    invoke-static {}, Ljava/lang/System;->currentTimeMillis()J

    move-result-wide v7

    invoke-direct/range {v0 .. v9}, Lv1/i;-><init>(Lv1/j;Ljava/lang/String;Ljava/lang/String;IILjava/util/List;JLjava/util/ArrayList;)V

    move-object p1, v0

    :offline_analysis_done
    iget-object v2, p0, LA1/T1;->n:LJ/c0;

    iget-boolean v3, p0, LA1/T1;->j:Z

    iget-object v0, p0, LA1/T1;->t:LJ/c0;'''
    if worker_method.count(old_call) != 1:
        raise SystemExit("No se encontró la llamada esperada al analizador offline en T1.n")
    worker_method = worker_method.replace(old_call, new_call, 1)
    worker_text = worker_text[:start] + worker_method + worker_text[end:]
    worker_path.write_text(worker_text, encoding="utf-8")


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


def patch_launcher_icons(decoded: Path) -> None:
    asset_root = Path(__file__).resolve().parents[1] / "assets/launcher-icon"
    for rel in ICON_ASSET_FILES:
        source = asset_root / rel
        target = decoded / rel
        if not source.is_file() or source.stat().st_size == 0:
            raise SystemExit(f"Falta el recurso HD requerido: {source}")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        if source.read_bytes() != target.read_bytes():
            raise SystemExit(f"No se pudo copiar intacto el recurso de icono: {rel}")


def verify_decoded(decoded: Path) -> None:
    manifest = (decoded / "AndroidManifest.xml").read_text(encoding="utf-8")
    for rel in ICON_ASSET_FILES:
        target = decoded / rel
        if not target.is_file() or target.stat().st_size == 0:
            raise SystemExit(f"Falta el recurso del icono HD en el APK reconstruido: {rel}")
    for rel in ("res/mipmap-anydpi/ic_launcher.xml", "res/mipmap-anydpi/ic_launcher_round.xml"):
        adaptive = (decoded / rel).read_text(encoding="utf-8")
        if "@mipmap/ic_launcher_foreground" not in adaptive or "@mipmap/ic_launcher_monochrome" not in adaptive:
            raise SystemExit(f"El icono adaptativo no conserva las capas foreground/monochrome: {rel}")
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

    h = decoded / "smali/v1/H.smali"
    h_text = h.read_text(encoding="utf-8")
    _, _, connect = method_span(h_text, ".method public final l(Ljava/lang/String;Z)V", h)
    for required in (
        "hasBluetoothPermissionSafely",
        "iput-boolean v5, p0, Lv1/H;->o:Z",
        "iput-boolean v5, v7, Lv1/l0;->g:Z",
        "No se pudo iniciar la",
    ):
        if required not in connect:
            raise SystemExit(f"La defensa BLE no quedó completa en H.l: falta {required}")
    permission_guard = re.search(
        r"invoke-static \{p2, v7\}, Lv1/H;->hasBluetoothPermissionSafely\(Landroid/content/Context;Ljava/lang/String;\)Z\s+move-result v7\s+if-eqz v7, :\S+",
        connect,
    )
    if not permission_guard:
        raise SystemExit("El flujo BLE debe continuar con permisos concedidos y detenerse si faltan")
    if connect.count(".catch Ljava/lang/SecurityException;") < 2 or ".catch Ljava/lang/IllegalStateException;" not in connect:
        raise SystemExit("La conexión BLE no conserva el manejo de SecurityException/IllegalStateException")
    _, _, permission_helper = method_span(
        h_text,
        ".method private static final hasBluetoothPermissionSafely(Landroid/content/Context;Ljava/lang/String;)Z",
        h,
    )
    granted_path = re.search(r"if-nez v0, :\S+\s+const/4 v0, 0x1\s+return v0", permission_helper)
    denied_path = re.search(r":\S+\s+const/4 v0, 0x0\s+return v0", permission_helper)
    if ".catch Ljava/lang/RuntimeException;" not in permission_helper or not granted_path or not denied_path:
        raise SystemExit("La comprobación defensiva de permisos no conserva el resultado concedido/denegado")

    callback_path = decoded / "smali/v1/F.smali"
    callback_text = callback_path.read_text(encoding="utf-8")
    for header in (
        ".method public final onCharacteristicChanged(Landroid/bluetooth/BluetoothGatt;Landroid/bluetooth/BluetoothGattCharacteristic;)V",
        ".method public final onCharacteristicChanged(Landroid/bluetooth/BluetoothGatt;Landroid/bluetooth/BluetoothGattCharacteristic;[B)V",
    ):
        _, _, callback_method = method_span(callback_text, header, callback_path)
        if ".catch Ljava/lang/Exception;" not in callback_method or "Ignoring invalid BLE payload" not in callback_method:
            raise SystemExit(f"Falta la protección ante paquetes BLE malformados en {header}")

    callback_methods = re.findall(
        r"(?ms)^\.method public final (on[A-Za-z0-9_]+)\([^\n]*?\n.*?^\.end method$",
        callback_text,
    )
    if not callback_methods:
        raise SystemExit("No se encontraron callbacks BLE para verificar")
    for callback_method in callback_methods:
        if (
            "BLE_CALLBACK_OUTER_GUARD" not in callback_method
            or ".catch Ljava/lang/Exception;" not in callback_method
            or "exception contained" not in callback_method
        ):
            raise SystemExit("Un callback BLE sigue sin protección externa ante excepciones")

    _, _, discovery = method_span(
        h_text,
        ".method public static final a(Lv1/H;Landroid/bluetooth/BluetoothGatt;)V",
        h,
    )
    discovery_catch = re.search(
        r"\.catch Ljava/lang/Exception;\s+\{:(\S+)\s+\.\.\s+:(\S+)\}\s+:(\S+)",
        discovery,
    )
    discovery_call = discovery.find(
        "invoke-virtual {p1}, Landroid/bluetooth/BluetoothGatt;->discoverServices()Z"
    )
    if discovery_catch:
        try_start = discovery.find(":" + discovery_catch.group(1))
        try_end = discovery.find(":" + discovery_catch.group(2), try_start + 1)
        handler = discovery.find(":" + discovery_catch.group(3))
        move_exception = discovery.find("move-exception", handler)
    else:
        try_start = try_end = handler = move_exception = -1
    if (
        discovery_catch is None
        or discovery_call < 0
        or not try_start < discovery_call < try_end
        or not handler < move_exception
        or "No se pudieron descubrir los servicios" not in discovery
    ):
        raise SystemExit("discoverServices() no convierte una excepción en el error GATT controlado")

    dc_path = decoded / "smali/v1/l0.smali"
    dc_text = dc_path.read_text(encoding="utf-8")
    _, _, dc_method = method_span(dc_text, ".method public final c0(II)Z", dc_path)
    null_result_guard = re.search(r"if-nez v0, :\S+\s+const/4 v0, 0x0\s+goto :\S+", dc_method)
    if "check-cast v0, Ljava/lang/Boolean;" not in dc_method or "Ljava/lang/Boolean;->booleanValue()Z" not in dc_method or not null_result_guard:
        raise SystemExit("El comando DC no devuelve false de forma segura si el adaptador retorna null")

    offline_path = decoded / "smali/v/v.smali"
    offline_text = offline_path.read_text(encoding="utf-8")
    offline_header = ".method public static c(Lv1/H0;ZLt1/w;Lt1/l;Ljava/util/List;Ljava/util/List;Lz1/b;J)Lv1/i;"
    _, _, offline_method = method_span(offline_text, offline_header, offline_path)
    offline_marker = "Empty offline event group; using the local-history fallback"
    offline_marker_offset = offline_method.find(offline_marker)
    if (
        offline_marker_offset < 0
        or "Sin incidencias recientes en el registro local" not in offline_method
        or not re.search(r"\bgoto\s+:\S+", offline_method[offline_marker_offset:])
    ):
        raise SystemExit("La consulta sin conexión no usa el fallback seguro ante una lista vacía")
    offline_instructions = [
        line.strip()
        for line in offline_method.splitlines()
        if line.strip() and not line.strip().startswith((":", ".", "#"))
    ]
    type_guard = any(
        index > 0
        and offline_instructions[index - 1] == "move-object v4, v2"
        and (match := re.fullmatch(r"instance-of (v\d+), (v\d+), Lv1/s;", instruction))
        and match.group(2) in {"v2", "v4"}
        and re.fullmatch(rf"if-eqz {re.escape(match.group(1))}, :\S+", offline_instructions[index + 1])
        and offline_instructions[index + 2] == "move-object v4, v2"
        and offline_instructions[index + 3] == "check-cast v4, Lv1/s;"
        for index, instruction in enumerate(offline_instructions[:-3])
    )
    future_time_guard = any(
        (match := re.fullmatch(r"cmp-long (v\d+), (p7|v\d+), v4", instruction))
        and re.fullmatch(rf"if-ltz {re.escape(match.group(1))}, :\S+", offline_instructions[index + 1])
        and offline_instructions[index + 2] == f"sub-long v4, {match.group(2)}, v4"
        for index, instruction in enumerate(offline_instructions[:-2])
    )
    if not type_guard or not future_time_guard:
        raise SystemExit("El filtro offline no descarta registros inválidos o con fecha futura")

    worker_path = decoded / "smali/A1/T1.smali"
    worker_text = worker_path.read_text(encoding="utf-8")
    _, _, offline_worker = method_span(
        worker_text,
        ".method public final n(Ljava/lang/Object;)Ljava/lang/Object;",
        worker_path,
    )
    worker_instructions = [
        line.strip()
        for line in offline_worker.splitlines()
        if line.strip() and not line.strip().startswith((":", ".", "#"))
    ]
    runtime_catch = any(line.strip().startswith(".catch Ljava/lang/RuntimeException;") for line in offline_worker.splitlines())
    cancellation_rethrow = any(
        (match := re.fullmatch(r"instance-of (v\d+), (v\d+), Ljava/util/concurrent/CancellationException;", instruction))
        and re.fullmatch(rf"if-eqz {re.escape(match.group(1))}, :\S+", worker_instructions[index + 1])
        and re.fullmatch(rf"throw {re.escape(match.group(2))}", worker_instructions[index + 2])
        for index, instruction in enumerate(worker_instructions[:-2])
    )
    restore_patterns = (
        r"move-object (?:p1|v\d+), v0",
        r"iget-object v\d+, (?:p0|v\d+), LA1/T1;->n:LJ/c0;",
        r"iget-boolean v\d+, (?:p0|v\d+), LA1/T1;->j:Z",
        r"iget-object v\d+, (?:p0|v\d+), LA1/T1;->t:LJ/c0;",
    )
    common_state_restore = any(
        all(re.fullmatch(pattern, worker_instructions[index + offset]) for offset, pattern in enumerate(restore_patterns))
        for index in range(len(worker_instructions) - len(restore_patterns) + 1)
    )
    if (
        not runtime_catch
        or "Offline analysis failed; returning safe fallback" not in offline_worker
        or "No se pudo analizar el historial local" not in offline_worker
        or "Lv1/i;-><init>(Lv1/j;Ljava/lang/String;Ljava/lang/String;IILjava/util/List;JLjava/util/ArrayList;)V" not in offline_worker
        or not cancellation_rethrow
        or not common_state_restore
        or "Ljava/lang/Boolean;->FALSE:Ljava/lang/Boolean;" not in offline_worker
        or "LJ/c0;->setValue(Ljava/lang/Object;)V" not in offline_worker
    ):
        raise SystemExit("T1.n no contiene la salida de respaldo ante una excepción del análisis offline")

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
    patch_ble_defense(decoded)
    patch_ble_callback_parser(decoded)
    patch_ble_callback_guards(decoded)
    patch_ble_discovery_guard(decoded)
    patch_dc_nullable_result(decoded)
    patch_offline_empty_history(decoded)
    patch_offline_defensive_inputs(decoded)
    patch_activation_ui(decoded)
    patch_ui_copy(decoded)
    patch_identity(decoded)
    patch_launcher_icons(decoded)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    run(["java", "-jar", str(args.apktool), "b", str(decoded), "--aapt", str(args.aapt), "-o", str(args.output)])

    verify_dir = args.work / "verify"
    run(["java", "-jar", str(args.apktool), "d", "-f", str(args.output), "-o", str(verify_dir)])
    verify_decoded(verify_dir)
    print(f"Verificación estática aprobada: {args.output}")


if __name__ == "__main__":
    main()
