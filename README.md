![CatalunyaCraft · De los Pirineos al Mediterráneo, bloque a bloque](docs/assets/portada.svg)

[![Pruebas](https://github.com/PbtServers/CatalunyaCraft-Dev/actions/workflows/test.yml/badge.svg)](https://github.com/PbtServers/CatalunyaCraft-Dev/actions/workflows/test.yml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-285a70)
![Linux x86_64](https://img.shields.io/badge/Linux-x86__64-244043)
![Arnis 3.6.0](https://img.shields.io/badge/Arnis-3.6.0-326d55)
![En desarrollo](https://img.shields.io/badge/estado-en_desarrollo-e3ad48)

**CatalunyaCraft** recrea Catalunya en Minecraft Java 1.21.4 con relieve real, calles, edificios, vegetación y un subsuelo explorable. A escala 1:2, cada bloque horizontal representa unos dos metros. La partida está pensada para supervivencia en solitario, con datapacks y sin mods.

[Empezar](#empezar) · [Continuar la base Q](docs/BASE-Q.md) · [Teletransportes](datapacks/viajes/TELETRANSPORTES.md) · [Publicar el mapa](docs/PUBLICAR.md) · [Notas técnicas](docs/PROYECTO.md)

![Vista de la Sagrada Família y las calles de Barcelona a partir de los bloques del mapa](docs/assets/barcelona.jpg)

*Barcelona · Vista de los bloques de la versión 0.15. Modelo de la Sagrada Família de 15313804, 3DMR 131.*

[Estado y continuidad](CONTINUIDAD.md) · [Prompt maestro para otra IA](PROMPT-MAESTRO.md) · [Contribuir](CONTRIBUTING.md)

## Qué se genera

| Plan territorial | Regiones | Chunks | Escala |
|---|---:|---:|---:|
| Catalunya, costa y margen exterior | 32.681 | 33.465.344 | 1:2 |

Las cifras describen el objetivo de generación. El porcentaje de tu equipo se calcula con los chunks guardados, incluido el mar. Los edificios y sus interiores son aproximaciones que dependen de la cartografía disponible.

## Empezar

En Linux x86_64 con Python 3.11 o posterior, descarga el código y comprueba el entorno. Arnis necesita conexión a Internet y bibliotecas de GTK 3 y WebKitGTK 4.1. El programa obtiene el ejecutable oficial y comprueba su SHA-256. No hace falta abrir Minecraft.

~~~bash
git clone https://github.com/PbtServers/CatalunyaCraft-Dev.git
cd CatalunyaCraft-Dev
bash setup.sh
~~~

Elige **una** de las dos formas de inicio. Los datos se guardan fuera del repositorio en `~/CatalunyaCraft`. Para usar otro disco, define `CC_HOME` antes de ejecutar el instalador y en cada terminal posterior.

### Crear un mundo nuevo

~~~bash
python3 catalunya.py --desde-cero
~~~

El generador crea cuatro regiones completas en Esterri d’Àneu, verifica el origen y continúa por Barcelona. No requiere archivos de terreno previos. La salida queda en `$CC_HOME/desde-cero/`. Mantén la opción `--desde-cero` al consultar, pausar o reanudar esta partida.

### Continuar la 0.15-Q

~~~bash
python3 catalunya.py estado
python3 catalunya.py
~~~

Si ya tienes un avance en otro disco, apunta `CC_HOME` a la carpeta que contiene `avance/` y `paquetes/`. Detén el proceso anterior antes de arrancar otro. El programa usa el estado existente. Para una instalación nueva de esta modalidad se necesitan los 17 ZIP originales A–Q. [Guía de la base Q](docs/BASE-Q.md).

## Controlar la generación

| Acción | Desde cero | Base Q |
|---|---|---|
| Consultar el plan | `python3 catalunya.py plan --desde-cero` | `python3 catalunya.py plan` |
| Probar una región y guardarla | `python3 catalunya.py prueba --desde-cero` | `python3 catalunya.py prueba` |
| Ver avance y ubicación | `python3 catalunya.py estado --desde-cero` | `python3 catalunya.py estado` |
| Parar tras la región actual | `python3 catalunya.py pausar --desde-cero` | `python3 catalunya.py pausar` |
| Reanudar | `python3 catalunya.py --desde-cero --continuar` | `python3 catalunya.py --continuar` |
| Revisar uniones | `python3 catalunya.py avisos --desde-cero` | `python3 catalunya.py avisos` |

Para dejarlo trabajando con la terminal cerrada, usa esta variante en lugar de lanzar una segunda instancia.

~~~bash
mkdir -p "${CC_HOME:-$HOME/CatalunyaCraft}"
nohup python3 -u catalunya.py --desde-cero >> "${CC_HOME:-$HOME/CatalunyaCraft}/progreso.log" 2>&1 < /dev/null &
tail -f "${CC_HOME:-$HOME/CatalunyaCraft}/progreso.log"
~~~

Para la base Q quita `--desde-cero`. Desactiva la suspensión si el portátil va a permanecer encendido. Tras reiniciar Linux tendrás que volver a arrancar el script.

## Explorar el mapa

Abre [docs/index.html](docs/index.html) en un navegador tras descargar el repositorio. Busca un municipio o pulsa en una región para ver sus coordenadas. Selecciona a la vez `estado.json` y `cola.json` de la misma carpeta `avance/` para colorear tu progreso. El explorador funciona sin conexión y lee los archivos localmente.

También puedes servir el explorador desde la raíz del proyecto y visitar [localhost:8000](http://127.0.0.1:8000/).

~~~bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
~~~

## Antes de jugar

- **Memoria.** Se solicita un hilo y un presupuesto orientativo de 2.048 MB a Arnis. El supervisor comprueba la memoria disponible y reinicia los procesos de generación tras cada región.
- **Disco.** El mundo puede ocupar cientos de GB. Se comprueba el espacio antes de cada zona y se aplica un presupuesto lógico de 500 GB al mundo. Reserva espacio adicional para los originales, cachés y registros.
- **Uniones.** Hay comprobaciones de posición, altura y continuidad. El programa suaviza ciertos desniveles y anota otros en `uniones.csv`. Revisa los avisos antes de distribuir el mapa.
- **Partida.** Cuando termine el ensamblaje, coloca la carpeta `CatalunyaCraft-Completo` en la carpeta `saves` de Minecraft con el juego cerrado. Conserva los dos datapacks. Usa `/function catalunya:ayuda` para consultar los viajes.

> El proyecto está en desarrollo. Se han probado sectores reales y el cierre de un mapa reducido. La generación de todo el territorio y la validación en el cliente de Minecraft siguen pendientes. Conserva una copia independiente de tus avances.

## Continuar el proyecto

Para retomar el trabajo con otra persona o con una IA, comparte el [prompt maestro](PROMPT-MAESTRO.md), la [guía de continuidad](CONTINUIDAD.md) y la salida actual de `estado`. El progreso real está en tu disco.

## Desarrollo

Ejecuta `python3 pruebas.py` para comprobar los índices, la cuadrícula, los teletransportes, el montaje y la recuperación ante fallos sin descargar el mundo. Consulta las [notas de desarrollo y atribuciones](docs/PROYECTO.md). El código propio se distribuye bajo la [licencia MIT](LICENSE). Los datos y las herramientas externas conservan sus licencias.
