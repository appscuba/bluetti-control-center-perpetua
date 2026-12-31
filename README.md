# Bluetti Control Center — variante local sin vencimiento

Variante basada en el APK 3.4.0 proporcionado. El cambio elimina **solo la comparación local de la fecha de expiración** después de que el validador original haya aceptado la licencia. Se mantienen la validación de firma y el control de dispositivo. No se crea una licencia nueva ni se altera el servidor.

## Alcance y estado de verificación

- **Implementado:** parche smali específico para la rama local que devolvía `caducada`.
- **Implementado:** identificador de paquete independiente (`com.daikel.bluettielite.perpetua`), para instalarla junto a la app original; nombre de versión `3.4.1-perpetua`.
- **Verificado estáticamente al compilar:** APK recompilado, manifest/paquete de destino, ausencia de la rama local de expiración en el método objetivo, conservación de la llamada al validador original y firma Android del APK de salida.
- **Requiere una licencia cuya firma sea válida y que corresponda al dispositivo.** La app clonada guarda sus propios datos; probablemente habrá que introducir la clave de nuevo.
- **No verificado:** conexión BLE con una estación Bluetti, widgets en un dispositivo Android, activación real, ni respuesta del servidor/relay ante una clave expirada. El servidor remoto puede seguir imponiendo su propia fecha; este parche no puede convertir la licencia del servidor en permanente.

El paquete separado no reemplaza ni desinstala la app original. Sus preferencias y activación son independientes. La app seguirá mostrando las demás funciones originales, pero el correcto funcionamiento de hardware y servicios externos no se ha probado.

## Estructura

- `input/Bluetti_Control_Center_v3.4.0.apk`: APK base proporcionado.
- `scripts/patch.py`: parche y verificaciones estáticas de estructura.
- `build.sh`: descarga Apktool 2.11.1 si falta, recompila, alinea y firma.
- `.github/workflows/build.yml`: compilación manual de Actions con secretos de firma.

## Compilar localmente

Requisitos: Java, Python 3, `curl`, `unzip`, un keystore Android propio y Build Tools Android 35 (el script los descarga de Google si no están disponibles localmente).

```bash
export ANDROID_KEYSTORE=/ruta/privada/mi-clave.jks
export ANDROID_KEY_ALIAS=mi_alias
export ANDROID_KEYSTORE_PASSWORD='…'
# ANDROID_KEY_PASSWORD es opcional; por omisión usa la contraseña del almacén.
./build.sh
```

El APK se escribe en `dist/BluettiControlCenter-3.4.1-perpetua.apk`. La clave privada nunca forma parte del repositorio. Para compilar desde GitHub Actions, configura los secretos `ANDROID_KEYSTORE_B64`, `ANDROID_KEY_ALIAS`, `ANDROID_KEYSTORE_PASSWORD` y `ANDROID_KEY_PASSWORD` (pueden compartir contraseña).

## Nota de distribución

El APK de salida está firmado con una clave distinta de la firma original. La variante usa otro identificador de paquete para no requerir desinstalar la app original; por ello mantiene datos y actualizaciones separados. Conserva la misma clave de firma para futuras actualizaciones de esta variante.
