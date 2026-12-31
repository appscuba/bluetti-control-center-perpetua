# Bluetti Control

Variante basada en el APK 3.4.0 proporcionado. La versión preparada es **3.4.8-perpetua** (versionCode 363), con el nombre visible exacto **Bluetti Control**. Conserva el paquete de actualización `com.daikel.bluettielite.perpetua` y el acceso local completo sin licencia, activación ni contador de prueba.

## Alcance

- **Relay desactivado:** las rutas de cliente que podían recurrir al relay y la publicación del servidor en relay quedan fijadas en apagado. No se eliminan las conexiones directas ni las funciones de red no relacionadas con relay.
- **Internet conservado:** permanecen los permisos `INTERNET` y `ACCESS_NETWORK_STATE`. Se mantienen la copia en la nube, el clima/calidad del aire, las actualizaciones online y los demás servicios de internet de la app.
- **Bluetooth y almacenamiento local:** se conservan las funciones locales y los permisos Bluetooth LE. Las restricciones Android y controles que no son de licencia se mantienen.
- **Icono HD corregido:** se conserva el contorno completo de la batería y se encaja el dibujo dentro del círculo central seguro para máscaras redondas/adaptativas; el recorte rectangular anterior ya no se aplica sobre la batería.
- **Guard de permisos de conexión corregido:** un permiso concedido ahora deja continuar al intento BLE; un permiso ausente o un error al consultarlo detiene el flujo como denegado. La inversión lógica de 3.4.4 impedía llegar a `connectGatt()` cuando la comprobación del permiso se cumplía.
- **Defensa BLE preventiva:** `isEnabled()` y `connectGatt()` manejan denegaciones/cambios de estado esperables. Si GATT lanza `SecurityException`/`IllegalStateException` o devuelve `null`, la app muestra un error y restablece los indicadores para permitir un nuevo intento.
- **Protección global de callbacks BLE:** los callbacks de `BluetoothGattCallback` quedan protegidos frente a excepciones `Exception` inesperadas que escapen de su procesamiento; se registran en Logcat y se contienen para evitar que un fallo del callback cierre el proceso. Esto es una contención defensiva, no sustituye la prueba real ni identifica por sí sola la causa original.
- **Parser BLE defendido:** los callbacks de notificación registran y descartan una excepción `Exception` del parser para que un paquete inesperado o una excepción JCA no se propague desde el callback. Es una mitigación preventiva, no una causa confirmada del cierre.
- **Descubrimiento GATT protegido:** si `discoverServices()` lanza una excepción en la etapa posterior al MTU, el flujo entra al estado de error BLE existente en vez de dejar escapar la excepción del callback. Esto tampoco confirma que esa fuera la causa del cierre observado.
- **Control DC:** si el adaptador de comando devolviera un `Boolean` nulo, la app responderá como envío fallido en vez de desempaquetarlo. El writer GATT ya captura excepciones Java habituales, y el toque de la tarjeta DC no invoca directamente `connectGatt()`.
- **Consulta sin conexión:** si el analizador encuentra un grupo vacío en el historial local, registra el caso y usa la salida de respaldo existente en lugar de lanzar `NoSuchElementException`. Es un riesgo estático, no una causa confirmada del cierre.
- **Pantalla de configuración:** puede seguir apareciendo la pantalla heredada de relay; en esta variante su estado se fuerza a apagado.
- **Verificación estática:** se reconstruye y vuelve a decodificar el APK; se verifican paquete, versión, nombre visible, guard de permisos concedidos, estado local completo, permisos de red/Bluetooth, manejo de DC/offline, captura del parser y de `discoverServices()`, y relay fijado en `false`.
- **Pruebas pendientes:** falta confirmar la conexión BLE con la estación AC180 en el Samsung A17, además de DC, «Consultar sin conexión» con historial vacío y con eventos, widgets y servicios online. No se ha compilado ni probado esta revisión.
La variante mantiene la firma anterior para instalarse como actualización de `3.4.6-perpetua`; no reemplaza la app original.

## Archivos principales

- `input/Bluetti_Control_Center_v3.4.0.apk`: APK base proporcionado.
- `scripts/patch.py`: modificaciones smali, nombre visible y verificaciones de acceso local, protecciones BLE/DC/offline, permisos y relay apagado.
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

El APK firmado se escribe en `dist/BluettiControl-3.4.8-perpetua.apk`. El keystore y sus contraseñas no deben añadirse al repositorio. Para actualizar una instalación previa, hace falta firmar con la misma clave privada usada para instalarla.
