---
title: Cómo funciona
---

# Cómo funciona

## Qué se mide

En cada votación nominal del pleno, el voto de cada parlamentario se compara con la orientación del gobierno. El porcentaje de alineamiento es la proporción de votos iguales a la orientación, entre los votos en que la comparación es posible.

Los resultados son **asociaciones estadísticas**. Votar con el gobierno no indica, por sí solo, ninguna irregularidad: los partidos de la base votan con el gobierno por afinidad programática, y lo contrario vale para la oposición.

## Cómo se clasifica cada voto

| Etiqueta | Cuándo | ¿Entra en el %? |
| --- | --- | --- |
| siguió | voto igual a la orientación (obstruir cuando el gobierno orienta No cuenta como seguir) | sí |
| contrarió | voto Sí o No contrario a la orientación | sí |
| voto libre | el gobierno liberó a su bancada | no |
| sin orientación | sin orientación registrada y sin voto del líder para inferirla | no |
| se abstuvo | abstención | no |
| presidió | presidía la sesión y no votó | no |
| voto secreto | Senado: votación secreta, sin el sentido del voto | no |
| ausente o con licencia | Senado: códigos de ausencia, licencia o misión | no |

## Orientación del gobierno

- **Cámara:** orientación registrada por la bancada del gobierno (escrita "GOV." hasta 2022 y "Governo" desde 2023). Sin ella, se usa el voto del Líder del Gobierno en la Cámara, marcado como inferido; en esos casos el voto del propio líder no cuenta.
- **Senado:** orientación registrada por el liderazgo del gobierno.

## Cuidados

- Los parlamentarios con pocos votos comparables (menos de 50 en la Cámara, 20 en el Senado) no aparecen en las listas.
- El alineamiento se calcula siempre por legislatura o por gobierno, nunca sumando gobiernos distintos.
- Partido mostrado: el más reciente del parlamentario en el período.

## Por qué aparecen más de 513 diputados (y más de 81 senadores)

La Cámara tiene 513 escaños y el Senado, 81. A lo largo de un mandato, sin embargo, pasa más gente por ellos: cuando el titular se aparta para ser ministro o secretario, pide licencia, renuncia o muere, el suplente asume y pasa a votar. Por eso la lista de un período tiene más personas que escaños. En las páginas de la Cámara y del Senado, el filtro "En ejercicio hoy" muestra solo a quienes ocupan los escaños ahora.

## Enmiendas y votos

**De dónde vienen los pagos.** Del archivo de enmiendas parlamentarias del Portal de la Transparencia (CGU, la contraloría federal), con el valor efectivamente recibido cada mes por cada beneficiario, desde 2019.

**Cómo el pago llega al parlamentario.** La fuente trae el nombre del autor de cada enmienda individual, no un número de registro. Vinculamos el nombre al registro de la Cámara y del Senado por etapas: nombre idéntico; todas las palabras del nombre contenidas en el nombre del parlamentario; lo mismo sin sufijos como Filho y Júnior; y escritura casi igual. Títulos como "Dr." y "Pastor" se consideran de las dos formas. Si sirve más de una persona, el autor queda fuera: preferimos perder una parte del dinero a atribuirla a la persona equivocada. Los casos revisados a mano quedan en `seeds/autores_emendas.csv`, con el motivo. Quien fue diputado y después senador tiene cada pago atribuido a la Cámara en que estaba ese mes.

**Dónde se aplicó el dinero.** Parte de los pagos va a quien opera o ejecuta la enmienda: la Caixa o el Banco do Brasil, que operan convenios y contratos de transferencia, organismos federales o empresas que vendieron un producto o servicio (identificadas por su naturaleza jurídica). La dirección de quien recibió no es donde se aplicó el dinero. Sin convenio ni lugar en la enmienda, el pago aparece como "lugar no informado". En esos casos usamos el lugar del convenio de la enmienda (dividiendo el valor en proporción a cada convenio, cuando hay más de uno) o, sin convenio, el lugar indicado en la propia enmienda. La suma no cambia; solo el lugar.

**Por habitante.** El valor por estado se divide por la población estimada por el IBGE (tabla 6579 del SIDRA, último año disponible).

**Páginas de municipio.** Cada municipio que recibió enmiendas tiene una página con el total pagado desde 2019 (todos los tipos de enmienda), el valor por habitante, su posición en el estado por habitante y la lista de quienes enviaron enmiendas individuales. El nombre del municipio en el Portal se vincula al registro del IBGE por el nombre sin acentos ni puntuación, dentro del mismo estado; los nombres antiguos o con otra grafía quedan en `seeds/municipios_nomes.csv`. Los pagos al gobierno del estado o a organismos estatales no entran en la cuenta de ninguna ciudad, porque su dirección es la capital, pero el dinero puede aplicarse en cualquier lugar del estado (en el Distrito Federal, estado y ciudad son lo mismo). Las fundaciones, asociaciones y otras entidades privadas también pueden tener sede lejos de donde ejecutan el proyecto: cuando la enmienda indica otro estado, el pago va a ese estado; cuando la enmienda es nacional o para varios lugares y el parlamentario es de otro estado, el pago queda sin lugar definido y no cuenta para la ciudad de la sede. Los ayuntamientos y fondos municipales cuentan siempre donde están (por ejemplo, los municipios de Goiás vecinos del Distrito Federal). El valor por habitante usa la población más reciente para todo el período. Estas páginas están en portugués.

**El modelo.** Cada voto de diputado en que el gobierno orientó es una fila: siguió (1) o no (0). El modelo compara a cada diputado consigo mismo (efecto fijo del diputado) y cada votación consigo misma (efecto fijo de la votación), y pregunta si, en el mes siguiente a un pago, el voto con el gobierno se vuelve más frecuente. Medimos el pago de dos formas: si hubo alguno (sí o no) y cuánto fue (por R$ 1 millón). El error estándar se agrupa por diputado.

**La prueba de control.** El mismo modelo incluye el pago del mes *siguiente* a la votación. Si también aparece ligado al voto, el patrón puede tener otra explicación: tendencias propias de cada diputado o partido, o que el gobierno pague después de las votaciones. Por eso el control es una alerta, no una prueba en ningún sentido. También mostramos un "estudio de evento", con los pagos desde 3 meses antes hasta 3 meses después de cada votación.

**Pruebas de robustez.** Para no depender de una sola elección, el cálculo se rehace en seis versiones: error agrupado por diputado y por mes; cada diputado comparado consigo mismo dentro de cada año; diputados comparados solo con colegas del mismo partido en la misma votación; valores en escala logarítmica; sin el primer año de cada legislatura (cuando quien acaba de llegar casi no recibe, porque las enmiendas de ese año las presentó la legislatura anterior); y con los meses de valor extremo limitados al percentil 99. El sitio dice en cuántas versiones se mantiene el resultado.

**Muchos números, una frase.** Son dos gobiernos, dos medidas y tres meses, y con tantos números alguno puede parecer "claro" por casualidad. La frase principal usa la medida en R$ millones y el mes anterior. Para ser transparentes: en la primera versión del sitio la frase usaba la medida sí o no, y pasamos a la de R$ millones después de ver los primeros resultados, porque considera el tamaño del pago. Por eso las dos medidas, el control y las versiones alternativas aparecen completas en la página de enmiendas.

**Cuota de cada Cámara.** Dentro de cada Cámara la cuota individual es igual para todos. Desde 2023 (Enmienda Constitucional 126/2022), el 1,55% de los ingresos corrientes netos va a los 513 diputados y el 0,45% a los 81 senadores, así que la cuota de un senador es mayor.

**Límites.** Es una asociación estadística, no prueba de intercambio de votos ni de conducta individual. Las enmiendas individuales son obligatorias desde 2015; el gobierno tiene influencia sobre el ritmo de los pagos, pero el momento también depende de reglas del presupuesto, del tipo de enmienda y de quién recibe. Las enmiendas de bancada, de comisión y de relator entran en los totales por estado, pero no en el cruce con los votos, porque la fuente no dice qué parlamentario indicó cada valor.

## Fondo electoral y elecciones

**De dónde vienen los datos.** Del Tribunal Superior Electoral (TSE), datos abiertos: la lista de candidatos a diputado federal, los votos de cada uno por municipio y la rendición de cuentas de las campañas, en las elecciones de 2018, 2022 y 2026. El fondo electoral es el Fondo Especial de Financiamiento de Campaña (FEFC): sumamos todos los ingresos de cada candidato que el TSE registra como provenientes de ese fondo, incluso los transferidos por otros candidatos.

**Quién buscó la reelección.** Quien ejerció el mandato en la legislatura que terminaba (titular o suplente) y se presentó de nuevo a diputado federal. La Cámara no publica el CPF en el registro de los diputados, así que el vínculo con la candidatura es por el nombre civil en el mismo estado y, si no alcanza, por el nombre de urna; si más de una persona coincide, queda sin vínculo. Quien fue a otro cargo (senador, gobernador) no entra.

**Enmiendas del mandato.** Las enmiendas individuales pagadas a cada diputado desde el inicio de la legislatura (febrero) hasta el mes anterior a la elección. Para 2018, los pagos del Portal empiezan prácticamente en 2016 (en 2015 hay solo R$ 20 millones vinculados a parlamentarios), así que el primer año del mandato queda fuera. Sumar enmiendas y fondo electoral muestra los recursos con que contó cada uno, pero son dineros diferentes: la enmienda va al municipio o a la entidad, no al diputado.

**Los modelos.** Para la probabilidad de ser elegido: un modelo de probabilidad lineal en que cada candidato es una fila (elegido o no), con efectos fijos de estado y de partido en cada elección y error estándar agrupado por partido. Entre quienes buscaron la reelección, las variables son las enmiendas pagadas en el mandato y el fondo electoral, en millones de reales. Como los suplentes pasan menos tiempo en el cargo, reciben menos enmiendas y se reeligen menos, rehacemos la cuenta solo con los titulares elegidos en la elección anterior.

**Dónde están los votos.** Para cada diputado que buscó la reelección, miramos todos los municipios de su estado: cuántos votos tuvo en cada uno y cuánto envió en enmiendas allí. El modelo compara municipios del mismo diputado y el mismo municipio entre diputados (efectos fijos de diputado y de municipio). El Distrito Federal queda fuera de esta parte, porque es un solo municipio.

**Límites.** Todo es asociación, no causa. Quien tiene más chance de ganar también tiende a recibir más fondo del partido; y el diputado envía enmiendas adonde ya tiene electores. Los números muestran patrones; no prueban que el dinero compre votos ni evalúan la conducta de nadie.

## Fuentes y licencia

- [Datos abiertos de la Cámara de Diputados](https://dadosabertos.camara.leg.br)
- [Datos abiertos del Senado Federal](https://www12.senado.leg.br/dados-abertos)
- [Portal de la Transparencia (CGU)](https://portaldatransparencia.gov.br) e [IBGE](https://sidra.ibge.gov.br)
- Datos derivados: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es). Código: MIT.

Los resúmenes de los proyectos, los temas y los nombres vienen de las fuentes oficiales en portugués.

¿Encontró un error? Escriba a contato@projetocongresso.com.br. Los pedidos de corrección siguen el mismo canal para todos.
