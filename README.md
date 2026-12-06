# Steal an Egg Server Hopper

Aplicación de escritorio para Windows 11 que consulta la lista pública de servidores de Roblox para el juego indicado y abre un servidor elegido con el cliente oficial de Roblox.

## Funciones
- F7: consultar servidores públicos.
- F8: abrir otro servidor de los encontrados, evitando los ya abiertos durante la búsqueda.
- Ordena primero los servidores con 1 o 2 jugadores; después, los que tengan menos jugadores.
- Lista jugadores, capacidad y ping cuando Roblox proporciona ese dato.

## Requisitos
- Windows 11.
- Python 3.10 o posterior (solo para ejecutar desde el código o compilar).
- Roblox instalado desde una fuente oficial para abrir el juego.
- Conexión a Internet.

## Ejecutar desde el código
1. Instala Python desde https://www.python.org/downloads/ y marca **Add Python to PATH**.
2. Extrae el ZIP en una carpeta.
3. Abre esa carpeta en el Explorador.
4. Haz doble clic en `build_exe.bat` para instalar dependencias y compilar, o abre CMD en la carpeta y ejecuta:
   `py -m pip install -r requirements.txt`
   `py app.py`

## Crear el EXE
Haz doble clic en `build_exe.bat`. Al terminar, el EXE estará en:
`dist\StealAnEggServerHopper.exe`

El EXE es portable en el sentido de que no requiere Python instalado en el PC donde se ejecuta. Roblox sí debe estar instalado para entrar a una partida.

## Uso
1. Inicia la aplicación.
2. Pulsa **Buscar (F7)**.
3. Selecciona un servidor y pulsa **Abrir servidor seleccionado**, o pulsa **Cambiar servidor (F8)** para abrir el siguiente servidor disponible de la lista.
4. Roblox puede mostrar una confirmación para abrir el cliente oficial.

## Límites y privacidad
- Solo consulta el endpoint público de listado de servidores de Roblox. No inicia sesión, no solicita cookies ni contraseñas, no inyecta código y no modifica Roblox.
- El ID `107778070777162` se usa como Place ID. Si Roblox no reconoce ese ID como Place ID público, la consulta devolverá un error.
- La disponibilidad y el orden de los servidores dependen de Roblox. La aplicación examina hasta 8 páginas por búsqueda (hasta 800 entradas si existen); no garantiza encontrar siempre servidores de 1 o 2 jugadores.
- F7/F8 son atajos globales mientras la aplicación está abierta. Si otra aplicación intercepta esas teclas, los atajos podrían no funcionar.
- Roblox puede cambiar su API o el protocolo de inicio; si lo hace, puede ser necesario actualizar el programa.

## Seguridad
El proyecto no incluye exploits, inyectores, extensiones de navegador, macros de juego ni automatización de acciones dentro del juego.


## Compilar automáticamente en GitHub (sin instalar Python en tu PC)

El proyecto incluye `.github/workflows/build-windows.yml`. GitHub Actions compila el EXE en una máquina Windows y lo publica como artefacto descargable.

1. Inicia sesión o crea una cuenta en https://github.com/.
2. Crea un repositorio nuevo (puede ser privado).
3. Sube **todo el contenido** de esta carpeta al repositorio, incluida la carpeta oculta `.github/workflows/`.
4. Abre la pestaña **Actions** del repositorio.
5. Espera a que termine el flujo **Build Windows EXE** con una marca verde.
6. En la ejecución completada, baja hasta **Artifacts** y descarga `StealAnEggServerHopper-Windows`.
7. Extrae ese ZIP: dentro estará `StealAnEggServerHopper.exe`.

También puedes iniciar la compilación desde Actions → Build Windows EXE → Run workflow.

Nota: GitHub requiere que tú inicies sesión y subas el proyecto; este asistente no puede crear ni acceder a tu cuenta de GitHub. El artefacto de Actions queda disponible durante 14 días.
