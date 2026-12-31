# Reconstrucción híbrida — Bluetti Control Center Perpetua

## Objetivo
Corregir el cierre de la aplicación después de conectar una estación BLUETTI, conservando la identidad instalable existente y evitando regresiones en BLE, servicio en segundo plano y widgets.

## Inventario confirmado en el repositorio
- APK base: `input/Bluetti_Control_Center_v3.4.0.apk`.
- La aplicación Android original está compilada con Kotlin/Jetpack Compose; el repositorio actual no contiene el proyecto fuente Kotlin/Gradle completo.
- La modificación actual se realiza sobre bytecode Smali mediante `scripts/patch.py` y Apktool.
- El manifiesto original declara `MainActivity`, `StationService`, receptor de arranque y cinco proveedores de widgets.
- La versión preparada es 3.4.8-perpetua, versionCode 363 y applicationId `com.daikel.bluettielite.perpetua`.
- El repositorio ya contiene defensas preventivas para permisos BLE, connectGatt, callbacks, parseo de notificaciones y discoverServices. La documentación reconoce que ninguna de ellas confirma la causa del cierre.
- `build.sh` requiere un keystore externo para producir un APK firmado. El workflow de GitHub genera únicamente un APK alineado sin firma.

## Estrategia híbrida por etapas

### Etapa 1 — Auditoría reproducible del APK
1. Decodificar el APK base y la variante 3.4.8 en entornos separados.
2. Inventariar clases Smali y recursos relacionados con MainActivity, StationService, navegación, estado de estación y widgets.
3. Comparar las diferencias introducidas por el parcheador y verificar que no se hayan alterado rutas de ciclo de vida o inicialización de la interfaz.
4. Identificar el flujo de retorno a la actividad tras establecer GATT y el ciclo de vida del servicio foreground.

### Etapa 2 — Diagnóstico del cierre
1. Obtener Logcat del Samsung A17 con Android 16 durante una reproducción.
2. Clasificar la excepción por componente: actividad/UI, servicio, parcelable/estado, callback BLE o permisos.
3. Corregir el componente causante con un cambio mínimo y añadir una comprobación estática que evite regresiones.
4. No ocultar errores generales ni silenciar excepciones de la interfaz como sustituto de corregir la causa.

### Etapa 3 — Preservación de compatibilidad
- Mantener package/applicationId `com.daikel.bluettielite.perpetua`.
- No cambiar el versionCode de publicación hasta definir una versión de prueba.
- No sustituir ni generar una clave de firma nueva.
- Antes de distribuir una actualización, comparar el certificado SHA-1 del APK instalado/original con el certificado de la clave de firma disponible. El mismo package name no garantiza que Android acepte la actualización.
- Mantener el servicio BLE y los cinco widgets, validando sus acciones y actualización de datos.

### Etapa 4 — Verificación antes de compilar para el usuario
- Decodificación y recompilación sin errores.
- Verificación del manifiesto, package, versionCode y certificado.
- Pruebas de conexión, desconexión, reconexión y apertura de la interfaz con el AC180.
- Verificación de widgets, notificación del servicio foreground, controles AC/DC y estabilidad al volver de segundo plano.
- No publicar APK sin firma correcta ni afirmar que se corrigió sin prueba en el Samsung A17.

## Estado de inicio
Esta rama registra la estrategia y el inventario inicial. Todavía no contiene una corrección funcional del cierre: falta el registro de la excepción y una auditoría comparativa del bytecode. No se ha compilado ni firmado ningún APK.
