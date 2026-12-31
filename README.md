# Bluetti Control Center — acceso local completo

Variante basada en el APK 3.4.0 proporcionado. La versión 3.4.2-perpetua inicia en **acceso local completo**, sin activar licencia, mostrar una pantalla de registro ni calcular un contador de prueba. Mantiene el mismo paquete de actualización de la variante perpetua (`com.daikel.bluettielite.perpetua`) y conserva el validador original, separado para las operaciones remotas.

## Alcance

- **Acceso local:** los gates de licencia/prueba de la app nativa reciben un estado local completo, para que las funciones locales no dependan de una clave o de días restantes.
- **Sin pantalla de activación:** las rutas internas conocidas de registro no abren la actividad de activación; la actividad se cierra si se intenta abrir.
- **Restricciones no relacionadas con licencia:** se mantienen los controles originales de seguridad, estado de estación, permisos Android, BLE, roles y otras condiciones de operación.
- **Servicios remotos conservados:** la comprobación original de licencia, firma, dispositivo y vencimiento permanece en el camino remoto. El cliente conserva solicitudes como `/recoger`, `/trial` y `/pulso`; el relay también maneja respuestas 401/403. El APK no contiene el código del servidor, así que no permite verificar todas sus reglas internas ni afirmar que cada servicio remoto funcionará sin una licencia válida.
- **Verificación estática:** recompilación y decodificación del APK, comprobación de paquete/versión, estado local completo, rutas de activación cerradas y consumidores de relay/nube apuntando al estado remoto original.
- **No verificado en ejecución:** conexión BLE con una estación Bluetti, widgets en un Android, respuesta real de relay/nube ni hardware. Esas pruebas requieren dispositivo y servidor accesibles.

La variante no reemplaza la app original y guarda datos separados. Mantiene la firma de la variante anterior, necesaria para instalar la actualización sobre `3.4.1-perpetua`.

## Archivos principales

- `input/Bluetti_Control_Center_v3.4.0.apk`: APK base proporcionado.
- `scripts/patch.py`: parche smali y verificaciones de los estados locales y remotos.
- `build.sh`: descarga Apktool 2.11.1 y Android Build Tools si faltan, recompila y alinea; firma con un keystore local, o deja un artefacto alineado sin firma para CI si `BUILD_UNSIGNED=1`.
- `.github/workflows/build.yml`: compila en Actions y coloca el paquete alineado/sin firma en un Release privado en borrador para transferirlo a la firma local. El borrador no debe publicarse como APK instalable.
- `docs/mapa-reingenieria-3.4.0.md`: mapa estático de la app base.

## Compilar y firmar

Requisitos: Linux x86_64, Java, Python 3, `curl`, `unzip`, Android Build Tools 35 y un keystore privado.

```bash
export ANDROID_KEYSTORE=/ruta/privada/mi-clave.jks
export ANDROID_KEY_ALIAS=mi_alias
export ANDROID_KEYSTORE_PASSWORD='…'
# ANDROID_KEY_PASSWORD es opcional; por omisión usa la contraseña del almacén.
./build.sh
```

El APK firmado se escribe en `dist/BluettiControlCenter-3.4.2-perpetua.apk`. El keystore y sus contraseñas no deben añadirse al repositorio. Para actualizar una instalación previa, hace falta firmar con la misma clave privada usada para instalarla.
