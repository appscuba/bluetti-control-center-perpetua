# Bluetti Control

Variante basada en el APK 3.4.0 proporcionado. La versión preparada es **3.4.3-perpetua** (versionCode 358), con el nombre visible exacto **Bluetti Control**. Conserva el paquete de actualización `com.daikel.bluettielite.perpetua` y el acceso local completo sin licencia, activación ni contador de prueba.

## Alcance

- **Relay desactivado:** las rutas de cliente que podían recurrir al relay y la publicación del servidor en relay quedan fijadas en apagado. No se eliminan las conexiones directas ni las funciones de red no relacionadas con relay.
- **Internet conservado:** permanecen los permisos `INTERNET` y `ACCESS_NETWORK_STATE`. Se mantienen la copia en la nube, el clima/calidad del aire, las actualizaciones online y los demás servicios de internet de la app.
- **Bluetooth y almacenamiento local:** se conservan las funciones locales y los permisos Bluetooth LE. Las restricciones Android y controles que no son de licencia se mantienen.
- **Pantalla de configuración:** puede seguir apareciendo la pantalla heredada de relay; en esta variante su estado se fuerza a apagado.
- **Verificación estática:** se reconstruye y vuelve a decodificar el APK; se verifican paquete, versión, nombre visible, estado local completo, permisos de red y Bluetooth conservados y los modelos de relay fijados en `false`.
- **Pruebas pendientes:** conexión real por BLE, widgets, nube y proveedores online en Android. No se ha probado hardware desde este build.

La variante mantiene la firma anterior para instalarse como actualización de `3.4.2-perpetua`; no reemplaza la app original.

## Archivos principales

- `input/Bluetti_Control_Center_v3.4.0.apk`: APK base proporcionado.
- `scripts/patch.py`: modificaciones smali, nombre visible y verificaciones de acceso local, permisos y relay apagado.
- `build.sh`: descarga Apktool 2.11.1 y Android Build Tools si faltan, recompila y alinea; firma con un keystore local o prepara un artefacto alineado sin firma para CI si `BUILD_UNSIGNED=1`.
- `.github/workflows/build.yml`: compila en Actions y deja temporalmente el APK alineado sin firma en un Release privado en borrador para transferirlo a la firma local. Ese borrador no es un APK instalable ni se publica como versión final.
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

El APK firmado se escribe en `dist/BluettiControl-3.4.3-perpetua.apk`. El keystore y sus contraseñas no deben añadirse al repositorio. Para actualizar una instalación previa, hace falta firmar con la misma clave privada usada para instalarla.
