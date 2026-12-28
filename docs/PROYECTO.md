# Cómo funciona CatalunyaCraft

[Inicio](../README.md) · [Base Q](BASE-Q.md) · [Publicación](PUBLICAR.md) · [Viajes](../datapacks/viajes/TELETRANSPORTES.md)

## Dos puntos de partida

El modo por defecto conserva la ruta de trabajo del generador Linux 0.15-Q. Si ya hay un estado en `CC_HOME/avance`, el supervisor reanuda la cola guardada. Si no lo hay, requiere la base original y sus huellas. Antes de cambiar de versión, pausa el proceso anterior, guarda una copia de los avances y utiliza una carpeta separada para el nuevo código.

El modo `--desde-cero` usa `CC_HOME/desde-cero/avance`. Crea 4.096 chunks iniciales en Esterri d’Àneu con el origen del proyecto, activa el datapack de viajes y deja que Arnis prepare la altura extendida. La zona inicial ocupa cuatro regiones completas. Las 32.677 regiones restantes se procesan una a una.

No se necesita la opción histórica de reconstrucción para ejecutar ninguno de los dos modos.

## Coordenadas y cobertura

La proyección usa el origen 42.62799° N, 1.12287° E. X aumenta hacia el este y Z hacia el sur. La escala de referencia es medio bloque por metro. El área real de cada cuadrícula cambia ligeramente con la latitud.

El archivo [plan.json](../config/plan.json) contiene filas de tres valores. Son los índices de región X y Z y la etiqueta municipal aproximada. Para convertir una región en coordenadas de bloque multiplica los índices por 512. La esquina opuesta se obtiene sumando 511 a cada coordenada inicial.

El contorno es una aproximación con margen exterior. Las regiones de mar también cuentan para el progreso. Una etiqueta municipal no acredita que el municipio entero esté generado. El plan puede entrar en países vecinos cerca de la frontera. Una expansión completa de Andorra sigue pendiente.

## Proceso y recuperación

1. El supervisor comprueba la memoria y arranca un trabajador de Python. El trabajador lanza Arnis 3.6.0 con un hilo de cálculo y usa una carpeta temporal.
2. El programa comprueba las coordenadas, las referencias a mapas de señalización y los 1.024 chunks. En una región parcial conserva los registros comprimidos anteriores.
3. Comprueba los bordes disponibles. Los cambios de altura sobre ciertas superficies continuas pueden suavizarse. El programa registra una muestra de avisos de altura y empalmes internos.
4. Un registro pendiente conserva las huellas de los archivos que se van a incorporar. Si el proceso cae durante la incorporación, la siguiente ejecución intenta completarla antes de seguir.
5. Cada trabajador termina y el supervisor espera cinco segundos. Si una zona falla se reintenta con esperas crecientes. Los errores persistentes de disco, conectividad o dependencias necesitan intervención.
6. Tras completar la cola, se comprueban las regiones, se actualizan los índices y límites del datapack y se renombra el mundo. Si quedan avisos, consulta `uniones.csv` y `REVISAR-UNIONES.txt`.

### Archivos que conviene respaldar

Guarda la carpeta completa de trabajo y, si usas Q, los 17 ZIP originales en una copia independiente. El índice y el registro de progreso por sí solos no contienen el mundo. Evita abrir Minecraft sobre la carpeta de generación. La aplicación no incorpora las construcciones de los jugadores en las futuras regeneraciones.

## Reproducibilidad

Los datos remotos y algunos objetos generados cambian. Una partida nueva puede diferir en edificios, vegetación, cuevas y señalización. Los ajustes históricos de profundidad del mar y las rampas locales de Q solo se conservan al reutilizar la base que ya los contiene. Las rutas, los TP y las alturas de la guía proceden de Q. Revísalos en una copia antes de usarlos en supervivencia, sobre todo en cuevas.

Para consultar las 31 áreas originales ejecuta `python3 tools/reconstruir_015.py --plan`. La utilidad histórica admite una ruta al ejecutable de Arnis 3.6.0 en lugar de `--plan` y requiere las bibliotecas de `tools/requirements-015.txt`. Trabaja en un directorio vacío, utiliza cuatro hilos y solo reproduce la fase inicial histórica. No instales su salida encima de otro mundo ni la presentes al instalador de Q como una copia exacta.

## Próximos objetivos

- Validar el mundo completo en Java 1.21.4 y revisar las uniones señaladas.
- Recalcular y comprobar destinos de viaje en cada nueva generación.
- Estudiar una ampliación de Andorra con frontera funcional sin sobrescribir las regiones existentes.

## Datos y licencias

- [Arnis 3.6.0](https://github.com/louis-e/arnis/releases/tag/v3.6.0). Se descarga por separado.
- Cuadrícula de municipios derivada de [Spain Atlas 0.6.0](https://github.com/martgnz/es-atlas) y datos del Instituto Geográfico Nacional de España, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). La adaptación incluye proyección, margen y etiquetas aproximadas.
- Cartografía de © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright), ODbL. [Overture Maps Foundation](https://docs.overturemaps.org/attribution/).
- Relieve de [Mapterhorn](https://mapterhorn.com/), cobertura de [ESA WorldCover](https://esa-worldcover.org/) y altura de vegetación de [Meta/WRI](https://www.wri.org/data/global-tree-canopy-height).
- Vista de la versión 0.15. Sagrada Família, modelo 131 de 3DMR de 15313804. Comprueba las condiciones de los modelos antes de redistribuirlos.

Este proyecto independiente no está afiliado a Mojang ni a Microsoft. El repositorio contiene código y documentación. Para publicar un mundo generado hay que revisar sus créditos y las condiciones de sus fuentes por separado.
