# CatalunyaCraft-Dev

Generador para Linux x86_64 que amplía el mundo de Minecraft Java 1.21.4 vanilla desde CatalunyaCraft 0.15-Q a escala 1:2. Un comando instala la base, genera regiones, comprueba los bordes, guarda el avance y ensambla la partida al terminar. No instala servicios. No incluye Minecraft ni los ZIP del mundo.

## Empezar sin perder la 0.15-Q

Usa un portátil con Linux x86_64, Python 3.11 o posterior e Internet. No necesitas una tarjeta gráfica dedicada para generar. Mantén el portátil conectado a la corriente, ventilado y sin suspensión automática. No cierres la tapa si eso lo suspende. No ejecutes el programa con sudo.

1. Extrae este ZIP. Abre una terminal en la carpeta que contiene catalunya.py.
2. Crea la carpeta de paquetes y consulta los nombres exactos.

~~~sh
mkdir -p ~/CatalunyaCraft/paquetes
python3 catalunya.py lista
~~~

3. Pon allí, sin descomprimir, A–L de 0.11, M–O de 0.13, P de 0.14 y Q de 0.15. Puedes usar enlaces simbólicos a los archivos si están en otro directorio. Evita sufijos como (1). Guarda una copia independiente de los originales. No mezcles la rama 0.16-R ni las copias de 0.12 con la generación local.
4. Inicia todo con el siguiente comando.

~~~sh
python3 catalunya.py
~~~

El script descarga y comprueba el binario oficial de Arnis 3.6.0 para Linux. Necesita las bibliotecas de ejecución de GTK 3 y WebKitGTK 4.1. Si da un error de bibliotecas, consulta el mensaje de la terminal y los paquetes disponibles para tu distribución. Si la descarga automática no funciona, coloca el binario oficial ya extraído en ~/CatalunyaCraft/bin/arnis-linux y dale permiso de ejecución. El programa comprueba su SHA-256. No uses ejecutables de otras versiones. La descarga de datos geográficos continúa necesitando red.

## Dejarlo trabajando

Solo debe ejecutarse una instancia. Si quieres cerrar la terminal, usa desde el principio esta variante en lugar del comando anterior. No cierra la sesión del usuario ni evita la suspensión.

~~~sh
mkdir -p ~/CatalunyaCraft
nohup python3 -u catalunya.py >> ~/CatalunyaCraft/progreso.log 2>&1 < /dev/null &
tail -f ~/CatalunyaCraft/progreso.log
~~~

Con nohup, Ctrl+C en tail deja de mostrar el registro y la generación sigue. Si tu sistema termina las tareas al cerrar sesión, mantén la sesión abierta. Tras apagar el equipo o perder el supervisor, lanza otra vez el mismo comando. No hay arranque automático al encender.

| Comando | Función |
| --- | --- |
| `python3 catalunya.py prueba` | Instala la base y añade una región real. Queda guardada. |
| `python3 catalunya.py` | Empieza o reanuda y sigue hasta terminar. |
| `python3 catalunya.py estado` | Muestra porcentaje, coordenadas, municipio estimado y espacio libre. |
| `python3 catalunya.py pausar` | Solicita una pausa al terminar la región en curso. |
| `python3 catalunya.py avisos` | Lista las uniones señaladas en las regiones nuevas. |
| `python3 pruebas.py` | Ejecuta pruebas locales sin generar terreno. |

Si ves un error repetido, revisa la terminal y ~/CatalunyaCraft/arnis.log. El supervisor vuelve a intentar la región tras 1, 2, 4 y 8 minutos y después cada 15 minutos. Ante un fallo persistente conserva la posición y no pasa por encima de un hueco. Los archivos que faltan al inicio requieren corregir los nombres y relanzar el script. Si se interrumpe una generación, la zona sin confirmar se repite o se termina de aplicar desde el registro pendiente. No borres la carpeta avance. Las carpetas ocultas .generando- pueden quedar tras un cierre forzado. El script no necesita que las borres para reanudar.

## RAM, almacenamiento y tiempo

Arnis recibe un hilo y un presupuesto orientativo de 2048 MB. El supervisor espera si hay menos de 2600 MiB disponibles y el trabajador intenta detener Arnis por debajo de 800 MiB o si una región supera los 30 minutos. No son límites estrictos. Arnis y el trabajador de Python terminan por región. El supervisor espera 5 segundos y vuelve a comprobar la memoria. Linux administra su caché. No se requieren cambios del kernel.

Se comprueban 4 GB libres antes de cada región. El tope de 500 GB se aplica al tamaño lógico registrado del mundo y deja margen para metadatos. Los ZIP, el sistema de archivos, registros y caché requieren espacio adicional. Los 300 GB del portátil podrían agotarse. Si necesitas cambiar de unidad, pausa y espera a que termine el programa. Copia toda la carpeta CatalunyaCraft, comprueba la copia y en cada terminal apunta a su ubicación antes de continuar.

~~~sh
export CC_HOME="/ruta/del/disco/CatalunyaCraft"
python3 catalunya.py estado
python3 catalunya.py
~~~

El porcentaje mide chunks del plan con el mar y el margen incluido. La base aporta 962.801 de 33.465.344 chunks, un 2,877 %. Se omiten 907 regiones completas. En las otras 59 regiones parciales de Q se genera un candidato y se conservan los registros comprimidos originales donde ya había chunks. Quedan 31.774 operaciones de región. La estimación temporal usa hasta las últimas 100 operaciones con la pausa entre ellas. La red, relieve y densidad urbana varían. No incluye los reintentos ni la auditoría final.

## Uniones y partida final

Todas las regiones comparten escala, origen, altura y cuadrícula de 512 bloques. Cada una se valida antes de confirmar sus archivos. Se comprueban las posiciones de los 1.024 chunks, las referencias de señalización y los dos lados de cada borde ya disponible. Las regiones parciales comprueban también los empalmes internos con la base. Se respetan los chunks heredados de Q.

El ajuste automático usa cambios pequeños de altura sobre tramos continuos de suelo natural o calzada nueva cuando la paleta lo permite. Evita modificar estructuras y agua de forma intencionada. Las heurísticas no distinguen siempre entre una calle, una azotea o una pendiente natural. El programa no asegura continuidad visual perfecta. Los avisos de altura se conservan para revisar sin detener todas las demás zonas.

Cuando se cubre el plan, el propio script comprueba la integridad, recorre las uniones de regiones, ajusta los límites de viaje y ensambla el mundo en ~/CatalunyaCraft/CatalunyaCraft-Completo sin crear otra copia de cientos de GB. Una región incompleta bloquea el cierre. Los desniveles sospechosos se anotan en ~/CatalunyaCraft/uniones.csv con coordenadas X y Z. Si hay avisos, se crea REVISAR-UNIONES.txt dentro de la partida. El 100 % mide cobertura, y la revisión visual sigue siendo independiente.

No abras la carpeta avance en Minecraft. Cuando termine, con el juego cerrado, coloca la carpeta CatalunyaCraft-Completo dentro de saves de tu instancia. Conserva los dos datapacks. Usa /function catalunya:ayuda. Los TP de la base se mantienen. Si cambias la partida jugando, no la uses como carpeta de generación. La preparación del mapa no construye una red de metro.

## Alcance y fuentes

El plan usa una aproximación cartográfica de Catalunya con margen de unos dos kilómetros y conserva toda la base. Incluye terreno y agua fuera del límite administrativo. Las etiquetas indican el municipio aproximado del centro de la región o el más próximo. Las formas y nombres de límites simplificados pueden diferir de los actuales. El plan no incluye el mapa ya generado.

- [Arnis 3.6.0](https://github.com/louis-e/arnis/releases/tag/v3.6.0), herramienta externa.
- [Spain Atlas, es-atlas 0.6.0](https://github.com/martgnz/es-atlas), a partir de datos del Instituto Geográfico Nacional de España, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Se han proyectado y simplificado los datos en una cuadrícula con margen y etiquetas aproximadas.
- Cartografía de © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright). Consulta también los créditos de Arnis y LEEME.txt del mundo para el resto de datos.

Conserva los índices de config/. Deja CC_HOME fuera del repositorio. Mantén privados los mundos, ZIP, cachés y registros. Esta herramienta se probó en sectores reales y con un cierre reducido. La generación completa y la comprobación en el cliente de Minecraft siguen pendientes.
