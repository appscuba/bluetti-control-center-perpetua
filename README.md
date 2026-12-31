# Bluetti Control Center — variante local sin vencimiento

Variante basada en el APK 3.4.0 proporcionado. El cambio elimina **solo la comparación local de la fecha de expiración** después de que el validador original haya aceptado la licencia. Se mantienen la validación de firma y el control de dispositivo. No se crea una licencia nueva ni se altera el servidor.

## Alcance y verificación

- **Implementado:** parche smali específico para la rama local que devolvía `caducada`.
- **Implementado:** identificador de paquete independiente (`com.daikel.bluettielite.perpetua`), para instalarla junto a la app original; nombre de versión `3.4.1-perpetua`.
- **Verificación estática:** compilación y decodificación del APK parcheado, paquete/manifest del clon, ausencia de la rama local de expiración en el método objetivo y conservación de la llamada al validador original.
- **Firma Android:** el artefacto de Actions queda alineado y sin firma. La firma final debe hacerse con una clave Android privada, nunca añadida al repositorio.
- **Requiere una licencia cuya firma sea válida y que corresponda al dispositivo.** La app clonada guarda sus propios datos; probablemente habrá que introducir la clave de nuevo.
- **No verificado:** conexión BLE con una estación Bluetti, widgets en un dispositivo Android, activación real, ni respuesta del servidor/relay ante una clave expirada. El servidor remoto puede seguir imponiendo su propia fecha; este parche no convierte una licencia del servidor en permanente.

El paquete separado no reemplaza ni desinstala la app original. Sus preferencias y activación son independientes. Las demás funciones originales quedan incluidas en el APK reconstruido, pero su operación con hardware y servicios externos no se ha probado.

## Estructura

- `input/Bluetti_Control_Center_v3.4.0.apk`: APK base proporcionado.
- `scripts/patch.py`: parche y verificaciones estáticas de estructura.
- `build.sh`: descarga Apktool 2.11.1 y Android Build Tools si faltan; recompila y alinea. Por omisión firma con un keystore local; `BUILD_UNSIGNED=1` deja el artefacto sin firma para CI.
- `.github/workflows/build.yml`: compilación manual y por etiqueta; al etiquetar una versión publica el APK alineado sin firma como asset del Release privado.
- `docs/mapa-reingenieria-3.4.0.md`: mapa estático del APK original.

## Compilación y firma

Requisitos para una compilación local: Linux x86_64, Java, Python 3, `curl`, `unzip`, Build Tools Android 35 y un keystore propio. (Los binarios oficiales AAPT2/zipalign de Linux son x86_64.)

```bash
export ANDROID_KEYSTORE=/ruta/privada/mi-clave.jks
export ANDROID_KEY_ALIAS=mi_alias
export ANDROID_KEYSTORE_PASSWORD='…'
# ANDROID_KEY_PASSWORD es opcional; por omisión usa la contraseña del almacén.
./build.sh
```

El APK firmado se escribe en `dist/BluettiControlCenter-3.4.1-perpetua.apk`. El Release de CI contiene `BluettiControlCenter-3.4.1-perpetua-aligned.apk`, alineado y sin firma; se debe firmar con `apksigner` y un keystore privado antes de instalar. El repositorio no contiene ni almacena claves de firma.

## Nota de distribución

La firma de la variante es distinta de la firma original. El identificador de paquete independiente permite conservar instalada la app original, pero crea una instalación con datos y actualizaciones separadas. Para actualizar una variante ya instalada, hay que firmar con la misma clave privada que se usó al instalarla.
