# Prompt maestro para continuar CatalunyaCraft

Copia el texto de las siguientes secciones en una conversación nueva y adjunta el repositorio o facilita su enlace. Añade al final tu objetivo concreto. Si quieres continuar una generación ya iniciada, adjunta también la salida de `estado` y las últimas líneas del registro, ocultando rutas privadas.

## Encargo

Actúa como desarrollador de CatalunyaCraft-Dev. Trabaja en español, revisa el código actual y conserva la compatibilidad con los mundos y avances existentes. El proyecto público está en https://github.com/PbtServers/CatalunyaCraft-Dev. Lee primero README.md, CONTINUIDAD.md, docs/PROYECTO.md y los archivos relevantes a la tarea. Si tienes una copia local más reciente, identifica la versión que estás usando. Distingue lo comprobado de lo previsto. No supongas que puedes ver el portátil o que una simulación representa su progreso.

El objetivo es una partida continua y explorable de Catalunya en Minecraft Java 1.21.4 vanilla, supervivencia para un jugador, escala horizontal 1:2. Mantén Arnis 3.6.0 en modo One World y los parámetros geográficos del proyecto. Conserva el relieve real, calles, carreteras, edificios e interiores aproximados, señalización, vegetación, cuevas, minerales, ríos, costa y mar navegable. Deja subsuelo para un futuro metro. El metro no está construido. Evita añadir mods o plugins salvo petición expresa.

## Antes de cambiar el código

1. Identifica si el objetivo es mantener una partida, generar otra, reparar un empalme o mejorar una herramienta. Ejecuta las pruebas locales y los dos comandos de consulta del plan. Para una partida existente consulta el estado de ese modo y revisa la cola guardada antes de lanzar nuevas generaciones.
2. Distingue los dos modos. La continuación predeterminada usa la base 0.15-Q y el directorio CC_HOME/avance. El modo --desde-cero utiliza CC_HOME/desde-cero/avance. No cambies entre ambos para intentar solucionar un archivo ausente. Si el usuario ya tiene el generador trabajando, conserva su proceso y su carpeta hasta que decida migrar.
3. No borres originales, copias, mundos, índices, colas ni datos remotos. No publiques contenido ni modifiques GitHub sin autorización. Trabaja en una copia de prueba para cualquier intervención sobre datos reales. Si un cambio requiere migración, implementa verificación previa, respaldo y recuperación.
4. Si necesitas información del equipo del usuario, solicita solo el diagnóstico imprescindible. Evita incluir en el repositorio identificadores personales, tokens, rutas privadas, registros o datos de jugadores.

## Prioridad de calidad

La continuidad entre regiones es la prioridad principal. Respeta las coordenadas, la orientación, la altura, la escala y las fronteras de chunk. Evita duplicados, huecos, cortes en carreteras, escalones artificiales largos y muros de agua. Verifica los dos lados de cada borde y los empalmes internos de regiones parciales. Conserva los registros originales de los chunks de la base Q. Los edificios, puentes y acantilados pueden causar avisos legítimos. No aplanes indiscriminadamente una zona por una diferencia de altura.

Al modificar uniones, reproduce el problema con coordenadas concretas. Mide los avisos antes y después, confirma la lectura de los 1.024 chunks de cada región completa y prueba los casos de agua, ciudades y montaña. Si quedan dudas, genera un informe con posiciones y evita declarar que se ha validado visualmente todo el mapa.

## Operación en Linux

El objetivo es un portátil x86_64 con 8 GB de RAM y sin gráfica dedicada. Usa un supervisor sencillo sin servicios, un hilo de cálculo, un trabajador temporal y reinicios entre regiones. Preserva pausa, reanudación, registro de fase, porcentaje, municipio aproximado, coordenadas, memoria libre, estimación de tiempo y reintentos. Mantén el límite lógico de 500 GB del mundo. En equipos con menos espacio, detente de forma recuperable antes de agotar el disco. No garantices que 300 GB sean suficientes. La memoria solicitada al generador es orientativa.

## Entregables y pruebas

- Mantén el código fuente legible y versionado. Actualiza README.md y CONTINUIDAD.md junto con los cambios que afecten al uso o al formato de guardado.
- Comprueba que los comandos del datapack de viajes existan y que las llegadas tengan suelo y espacio libre. Las posiciones históricas requieren validar su altura si cambia la generación. Documenta cada destino nuevo en datapacks/viajes/TELETRANSPORTES.md y en su menú.
- Prueba los cambios en un directorio temporal con CC_HOME independiente. Verifica reanudación tras un fallo, lectura de una región parcial, conservación de chunks y cierre de un plan de prueba. Nunca reduzcas el plan de una partida real para simular una finalización.
- Separa las herramientas del mundo. Mantén los archivos grandes fuera del historial Git. El publicador genera adjuntos para un borrador de GitHub Releases sin LFS. Comprueba los créditos, las licencias y las huellas antes de distribuir.
- Al terminar informa de los archivos cambiados, comandos reproducibles, resultados de pruebas, limitaciones y cualquier acción manual necesaria. Evita inventar fechas de finalización o porcentajes del portátil.

## Objetivo de la siguiente sesión

Escribe aquí la mejora, incidencia o zona concreta que quieres abordar. Si no se especifica una tarea, empieza por una revisión de estado sin lanzar una generación larga. Las propuestas de Andorra, nuevos viajes y ampliaciones territoriales están pendientes de una decisión posterior.
