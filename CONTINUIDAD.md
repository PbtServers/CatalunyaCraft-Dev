# Estado y continuidad del proyecto

[Inicio](README.md) · [Prompt maestro](PROMPT-MAESTRO.md) · [Arquitectura y fuentes](docs/PROYECTO.md) · [Cómo contribuir](CONTRIBUTING.md)

## Qué conserva el repositorio

Esta edición reúne las herramientas activas que antes se repartían entre varios ZIP de desarrollo. Los scripts actuales se pueden consultar y probar directamente desde Git. La licencia MIT se conserva en LICENSE en la raíz del repositorio. Los archivos históricos de desarrollo, las copias del mundo y los experimentos de sesiones anteriores no forman parte del código activo.

| Componente | Ruta y finalidad |
|---|---|
| Entrada y supervisor | [catalunya.py](catalunya.py) controla preparación, generación, reintentos, progreso y cierre |
| Base histórica | [instalar.py](instalar.py), [lista de archivos](config/paquetes.json) e índice comprimido en config/indice15.json.gz |
| Arranque nuevo | [esterri.txt](config/esterri.txt) define el primer recuadro. El generador utiliza los parámetros comunes de catalunya.py |
| Cobertura | [plan.json](config/plan.json) con las coordenadas de las 32.681 regiones |
| Regiones y empalmes | [verificar.py](verificar.py) y [uniones.py](uniones.py) |
| Viajes | [Guía de comandos](datapacks/viajes/TELETRANSPORTES.md) y archivos mcfunction |
| Altura extendida | Arnis genera arnis_tall durante el arranque. Debe permanecer habilitado |
| Seguimiento | [Explorador local](docs/index.html) para consultar el plan, estado y cola |
| Publicación | [Herramienta](tools/publicar.py) y [manual](docs/PUBLICAR.md) |
| Referencia de 0.15 | [Geometría inicial](config/arnis_one_world.json) y [reconstructor histórico](tools/reconstruir_015.py) |

## Reconocer la partida

El entorno de trabajo predeterminado es `~/CatalunyaCraft`. Si los datos se guardaron en otra unidad, recupera el valor de `CC_HOME` antes de usar los comandos. La variable apunta a la carpeta principal, no a la subcarpeta avance. No se guarda al cerrar la terminal.

| Dato | Base 0.15-Q | Desde cero |
|---|---:|---:|
| Ruta bajo CC_HOME | avance/ | desde-cero/avance/ |
| Chunks iniciales | 962.801 | 4.096 |
| Regiones iniciales completas | 907 | 4 |
| Regiones iniciales parciales | 59 | 0 |
| Operaciones de región pendientes al iniciar | 31.774 | 32.677 |
| Archivos de terreno previos | A–Q | Ninguno |

El objetivo común es de 33.465.344 chunks. La rama 0.16-R no se incorpora en esta cola. Sus zonas pueden generarse de nuevo. Mantén cualquier avance R separado de la partida Q.

## Diagnóstico sin iniciar una generación

~~~bash
python3 catalunya.py plan
python3 catalunya.py estado
python3 catalunya.py avisos
~~~

Para la otra modalidad, añade `--desde-cero` al final de cada comando. Si no aparece el avance esperado, comprueba el disco montado, el directorio de trabajo y el modo elegido. No crees un estado de sustitución a mano.

- `estado.json` contiene el número de operaciones confirmadas, chunks, tamaño lógico y contador de mapas.
- `cola.json` conserva el orden original. Cada entrada contiene X y Z de la región, municipio aproximado y chunks que ya estaban presentes.
- `base.json` fija el origen y la elevación. En el arranque nuevo, `original.json` conserva las huellas de la primera zona.
- `registro/` almacena las operaciones confirmadas. `pendiente/` se usa para terminar de incorporar una operación interrumpida.
- `arnis.log` corresponde a la última invocación. `progreso.log` solo existe si se redirigió la salida. Los datos del jugador no se guardan en estos registros.

Para migrar, pausa con el código anterior, espera hasta que termine el proceso y respalda todo el directorio de datos. Extrae el código actualizado aparte. Usa la misma ruta CC_HOME y el mismo modo, consulta el estado y compara los contadores antes de continuar. Nunca apuntes dos supervisores a la misma partida.

## Pruebas y límites conocidos

Se comprobó la creación de Esterri con cuatro regiones completas y la continuación hacia Barcelona. Se ensayaron la reanudación y el ensamblaje con un conjunto reducido. El lector local de progreso se probó en dos tamaños de pantalla. El kit incluye pruebas de índices, aislamiento, recuperación y uniones simuladas.

En el ensayo de la zona inicial alineada se observó una diferencia de un bloque de agua en X 32, Z 0. Hay que comprobar visualmente si representa un cauce natural. El porcentaje de cobertura no mide la calidad visual. La validación completa de todos los sectores, la partida dentro del cliente y la publicación real en GitHub quedan pendientes.

## Próximas mejoras

1. Revisar los puntos de uniones registrados y las alturas de llegada de los TP.
2. Añadir destinos y vistas del mundo generado sin perder las referencias originales.
3. Evaluar la ampliación a Andorra, incluida una frontera funcional y la conexión con la Seu d’Urgell. El plan actual solo incluye una franja fronteriza.
