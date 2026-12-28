# CatalunyaCraft-Dev · Distribución sin LFS

Desde la raíz del proyecto entra en la carpeta tools con `cd tools`. Mantén fuera de Git las carpetas del mundo, los ZIP y el progreso. El mapa se distribuye como archivos adjuntos a una versión del propio repositorio. Clonar el repositorio solo descarga el código.

## Preparación

Espera a que termine el generador y revisa uniones.csv. Usa la copia recién generada, antes de abrirla en Minecraft. Revisa los créditos y permisos de redistribución, los datapacks, las previsualizaciones y los metadatos de level.dat antes de publicar. No se incluyen los directorios playerdata, stats ni advancements. No se anonimiza el contenido de level.dat. Conserva una copia de seguridad.

Usa Python 3.11 o posterior desde la carpeta que contiene publicar.py. Define CC_HOME en cada terminal con la carpeta que contiene CatalunyaCraft-Completo. La carpeta publicacion se crea al lado del mundo y necesita unos 2,2 GB libres. También puedes pasar --mundo y --trabajo con otras rutas.

~~~sh
export CC_HOME="$HOME/CatalunyaCraft/desde-cero"
python3 publicar.py calcular
~~~

Para la base Q usa `export CC_HOME="$HOME/CatalunyaCraft"`. En un disco externo elige la carpeta que contiene el mundo final.

El cálculo recorre y comprime todo el mundo, elimina cada ZIP temporal al terminar de contarlo y deja el índice local. Puede tardar horas. Puedes saltarte este paso y subir directamente.

## Subida voluntaria

Necesitas GitHub CLI, una cuenta con escritura y un repositorio ya creado con al menos un commit. Sustituye TU_USUARIO y elige una etiqueta nueva.

~~~sh
gh auth login
python3 publicar.py subir --repo TU_USUARIO/CatalunyaCraft-Dev --tag v1.0
~~~

El script crea un borrador, comprime y sube por partes de menos de 1.900.000.000 bytes. Cada parte admite hasta 40.000 archivos internos. Comprueba SHA-256 con el campo digest de GitHub. El índice se sube al final. No publica automáticamente. Revisa el borrador en Releases y publica manualmente cuando esté completo.

Ante un corte, repite el comando con la misma etiqueta y el mundo sin cambios. Vuelve a comprimir desde el principio para comparar las huellas, pero evita reenviar las partes idénticas. Si cambia un archivo o falta el digest, detiene el proceso. Una subida interrumpida puede dejar un adjunto incompleto que tendrás que revisar en el borrador. Nunca reemplaza adjuntos por su cuenta. La compresión puede variar entre versiones de Python y zlib.

## Descargar y montar

Descarga el índice y todos los ZIP de esa misma versión en una carpeta nueva. Desde la carpeta del script, comprueba los archivos y extrae todos en un destino vacío. Reserva espacio para las descargas y la partida.

~~~sh
python3 publicar.py verificar --trabajo /ruta/descargas
mkdir /ruta/destino-nuevo
for p in /ruta/descargas/CatalunyaCraft-???.zip; do unzip -n "$p" -d /ruta/destino-nuevo || break; done
~~~

Coloca CatalunyaCraft-Completo en saves de Minecraft Java 1.21.4 con el juego cerrado. Conserva ambos datapacks.
