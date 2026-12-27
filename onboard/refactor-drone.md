# Refactor de los scripts a la clase `Drone`

Estado a 2026-12-26. Este documento cubre **solo el refactor**: qué se ha hecho y qué problemas quedan en este código. El resto de la fase 0 está en la [hoja de ruta](../README.md#hoja-de-ruta) y en [pendientes.md](../docs/pendientes.md).

El refactor no cambia la lógica ni las decisiones de los scripts originales (`Piloto/Scripts/1. Testeos`), que siguen intactos. Los problemas encontrados no se han corregido: están marcados como `TODO` en el código y resumidos aquí.

## Hecho

- **`drone.py`**: clase `Drone` con conexión, modos, armado, despegue, aterrizaje, movimiento, seguimiento por GPS y sensor de distancia. Una instancia por conexión.
- **`tests/`**: scripts manuales que usan la clase (no son tests automáticos).

| Script | Qué hace |
|---|---|
| `manual_control.py` | Control manual con teclado o ratón (Tkinter) |
| `websocket_server.py` | Botones del ESP32 por WebSocket |
| `drone_takeoff_test.py` | Despegue e ir a un punto |
| `drone_follow_gps_test.py` | Seguimiento por GPS |
| `walk_sim.py` | Simula a una persona andando; no usa `Drone` |
| `object_detection.py` | Sensor de distancia simulado |
| `debud_test.py`, `message_checker.py` | Depuración y lectura de mensajes |

Para abrir el control manual, con SITL y MAVProxy en marcha:

```
cd ~/Piloto/drone-manager
~/venv-ardupilot/bin/python onboard/tests/manual_control.py
```

## Comprobado

- Código original y nuevo comparados con una conexión que graba los mensajes: 76 comparaciones, 0 diferencias.
- Las dos ventanas de control manual, contra SITL: los mismos 26 mensajes, en el mismo orden.
- **Sin probar:** `websocket_server.py` con un ESP32 real. Solo se han comparado las acciones de los botones.

## Por hacer

### 1. Seguridad: antes de un vuelo real

- [X] **Coordenadas de `drone_takeoff_test.py`:** apuntan al Atlántico Sur. Probablemente la latitud es 42.2027, sin el signo menos.
- [X] **`stop_command()`:** cambia a LOITER y, sin emisora, el dron desciende (V-03). En SITL pasó de 20 m al suelo en unos 15 s simulados.
- [X] **`go_to()`:** hacer obligatoria la altitud. Sin ella va a 10 m; en SITL bajó de 20 a 10 m.
- [X] **Botón Land:** elegir entre LAND y RTL. Hoy hace RTL, que primero vuelve al punto de despegue.
- [ ] **Desconexión del ESP32 con un botón pulsado:** nadie manda parar. Solo actúa el límite de 3 s de ArduPilot (`GUID_TIMEOUT`).
- [ ] **Velocidades manuales:** son 5 m/s; ADR-012 fija 1 m/s, y 0,5 m/s en vertical.
- [ ] **Velocidad de giro:** se piden 5 rad/s (286 °/s); en SITL llegó a 70 °/s. Comprobar si se querían grados.
- [ ] **Armado:** añadir una comprobación de seguridad antes de armar.

### 2. Esperas y confirmaciones

- [ ] **`wait_for_heartbeat()`:** límite de tiempo; espera para siempre si no hay dron.
- [ ] **`arm_motors()`:** comprobar el ACK y poner límite de tiempo. Confirmado en SITL: sin GPS, el armado se rechaza y sigue esperando.
- [ ] **`takeoff()`:**
  - [ ] Límite de tiempo y margen de altura. Confirmado en SITL: si un RTL lo interrumpe, sigue esperando.
  - [ ] Devolver `True` al terminar bien; hoy devuelve `None`.
  - [ ] Armar por sí mismo si falla por no estar armado (ya decidido en `pendientes.md`).
  - [ ] Cambiar a LOITER o BRAKE si falla (idea del código original; tener en cuenta el problema de LOITER de arriba).
- [ ] **`land()`:** esperar al desarmado o usar un margen. Solo termina si la altitud es exactamente 0; en la prueba en SITL sí terminó.
- [ ] **Mensajes de posición:** pedirlos a ArduPilot (`SET_MESSAGE_INTERVAL`). Hoy los pide MAVProxy; sin ellos, `takeoff()` y `land()` no terminan.
- [ ] **Lector único de MAVLink (V-09):** dos hilos no pueden esperar mensajes en el mismo `Drone`. En SITL se perdieron 13 de 30 confirmaciones.
- [ ] **`set_speed()`:** comprobar el ACK.
- [ ] **`go_to()`:** usar `MAV_CMD_DO_REPOSITION`, que sí tiene ACK.

### 3. Control manual

- [ ] **Repetir la velocidad a 5 Hz** mientras se mantiene el control (ADR-012). Hoy se manda una vez y el dron se para a los 3 s.
- [ ] **Sumar los controles pulsados** (ADR-012). Hoy el último sustituye a los demás, y soltar uno los para todos.
- [ ] **Segunda conexión al despegar:** después, Land funciona, pero congela la ventana 3 s e imprime un "No ACK" falso. Se mantuvo a propósito para no cambiar la lógica; depende de V-09. No sirve por puerto serie.
- [ ] **Cerrar la conexión** al cerrar la ventana.

### 4. Otros

- [ ] **`follow_gps()`:** añadir una pausa (ADR-009: 5 Hz como máximo) y no depender de la carpeta actual para encontrar `gps_data.txt`.
- [ ] **`message_checker.py`:** el texto dice `DISTANCE_SENSOR`, pero lee `GLOBAL_POSITION_INT`.
- [ ] **Probar `websocket_server.py`** con el ESP32 real.

## Scripts no migrados

- **`camera_takeoff.py`** (gestos con la cámara): se dejó fuera; sigue usando `drone_actions.py`.
- **`followed_system.py`**: simula la posición de un líder; no usa `drone_actions.py`. Queda por decidir si se migra.
- **Scripts de profundidad y cámara de Gazebo:** no hablan con el dron.
