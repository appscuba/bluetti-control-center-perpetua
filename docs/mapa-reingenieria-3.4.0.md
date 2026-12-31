# Bluetti Control Center 3.4.0 — mapa estático del APK

## Resumen

El paquete (`com.daikel.bluettielite`, versión 3.4.0 / código 355) combina una app Android nativa en Kotlin/Jetpack Compose, funciones Bluetooth Low Energy (BLE), servicio de monitoreo en segundo plano, cinco widgets y una interfaz web/PWA en español servida desde `assets/web/`. La app admite operación local y modo cliente remoto; el cliente web habla con un servidor por WebSocket en el mismo origen.

El inventario se obtuvo leyendo el manifiesto, recursos, cadenas y código del APK sin instalarlo ni conectarlo a una estación. Las funciones marcadas abajo son las que aparecen implementadas o declaradas estáticamente; no se verificó su comportamiento con hardware.

## Mapa de pantallas y funciones

| Área | Qué aparece en el APK |
|---|---|
| **Activación / licencia** | Estado de licencia, prueba de 5 días o modo limitado; identificador del equipo; actualización de prueba y lectura de clave mediante QR o pegado manual. El permiso de cámara se usa para escanear el QR. |
| **Estación** | Estado y porcentaje de batería, salud/capacidad estimada, ciclos, energía cargada/descargada y calibración; potencia y medidas de entrada/salida; alertas de red, corrientes, consumo y batería; banco de celdas, diferencias y temperatura. Incluye tarjeta/flujo de estación y clima. |
| **Control** | Salidas AC/DC, recuperación automática («Auto ON»), apagado de estación; carga AC en modos Silencioso/Estándar/Turbo/Personalizado y límite de corriente; refuerzo de red, protección de carga y carga inteligente; entrada DC (baterías/paneles) y alta corriente; ECO, Power Lifting y frecuencia 50/60 Hz. Algunas funciones están sujetas a perfil/modelo o rol de control. |
| **Cielo / solar** | Gráfica del panel en vista día/semana/mes, zoom y pantalla completa, detalles, limpieza estimada, condiciones solares y exportación PNG/CSV. Hay ajustes de parámetros y ubicación GPS; la interfaz indica que latitud/longitud alimentan cálculo solar y pronóstico. |
| **Clima** | Selección/orden o combinación de proveedores, intervalo de consulta, claves API cuando corresponda y actualización manual. Se observan referencias a Open-Meteo, OpenWeatherMap, Visual Crossing y WeatherAPI. |
| **Diagnóstico y fallos** | Buscador/guía de códigos de firmware, filtros de fallos/alertas/protecciones, historial capturado por la app y lectura paginada de memoria de fallos del equipo por Bluetooth. El escaneo completo se describe explícitamente como solo lectura; guarda capturas y permite compartir registros. |
| **Ajustes / conexión** | Tema, fuente del pronóstico (servidor o este equipo), configuración de enlace local/cliente y reconexión/desconexión. La app distingue rol de control y rol de solo lectura. También aparecen ajustes de protección, avisos, notificaciones y preferencias de interfaz. |
| **Temporizadores** | Programación de encendido/apagado, salidas y opciones asociadas a estado de carga/condiciones. La UI web avisa que el servidor ejecuta temporizadores y que algunos eventos dependen de que el enlace esté activo. |
| **Copias** | El código nativo contiene exportación/restauración de copias `.bccbackup` y rutas de respaldo en nube sujetas a licencia y a disponibilidad/configuración del servidor. |

## Capa web/PWA

- `assets/web/index.html` contiene la UI responsive en español y JavaScript inline (aprox. 253 KB). Tiene acceso con contraseña, pestañas Estación/Cielo/Control, modales para alertas, historial, batería, temporizadores, Auto ON, carga inteligente, clima y parámetros solares.
- La conexión usa `ws://` o `wss://` al origen actual en `/ws`; admite un identificador de sala en rutas `/s/{sala}`. Mensajes visibles incluyen `auth`, `cmd`, `get_snapshot`, `get_sky`, `get_alert_cfg`/`set_alert_cfg`, `wx_cfg` y `sky_params`; el cliente maneja respuestas `snapshot`, `delta`, `sky`, `alert_cfg`, `wx_cfg`, `ack` y estado de autenticación.
- El `service worker` conserva una copia de la portada para modo sin conexión y cachea iconos/manifiesto; los datos de estación y los mandos en vivo requieren el enlace al servidor.
- **Nota de seguridad visible en el código:** el cliente web conserva la contraseña de acceso en `localStorage`, además de guardar una última instantánea de estado. Evitar usarlo en un navegador compartido o borrar sus datos al terminar.

## Capa Android, recursos y dependencias

- **Requisitos:** minSdk 26 (Android 8), targetSdk 34, compilado con SDK 35. Kotlin 2.0.21; metadatos de compilación Gradle 8.10.2 y Android Gradle Plugin 8.7.3.
- **Componentes nativos declarados:** `MainActivity`, pantalla de activación, configuración de widgets, `StationService` foreground de tipo dispositivo conectado, receptor de arranque y cinco proveedores de widgets. La notificación persistente puede resumir telemetría y expone acciones visibles para desconectar, alternar AC y apagar el equipo.
- **Widgets:** Estándar 4×2; Compacto 4×1; Gráfica del día 4×3; Micro 1×1; Mini 2×1. Las acciones rápidas codificadas incluyen AC/DC, Auto ON, ECO, Power Lifting, alta corriente DC, ciclo de modo de carga, carga inteligente y refuerzo.
- **Permisos declarados:** Bluetooth/Bluetooth Admin heredados, Bluetooth Scan/Connect, ubicación fina/aproximada, Internet/estado de red, cámara (opcional), notificaciones, vibración, foreground service conectado, wake lock, arranque completado e instalación de paquetes. La presencia en el manifiesto no prueba que cada permiso se use en todos los flujos.
- **Bibliotecas principales observadas:** Jetpack Compose 1.7.6; Material 3 1.3.1; Activity Compose 1.9.3; AndroidX Core 1.15.0; Lifecycle 2.8.7; Kotlin Coroutines 1.8.1. Incluye `libandroidx.graphics.path.so` para arm64-v8a, armeabi-v7a, x86 y x86_64.
- **Recursos empaquetados relevantes:** iconos de app y PWA, `assets/web/index.html`, manifiesto y service worker, además de `assets/qr_pago.png`. El APK pesa aproximadamente 3.18 MB.
- **Destinos de red codificados:** endpoint de versión en `bluetticontrolcenter.surge.sh/version.json`; proveedores meteorológicos indicados arriba; enlaces de distribución/contacto a Apklis y Telegram. El servidor de estación puede configurarse y la PWA utiliza el mismo origen; no aparece una URL fija de servidor Bluetti dentro del cliente web.

## Qué queda fuera de este mapa

La inspección estática confirma que hay lógica BLE nativa y lógica de interfaz/servidor, pero no determina por sí sola qué modelos Bluetti son compatibles en la práctica, ni valida la secuencia de emparejamiento, comandos sobre hardware, permisos en ejecución o servicios remotos. Parte del bytecode está ofuscado; para confirmar compatibilidad/protocolo y flujos condicionales haría falta una prueba controlada con una estación y servidor autorizados.
