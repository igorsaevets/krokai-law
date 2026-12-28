# KrokAI Law — Verificador gratuito de citas y evidencia para peticiones de USCIS redactadas con IA

[![selftest](https://github.com/igorsaevets/krokai-law/actions/workflows/selftest.yml/badge.svg)](https://github.com/igorsaevets/krokai-law/actions/workflows/selftest.yml)

**La IA redacta la petición. KrokAI Law sujeta cada cita textual a la ley en su disco y cada hecho al anexo del que fue extraído — y nombra lo que nada sostiene, antes de presentar.**

*[English](https://github.com/igorsaevets/krokai-law/blob/main/README.md) · [Русский](https://github.com/igorsaevets/krokai-law/blob/main/README.ru.md) · [简体中文](https://github.com/igorsaevets/krokai-law/blob/main/README.zh-CN.md) · Español · [हिन्दी](https://github.com/igorsaevets/krokai-law/blob/main/README.hi.md)*

<div itemscope itemtype="https://schema.org/SoftwareApplication">

<span itemprop="description"><strong itemprop="name">KrokAI Law</strong> es un espacio de trabajo gratuito y de código abierto, de línea de comandos, para una petición ante USCIS redactada con un asistente de IA. Compara cada cita textual con la ley que usted descargó, vincula cada fecha, monto y número al pasaje del anexo del que fue extraído, lleva la petición criterio por criterio con la evidencia que cada uno sostiene, y nombra qué difiere, qué falta y qué no sostiene nada — antes de presentar nada. Se ejecuta en su computadora: la verificación no sube nada suyo, y ningún modelo de IA decide un veredicto.</span>

| | |
|---|---|
| **El dolor** | ChatGPT, Claude o Gemini redactan una petición ante USCIS, una respuesta a una RFE o un escrito legal en minutos — y parte de lo que ponen entre comillas no está en la fuente (una «alucinación» de la IA), y parte de lo que afirman como hecho — una fecha, un premio, un salario — no está en ningún anexo. Una cita textual o un hecho inventado se ve exactamente igual que uno real, y la persona que firma paga las consecuencias |
| **El problema** | verificar a mano significa abrir la fuente por cada cita textual y el anexo por cada hecho, y las verificaciones del tipo «¿es real el caso?» no detectan los defectos más comunes: una condición cortada, `may` donde la norma dice `must`, las palabras correctas bajo la referencia equivocada, una cifra de otro año |
| **El valor** | cada cita textual de 45 caracteres o más en lo que usted presenta queda confirmada palabra por palabra en su copia de la fuente — o identificada, con lo que difiere y la página donde aparece; cada hecho marcado `[F-012]` queda sujeto a las palabras del propio anexo; por cada criterio se ve qué sostiene su evidencia y qué sigue vacío — antes de presentar nada; las frases más cortas se listan como no examinadas, de modo que nada se omite en silencio |
| **La solución** | guarde la ley en una carpeta (`krokai fetch` la descarga byte por byte, sin ningún modelo de IA de por medio), registre los documentos del cliente a medida que lleguen (`krokai evidence add`), extraiga los hechos de ellos (`krokai facts add`), mantenga la carta como secciones por criterio (`krokai petition init`) y ejecute `krokai check` — `krokai next` dice qué queda |
| **El precio** | gratuito, <a itemprop="license" href="https://github.com/igorsaevets/krokai-law/blob/main/LICENSE">licencia MIT</a>, sin cuenta, sin clave de API |

</div>

**«¿IA sin alucinaciones?»** Ningún asistente puede prometerlo. Proveedores de investigación legal describieron sus métodos como capaces de «eliminar» o «evitar» las alucinaciones, o garantizaron citas jurídicas «libres de alucinaciones»; un estudio de esas herramientas de investigación, evaluadas a principios de 2024 sobre preguntas de investigación jurídica y titulado *Hallucination-Free?*, encontró que las herramientas de LexisNexis y Thomson Reuters "each hallucinate between 17% and 33% of the time" (es decir: cada una alucina entre el 17% y el 33% de las veces) ([Magesh et al.](https://arxiv.org/abs/2405.20362)). Esa es una tasa de error de respuestas de investigación, no de citas textuales en borradores — y muestra lo que vale esa promesa. Lo que sí puede tener es una presentación en la que cada cita textual y cada hecho fueron comparados con su fuente, o identificados como no comparados, antes de salir. Para eso existe esta herramienta.

## Caso de uso: una petición EB-2 NIW redactada con IA

Un autopeticionario (self-petitioner) encarga a un asistente de IA que redacte la carta de petición. Antes de presentarla, guarda las dos fuentes en las que la carta se apoya — 8 CFR 204.5 de eCFR y *Matter of Dhanasar*, 26 I&N Dec. 884 (AAO 2016), de EOIR — y ejecuta un solo comando. Una ejecución real con una carta de demostración de cuatro citas textuales, escrita para mostrar cada veredicto (sus citas textuales erróneas son texto de demostración deliberado, no una muestra de borradores reales; salida abreviada):

```text
$ krokai check
corpus: 2 files, 0.1 MB of text

verdict                   A filed B guides C research  D tool
!! truncated condition          1       0       0       0
!! operator                     1       0       0       0
!  not found                    1       0       0       0
OK verified                     1       0       0       0

🔴 needs a human in tiers A+B: 3
```

Las columnas son niveles (tiers), ordenados por lo que cuesta una cita textual errónea: A — lo que usted presenta y en lo que se apoya, B — guías y listas de verificación, C — investigación y revisiones externas, D — la salida de la propia herramienta y las respuestas de los revisores. `REPORT.md` indica qué difiere en cada cita textual señalada:

| el borrador dice | la verificación dice |
|---|---|
| "The director may exempt the requirement of a job offer, and thus of a labor certification, for aliens of exceptional ability in the sciences, arts, or business." 8 CFR 204.5(k)(4)(ii) | **truncated condition** — la fuente continúa: «if exemption would be in the national interest…» |
| "the petition may be accompanied by at least three of the following:" 8 CFR 204.5(k)(3)(ii), la evidencia de habilidad excepcional | **operator** — `may`, `must` |
| "an endeavor in a STEM field is presumed to have national importance for the purposes of the waiver." *Matter of Dhanasar* | **not found** — la fuente citada SÍ está en disco y estas palabras no están en ella |

La cuarta cita textual, el primer requisito de *Dhanasar*, está en la decisión palabra por palabra. Tres hallazgos que revisar antes de presentar: la herramienta indica qué difiere, y si la petición se sostiene es para que usted o su abogado lo juzguen. `krokai close`, la verificación de cierre de ronda, dice ALL CLEAR solo cuando un `check` ha leído cada documento presentado tal como está ahora, y esa línea dice qué cubrió: las citas de los documentos presentados, nunca el argumento ni el paquete.

**No es un abogado y no da consejos.** `verified` significa que las palabras están en su copia de la fuente — no que la norma siga vigente ([lo que `verified` no significa](#los-veredictos-en-palabras-simples)).

## Qué hace hoy

La obra en el orden en que ocurre con un cliente — `krokai next` lista cada paso para su asunto, con quién lo hace. Parte de ella está en `main` por delante del último lanzamiento en PyPI: el [CHANGELOG](https://github.com/igorsaevets/krokai-law/blob/main/CHANGELOG.md) nombra lo que aún no se ha lanzado.

- **La ley en la que se apoya.** `fetch`, `fetch-precedent` y `fetch-aao` descargan un reglamento, un capítulo del Policy Manual, un precedente o una decisión de la AAO byte por byte, sin ningún modelo de IA de por medio (un precedente se conserva solo si la parte, el tema y el tribunal que usted indica aparecen en su texto; una decisión de la AAO solo si su propia primera página prueba su id); `aao find` apunta a decisiones de la AAO que discuten un criterio; `dates` dice cuán vieja es cada copia; `library --refresh` y las opciones activables `check --ecfr` y `check --pm-history` nombran lo que el editor ha cambiado desde su copia; `research` registra cada búsqueda de ley.
- **Cada cita textual.** Las palabras de cada cita textual de 45 caracteres o más, contra las copias en su disco — después de deshacer lo que los PDF y las páginas web le hacen al texto (ligaduras, guiones blandos, división silábica de fin de línea, comillas tipográficas) — y lo que viene justo después de ellas (`but`, `unless`, `if`, `provided that`); las frases más cortas se listan en `REPORT.md` como no examinadas. El veredicto indica qué difiere, la página que imprime la fuente y un pincite que apunta a otra parte; en una decisión de I&N Dec., la opinión, solo el sumario editorial o un voto disidente. Referencias de I&N Dec. se leen contra las propias listas de EOIR, sin conexión a internet; referencias de repertorios federales a través de CourtListener, opción activable, enviando solo los números de la referencia.
- **Los documentos del cliente.** `evidence add` registra cada archivo a medida que llega — su sha256, quién lo entregó, el día recibido — y nombra un original que cambió o desapareció; `evidence derive` registra una traducción con su certificado; `evidence text` lista las páginas-imagen, una capa de OCR que se lee con letras similares y los documentos sin traducción registrada; `capture` guarda una página web con la dirección y la hora en que se leyó; `labels` estampa etiquetas de anexos en copias, probando que cada página no cambió; `check-exhibits` y `petition index` mantienen en acuerdo la lista de anexos, las citas y los archivos.
- **Cada hecho.** `facts add` extrae una fecha, un monto o un número de su anexo, y `check` sujeta cada oración que cita `[F-012]` a ese extracto; `facts import` toma la tabla de un extractor externo (una hoja, la tabla de un modelo de chat) y guarda en el banco solo las filas que localizó en el propio anexo. Una comparación de salarios pone la paga de la persona y el valor de referencia salarial lado a lado — código de ocupación, período, lugar, moneda, estadística — y nunca dice si pueden compararse.
- **La petición, criterio por criterio.** `petition init <categoría>` mantiene la carta como una sección por criterio — EB-1A, EB-2 NIW, EB-1B, O-1A, O-1B. Cada criterio de EB-1A, O-1A y EB-2 NIW (con la base de EB-2 y el primer requisito de *Matter of Dhanasar*) tiene ranuras de evidencia — un premio y quien lo otorgó, un artículo y su publicación, una membresía y las reglas bajo las cuales se admitió — que dicen qué sostiene un extracto y qué está vacío; `petition status` y `petition map` lo muestran: solo presencia, nunca un veredicto ni un recuento hacia el umbral. `agents --petition <categoría> --criterion <id>` imprime el protocolo de investigación para un criterio.
- **El cliente.** `questionnaire make` escribe el cuestionario del cliente y `requests make` la lista de solicitud de documentos, ambos a partir de la categoría; `card` pone los datos del cliente (nombres, fechas de nacimiento, pasaporte, empleadores) lado a lado donde quiera que aparezcan — las respuestas, los anexos, una I-140 o I-765 ya rellenada; `letters` mantiene el registro de cartas de apoyo: quién firmó, cómo conoce al cliente, el CV, cada uno extraído de la propia carta; `check` nombra cartas de distintos firmantes que comparten largas secuencias de las mismas palabras.
- **Una decisión antes de presentar.** `check --filing` convierte el código de salida en una decisión: una cita textual de evidencia pasa solo cuando su propio anexo sostiene las palabras, un anexo eliminado nunca pasa, y lo no verificado nunca es un pase; `close --filing` se apoya en ella. `decide` registra lo que una persona decidió (los criterios que la carta argumenta, los pasajes señalados leídos); `SIGNER.md` es una página para quien firma — qué se comparó y qué una persona aún debe leer. Un marcador de posición de plantilla sin rellenar queda señalado, y `close` lo rechaza.
- **Su argumento contra su propio banco de citas.** `coverage` señala un borrador que se apoya en una norma que su banco de citas marca en contra de usted; `appendix` reconstruye el apéndice legal con una verificación fresca de cada entrada.
- **Lo que sale de su computadora.** `gate` detiene credenciales e identificadores personales antes de que cualquier cosa se envíe a una IA externa — leyendo un archivo Word, un PDF y cada parte de un paquete, incluyendo comentarios y eliminaciones con seguimiento de cambios.
- **Una segunda opinión.** `review` consulta a varios modelos y verifica *sus* citas textuales de la misma manera; `check --judge` (opción activable) permite que un modelo reordene la lista de lectura, nunca un veredicto.
- **Automatización.** Los hooks ejecutan la verificación cuando su asistente escribe una cita textual; `krokai upgrade` actualiza una instalación por pip, pipx, uv tool o git.

## Próximamente (aún no está en la herramienta)

Planificado, aproximadamente en este orden, y la herramienta avanza más rápido que esta página — las [versiones publicadas](https://github.com/igorsaevets/krokai-law/releases) indican qué se ha entregado:

- **El resto de los criterios de I-140** — el segundo y tercer requisitos de *Matter of Dhanasar* para EB-2 NIW (la posición de la persona para adelantar el emprendimiento; el balance a favor de la exención), luego los seis criterios de EB-1B y los de O-1B, cada uno con sus ranuras de evidencia y protocolo de investigación.
- **El día de presentación** — la edición de cada formulario, la tarifa y su forma de pago, las firmas, leídas el día mismo y nunca almacenadas; una instantánea de lo presentado (la carta, los anexos, la ley y el registro de verificación, con hash una sola vez).
- **Después de presentar** — una RFE o NOID recibida leída dentro de sus solicitudes, su plazo y las autoridades que cita, y la respuesta mapeada solicitud por solicitud; tras una decisión, un espacio de trabajo de apelación o moción construido a partir de los fundamentos de la denegación.
- **El caso de demostración en este repositorio** — la carta y las dos fuentes públicas de arriba — para que pueda ejecutar el ejemplo usted mismo.
- **Un servidor MCP**, para que un asistente de IA pueda invocar la verificación directamente en lugar de hacerlo a través de una terminal.
- **Una verificación de una sola cita textual en el navegador** sin instalar nada, y un instalador para personas que nunca abren una terminal.

## Comience en un minuto

```bash
pip install "krokai[all]"     # PDF, DOCX y descarga web; un simple `pip install krokai` no incluye ninguno
cd /path/to/your/matter
krokai init .
krokai check
```

**No necesita saber programar** — un solo comando en una terminal, o un asistente de IA que pueda ejecutar comandos en su computadora (Claude Code, Codex CLI y similares): envíele el enlace de este repositorio y diga *«instala esto para mí, incluyendo los hooks»* — [INSTALL-FOR-AI.md](https://github.com/igorsaevets/krokai-law/blob/main/INSTALL-FOR-AI.md) está escrito para el asistente, y verifica su propio trabajo al final. Un chat en un navegador no puede instalarlo. Sin cuenta, sin clave de API. Cinco métodos de instalación, incluyendo copia simple de archivos para un portátil de trabajo con restricciones: [INSTALL.md](https://github.com/igorsaevets/krokai-law/blob/main/INSTALL.md). Actualización y la única solicitud que la herramienta hace por sí sola: [más abajo](#actualización-y-qué-pasa-por-la-red).

## Para quién es

- **Personas que redactan peticiones de USCIS** — EB-2 NIW, EB-1A, O-1, I-140, ajuste de estatus I-485, respuestas a RFE — por cuenta propia o en un despacho pequeño, con un asistente de IA.
- **Abogados de inmigración y paralegales** que firman lo que un asistente redactó. Los paquetes de referencias incorporados cubren la INA, el CFR, el U.S. Code, el Federal Register, las políticas de USCIS, el FAM y los precedentes de la BIA.
- **Cualquier persona que presente texto legal con citas textuales** — también se incluye un paquete tributario, y agregar su propia rama del derecho es un archivo JSON, no un cambio de código.

## En qué se diferencia de un verificador de referencias

La mayoría de los verificadores de referencias responden «¿existe este caso?» Algunos comerciales también comparan las citas textuales de un escrito con el caso citado en sus propias bases de datos (vea [herramientas que ya existen](#herramientas-que-ya-existen-y-en-qué-se-diferencia-esta)). KrokAI Law:

- **verifica las palabras**, no solo la referencia — y lo que viene justo después (`but`, `unless`, `except`), porque una cita textual que se detiene una cláusula antes enuncia una norma diferente;
- **verifica la ley en la que se apoya una petición** — regulaciones, el Policy Manual, decisiones de la AAO y de la BIA, el FAM — en las copias exactas de las que usted depende, con la página donde aparece cada palabra;
- **mantiene el texto de su cliente en su computadora**: la verificación se ejecuta localmente, y un control de salida (`gate`) detiene credenciales e identificadores personales antes de que cualquier cosa se envíe a una IA externa;
- **es determinista**: un veredicto es una comparación de texto, nunca la opinión de un modelo — el mismo borrador produce la misma respuesta;
- **es gratuito y de código abierto** (MIT), sin cuenta y sin clave de API.

## Preguntas frecuentes

### ¿Existe una IA sin alucinaciones para escritos legales?

No una en la que pueda confiar a ciegas: herramientas de investigación legal publicitadas como «libres de alucinaciones» fueron medidas alucinando entre el 17% y el 33% de las veces sobre preguntas de investigación jurídica, a principios de 2024 (el estudio citado al inicio de esta página). Lo que funciona es una verificación después del modelo en vez de una promesa dentro de él: conserve las fuentes, ejecute `krokai check`, y presente una cita textual solo cuando la verificación la confirme o una persona haya leído la fuente.

### ¿Cómo verifico si ChatGPT o Claude inventó una cita textual en mi borrador legal?

Coloque las fuentes en las que se apoya el borrador en una carpeta — `krokai fetch` y `krokai fetch-precedent` las descargan del editor oficial — y ejecute `krokai check`. Una cita textual cuyas palabras no están en ninguna de sus fuentes regresa como `not found`; una que fue alterada o cortada es señalada por lo que le ocurrió (`operator`, `truncated condition` y los demás mencionados arriba). Funciona igual sin importar quién redactó el borrador, un modelo o una persona.

### ¿Existe un verificador gratuito de citas textuales para documentos legales?

Este: gratuito y de código abierto (MIT), sin cuenta, sin clave de API, y se ejecuta en su computadora. Verifica las palabras citadas contra las fuentes que usted conserva. Determinar si un caso existe y sigue vigente es tarea de un citator (KeyCite de Westlaw, Shepard's de Lexis).

### ¿Detecta referencias falsas a casos judiciales?

Sí, de tres maneras. Sin conexión a internet, `check` lee cada referencia «I&N Dec.» contra la propia lista de EOIR de decisiones publicadas y señala un tribunal, año o nombre incorrecto. Con la opción activable `check --courtlistener`, consulta la búsqueda gratuita de referencias de CourtListener sobre cada referencia de repertorio de jurisprudencia federal (`U.S.`, `S. Ct.`, `F.` a `F.4th`, `F. Supp.`, `F. App'x` ...): una referencia que no corresponde a ninguna decisión — la falla detrás de muchas órdenes de sanciones de 2026 por escritos asistidos con IA — o una que lleva el nombre de otra decisión produce una línea roja, y solo los números de la referencia salen de su máquina, nunca las palabras del borrador (un token gratuito de CourtListener; `krokai keys --how`). Y `krokai fetch-precedent` conserva una decisión descargada solo si la parte, el tema y el tribunal que usted indica aparecen en su texto, de modo que un caso que no existe no puede ser descargado a sus fuentes, y una cita textual atribuida a él regresa como `not found` — a menos que las palabras sean reales y provengan de otra decisión que usted tiene (el [ejemplo de más abajo](#ejemplo-la-cita-textual-que-sancionó-el-noveno-circuito) es ese caso).

### Redacto mi petición EB-2 NIW o EB-1A con ChatGPT o Claude. ¿Qué verifica esto?

Cada cita textual de 45 caracteres o más del borrador — del USCIS Policy Manual, 8 C.F.R., la INA, decisiones de la AAO y de la BIA — contra la copia de esa fuente en su disco, con la página donde aparece cada palabra; las frases más cortas se listan como no examinadas. Cada fecha, monto y número que una oración marca `[F-012]`, contra el pasaje del anexo del que fue extraído. Y, criterio por criterio, qué ranuras de evidencia sostiene un extracto y cuáles siguen vacías. No juzga los méritos de la petición ni si la evidencia cumple los criterios.

### ¿Sale mi borrador de mi computadora?

No. La verificación se ejecuta localmente. Solo los comandos opcionales de segunda opinión (`krokai review`, `krokai check --judge`) envían texto, a los modelos que usted elija, y un control de salida detiene credenciales e identificadores personales primero. La opción activable `check --courtlistener` envía solo los números de la referencia — nunca las palabras del borrador — y la opción activable `library --refresh` descarga la ley desde sus editores oficiales y no envía nada suyo. Por sí sola, la herramienta hace una sola solicitud: una verificación de versión una vez al día que no envía nada sobre usted ni sobre sus archivos ([detalles](#actualización-y-qué-pasa-por-la-red); `KROKAI_UPDATE_CHECK=0` la desactiva).

### ¿En qué se diferencia de Westlaw Quick Check o BriefCatch RealityCheck?

Ambos son servicios de pago que verifican un escrito contra sus propias bases de datos: Quick Check de Westlaw comparaba las citas textuales de casos de un escrito subido con el texto del caso en Westlaw (según lo describía su página en noviembre de 2026), BriefCatch verifica casos citados y leyes federales (federal statutes) y señala las citas textuales que no coinciden con la fuente. KrokAI Law es gratuito, se ejecuta en su computadora y verifica las copias que usted conserva — el Policy Manual, regulaciones y decisiones de agencias, además de opiniones judiciales. Más en [herramientas que ya existen](#herramientas-que-ya-existen-y-en-qué-se-diferencia-esta).

---

## El problema: citas textuales inventadas en escritos legales

**Las citas textuales inventadas se ven exactamente igual que las reales.** Se le pidió a un modelo que abriera una regulación federal y la citara textualmente. Abrió la página correcta, adjuntó un enlace correcto y funcional — e inventó el texto de la norma, palabra por palabra, entre comillas. En la auditoría del autor, cada verificación de «¿la IA verificó sus fuentes?» calificó esa respuesta como correcta, porque esas verificaciones miran si una página fue *consultada*, no si las *palabras* están en ella.

> **Una referencia con un enlace funcional no prueba que la cita textual sea real.**
> Solo la comparación de las palabras con el documento lo prueba.

**Los tribunales ahora lidian con esto cada semana.** Una base de datos pública de decisiones judiciales sobre escritos con alucinaciones de IA contó **2,417** de ellos al 9 de diciembre de 2026, 1,608 en Estados Unidos; en toda la base de datos, 631 involucran citas textuales falsas, y en 981 el escritor era un abogado ([AI Hallucination Cases](https://www.damiencharlotin.com/hallucinations/)).

**La persona que firma paga — también en inmigración.** En junio de 2026, el Noveno Circuito multó a dos abogados en una apelación de inmigración con $2,500 cada uno y los suspendió del ejercicio ante él por seis meses, por escritos con "multiple nonexistent cases, misattributed quotations, and gross misrepresentations of real cases" (es decir: múltiples casos inexistentes, citas textuales erróneamente atribuidas y graves distorsiones de casos reales) — y escribió que la disciplina "is owed to this repeated failure of candor" (es decir: se debe a esta reiterada falta de franqueza) sobre la IA detrás de ellos ([Lnu v. Blanche, No. 24-4790](https://cdn.ca9.uscourts.gov/datastore/opinions/2026/06/03/24-4790.pdf)). En un precedente decidido el 1 de octubre de 2026, la Junta de Apelaciones de Inmigración (BIA) suspendió a uno de ellos del ejercicio ante la Junta, los Tribunales de Inmigración **y el Departamento de Seguridad Nacional**, del cual USCIS forma parte, por seis meses, con efectividad a partir del 13 de junio de 2026 ([Matter of Sethi, 30 I&N Dec. 112 (BIA 2026)](https://www.justice.gov/eoir/media/1463921/dl)).

**«¿Es real el caso?» no es suficiente.** La misma orden: un abogado competente "must do more than prompt generative AI, check that the citations provided by the AI are real and the subject matter roughly on point, and call it a day." (es decir: debe hacer más que darle indicaciones a una IA generativa, verificar que las referencias sean reales y el tema aproximadamente relevante, y darlo por terminado). Una de las citas textuales sancionadas era una oración real — de un caso diferente. Las herramientas de investigación de pago tampoco son inmunes: un estudio de las herramientas de investigación con IA de LexisNexis y Thomson Reuters, sobre preguntas de investigación jurídica a principios de 2024, encontró que "each hallucinate between 17% and 33% of the time" (es decir: cada una alucina entre el 17% y el 33% de las veces) ([Magesh et al.](https://arxiv.org/abs/2405.20362), *Journal of Empirical Legal Studies*, 2025).

**Y no es solo la máquina.** En la auditoría del autor de trabajo ya publicado, aproximadamente la mitad de los errores que esta herramienta fue construida para detectar resultaron ser humanos: una decisión citada bajo la nota al pie de una decisión diferente; una cláusula omitida del medio de una cita textual; diez citas textuales marcadas como «verificadas» que se detenían una coma antes de las palabras que las limitaban (`..., but do not include instances where...`). Una persona cansada a las once de la noche comete estos errores, y ni un corrector ortográfico ni una relectura los detecta.

## Ejemplo: la cita textual que sancionó el Noveno Circuito

La orden cita una oración que el escrito atribuyó a *Kamalthas v. INS*, 251 F.3d 1279, 1284 (9th Cir. 2001) — "An adverse credibility determination is not necessarily a death knell to CAT protection." (es decir: una determinación adversa de credibilidad no es necesariamente fatal para la protección CAT) — y concluye: "This quotation does not appear in Kamalthas." (es decir: esta cita textual no aparece en Kamalthas). Con esa opinión en la carpeta de fuentes (descargada con `krokai fetch-precedent`), basta un comando (salida abreviada):

```text
$ krokai quote "An adverse credibility determination is not necessarily a death knell to CAT protection."
corpus: 2 files, 0.0 MB of text

NOT FOUND
  absent from the corpus, AND the cited source is one you have - so this is the shape a fabrication makes

🔴 NOT FOUND is not the same as INVENTED. Rule these out in order - only what
   survives all of them is a defect in the quotation:
     1. the source was never downloaded - ...
     ...
     6. the quotation was rewritten in OUR file - ...
```

Una oración que la opinión sí contiene:

```text
$ krokai quote "the BIA has plainly overrelied on its prior adverse credibility finding against Kamalthas and failed to consider evidence of the relevant country conditions in the record"
corpus: 2 files, 0.0 MB of text

VERIFIED
  word for word in a file in your sources folder - which is not the same as 'in force today'
  found in: law\251.F3d.1279.99-71081.html
```

`krokai check` hace lo mismo para cada cita textual en cada borrador a la vez y escribe `REPORT.md` (qué corregir, y en qué difiere) y `READING-LIST.md` (cada cita textual presentada junto al pasaje de su fuente). La oración sancionada es en sí misma real: *Shrestha v. Holder* (9th Cir. 2010) la escribió sobre Kamalthas, y el tribunal sostuvo que "It makes no difference that the quotation does in fact appear in another case" (es decir: no importa que la cita textual sí aparezca en otro caso). Si *Shrestha* también está en su carpeta (la opinión en hoja suelta (slip opinion) del tribunal, `08-74751.pdf`), `check` califica la oración como `found elsewhere`: «found verbatim in «08-74751.pdf», but the address printed beside it (kamalthas v. ins) points at 251.F3d.1279.99-71081.html - and the string is NOT there».

---

## Qué hace en la práctica

**1. Verifica las palabras.** Cada pasaje citado de 45 caracteres o más en todo lo que usted escribió, contra cada fuente que haya descargado; las frases más cortas se listan como no examinadas. No «¿es aproximadamente correcto?» — ¿está ahí la cadena de texto?

**2. Verifica la referencia.** Encontrar las palabras *en alguna parte* no es lo mismo que encontrarlas *donde usted dijo*. Si su documento cita una disposición y la oración está en otra, se le informa.

**3. Verifica lo que sigue.** El defecto más costoso en la redacción legal es una cita textual que es exactamente correcta y se detiene una cláusula antes de tiempo. `krokai` lee lo que sigue a la cita textual en la fuente y lo señala cuando las siguientes palabras son `but`, `unless`, `except`, `provided that`.

**4. Conserva las fuentes — y las descarga.** Un banco de citas textuales con todo lo que usted ha abierto y confirmado personalmente, y un índice de su legislación descargada. Porque «no pude encontrarlo» solo tiene sentido si se sabe si alguna vez se descargó.

`krokai fetch <url>` descarga el texto directamente, y la única regla que impone es la razón de su existencia: **ningún modelo de lenguaje se interpone entre el servidor y el archivo.** Pídale a un asistente que «descargue esta regulación» y este recurrirá a una herramienta web que convierte la página y responde a un prompt usando un modelo rápido y pequeño — así que lo que llega a su disco es texto generado *acerca de* la página. Verifique sus citas textuales contra eso y el informe dice `VERIFIED` mientras la comparación se hace contra una paráfrasis. `krokai` escribe los bytes que el servidor envió, sin cambios, y los lee después con el mismo código con que lee todo lo demás.

Las descargas esperan en una bandeja de entrada que no se consulta durante las búsquedas. Un servidor que lleva un nombre oficial al que no tiene derecho es rechazado de plano; un servidor que la herramienta no conoce lo dice y requiere un flag, porque un detector que calla no es una recomendación.

**5. Detecta cuando la ley cambia debajo de usted.** Descargue la misma disposición otra vez y si los bytes difieren, `krokai` conserva ambas ediciones, registra lo que cambió, y **vuelve a verificar cada cita textual de su banco de citas contra el texto nuevo**. Medido con esta herramienta sobre 8 CFR 245, las ediciones anuales de 2024 y 2025 (esa parte no ha sido enmendada desde entonces): 89 % de las oraciones sin cambios, 69 eliminadas y 69 nuevas — casi todas en § 245.23, que la regla de visas T de 2024 reescribió, reemplazando *alien* por *noncitizen* en esa sección. Cada cita textual de esas oraciones tomada de la edición anterior habría comenzado a regresar como «not found in your sources», que es exactamente la apariencia de una cita textual fabricada.

**6. Consulta a otros modelos, y también desconfía de ellos.** Un solo modelo puede estar equivocado con confianza, fluidez y buenas fuentes. `krokai review` envía la misma pregunta a varios — usando las suscripciones de IA que usted ya paga, sin necesidad de clave de API — y luego pasa las citas textuales de **ellos** por el mismo verificador que las suyas. Este último paso es el punto clave: la respuesta de un revisor es un insumo, no una prueba.

**7. Impide que los datos de su cliente salgan.** Antes de enviar cualquier cosa a cualquier lugar, un control de salida la escanea en busca de credenciales e identificadores personales, reporta el tipo y el número de línea, y **nunca imprime el valor**. Los secretos no tienen excepción.

El control de salida **rechaza el envío; no reescribe silenciosamente su documento.** Esa distinción es deliberada — una sustitución que silenciosamente se come una palabra daña lo que estaba protegiendo y archiva el daño como «funcionando según lo previsto» — y significa que la herramienta le dice qué corregir en lugar de corregirlo a sus espaldas.

Lo que busca es deliberadamente parcial y no total: el número de la casa se elimina y la calle y la ciudad se conservan, porque un revisor que no puede saber en qué ciudad vive su cliente responderá una pregunta más general que la que usted hizo. **Los apellidos son la única parte que usted configura manualmente**, en `surnames` en `casefile.json`: ningún patrón puede distinguir un apellido de un nombre de pila, y uno que adivine cortará la palabra equivocada en un documento lleno de nombres de jueces y agencias. Déjelo vacío y el control de salida lo dice en voz alta — no reportará `clean` sobre una verificación que nunca ejecutó.

**8. Lo hace automático.** Hooks opcionales se activan cuando su IA escribe una cita textual en un documento — no cuando usted recuerda verificar. Esta es la parte más importante, y la razón está más abajo.

**9. Verifica el argumento contra las decisiones que ya tomó.** Las palabras de sus citas textuales pueden ser correctas, las referencias pueden ser correctas, y el borrador puede seguir apoyándose en una norma que el banco de citas marcó como *en nuestra contra* — el caso clásico, medido textualmente en el proyecto hermano: 8 CFR 214.2(f)(8)(i) estaba en el banco de citas como §Π-13 (en nuestra contra), y la misma presentación lo citó como apoyo afirmativo propio. `krokai coverage <el archivo del borrador>` ejecuta las cuatro verificaciones que una comparación de texto no puede hacer: **minas** (el borrador cita una norma que el banco de citas marca en nuestra contra), **no aplicadas** (el banco de citas tiene una entrada a nuestro favor que el borrador nunca usa), **solo paráfrasis** (la referencia está citada pero la cita textual verbatim del banco de citas no está en el borrador — un resumen no es una cita textual, y un adjudicador que siga el pincite encontrará palabras que no coinciden con la fuente), y **entradas con piezas faltantes** (una entrada sin límite de aplicación será citada más ampliamente de lo que permite). Complementario: `krokai library --bank` cruza el corpus con el banco de citas — archivos descargados y nunca analizados por un lado, entradas del banco de citas cuya fuente falta por el otro.

**10. Le entrega el comando de descarga para cada fuente faltante.** Señalar un `NOT_FOUND` es la mitad de la respuesta; la otra mitad es *cómo descargar esa fuente específica*, y un asistente que tiene que buscar la URL o inventa una o se rinde. `krokai library --suggest-fetches` imprime un `krokai fetch <URL>` listo para ejecutar por cada entrada del banco de citas cuya fuente no está en disco — para tipos de referencia cuyo editor tiene una URL estable a nivel de solicitud (U.S. Code, Federal Register, Public Law, API de eCFR, un capítulo del USCIS Policy Manual, una decisión de I&N que EOIR lista). La URL del PDF de un memorándum de política no puede construirse a partir de su número, así que imprime dónde encontrar el enlace en lugar de inventar una URL. Cuando un editor revisa una ley que usted ya tiene, `krokai library --refresh` señala cuáles archivos cambiaron — el texto del editor, no sus bytes ni el menú de su página — y `--apply` incorpora las nuevas ediciones, cada una con su informe de revisión. `krokai quote` imprime el mismo comando bajo la escalera de `NOT_FOUND` cuando la referencia junto a la cita textual nombra un editor compatible. `SITE-ACCESS.md` en la raíz del caso registra qué editores puede alcanzar este entorno, actualizado la primera vez que una descarga falla.

**11. Construye el apéndice legal desde el banco de citas, con verificación fresca.** La sección de una presentación que lista las normas en las que se apoya el argumento. Tradicionalmente compilada a mano — lo que significa compilada desde el banco de citas que el redactor *recuerda*, no el banco de citas que el corpus aún puede verificar. `krokai appendix` vuelve a ejecutar `check` sobre cada entrada del banco de citas en el momento de la construcción — en el archivo que la entrada cita (la celda `On disk` del banco de citas, que `bank add` escribe; si no, los archivos actuales de su referencia), nunca en donde sea que las palabras coincidan — agrupa lo que se verifica bajo CFR / U.S. Code / INA / Public Law / Federal Register / Policy Manual, y lista todo lo que no se verificó en una sección `EXCLUDED` prominente que nombra el veredicto fresco. La exclusión silenciosa es cómo una cláusula omitida llega a una presentación — esta sección se niega a ser silenciosa. Medido sobre 8 CFR 245 entre sus ediciones de 2024 y 2025: 69 oraciones eliminadas, casi todas en § 245.23; cada cita textual del banco de citas afectada regresa como excluida. Las palabras antiguas de una norma enmendada a menudo sobreviven en otro documento — en un estante de leyes de 444 archivos, una oración de regulación de cada diez también aparece textualmente en una norma del Federal Register o en una reimpresión de una agencia — así que tal entrada va a «Not in the cited source» con ambos hechos: dónde están las palabras, y qué dice el archivo citado. El apéndice construido ayer no lo notaría; este sí, porque no hay caché.

**12. Prueba que el precedente que descargó es el que pidió.** Un asistente al que se le pidió guardar la decisión *Matter of Smith* guardó un Smith diferente con una disposición diferente — mismo volumen del repertorio de jurisprudencia, archivo equivocado. La URL, el texto del enlace y el nombre del archivo se veían bien; solo leer el texto extraído lo detecta. `krokai fetch-precedent <URL> --party X --subject Y --court Z` descarga la decisión Y requiere que la parte, el tema y el tribunal aparezcan en los primeros 200 KB de texto extraído antes de conservar el archivo. Cualquier token faltante significa que la descarga se elimina de la bandeja de entrada inmediatamente. No hay `--force` — la falla de archivo incorrecto no tiene una forma benigna.

---

## Por qué una segunda opinión, y por qué no es una descarga separada

Un solo modelo puede producir una respuesta fluida, bien fundamentada y segura que esté equivocada — y usted no puede saberlo por la respuesta. Varios modelos fallan de maneras diferentes, así que su **desacuerdo** es la señal. Esa es toda la razón para consultar a más de uno.

Pero consultar a varios modelos es solo la mitad. Medido en el sistema del que proviene esta herramienta:

- un canal produjo una cita textual, ambas oraciones adyacentes, y una etiqueta afirmando que había abierto la página — y había inventado las tres;
- dos canales devolvieron el **mismo** pincite con dos textos «textuales» **diferentes**. Uno citaba la decisión; el otro citaba la paráfrasis de esa decisión hecha por una decisión posterior. Presentado bajo el primer pincite, eso son las palabras de otra autoridad bajo la referencia de esta;
- cinco canales coincidieron entre sí, y todos habían devuelto el propio error del solicitante, porque un fragmento de la respuesta esperada estaba dentro de la pregunta.

Así que las respuestas de los revisores pasan por el mismo verificador que sus propios borradores. **Este es el paso que una herramienta de orquestación estructuralmente no puede realizar** — tiene su pregunta y las respuestas de ellos, pero no su corpus.

Si usted ya usa una herramienta dedicada de múltiples modelos, `krokai` le entrega el mismo informe controlado por el control de salida y audita todo lo que trae de vuelta. Si no, los canales incorporados funcionan con las suscripciones que usted ya tiene. De cualquier manera el comando funciona, porque una función que requiere instalar un segundo programa con un nombre diferente es una función que la mayoría de las personas nunca tendrá realmente.

---

## El hallazgo que definió todo el diseño

Un archivo de instrucciones decía, en negritas: *verifique cada cita textual al momento de ingresarla.* Se siguió diligentemente — y entonces, en tres sesiones de trabajo consecutivas, **el verificador se ejecutó cero veces**, mientras esas mismas sesiones producían nuevas citas textuales.

El patrón lo explica. Todo funcionaba mientras la tarea misma era verificar. En el momento en que la tarea se convirtió en estrategia, todo se silenció.

> **Las reglas se activan por tema, no por regla.**

Una instrucción es texto que compite por la atención con el trabajo en curso. Cuando el trabajo *es* la regla, la regla gana. Cuando el trabajo es otra cosa, pierde — y nadie lo nota, porque una regla que no se activó no deja rastro.

Costo medido: **16 turnos produjeron citas textuales de ley y no guardaron ninguna en el banco de citas.** El peor turno individual produjo 65 citas textuales y no guardó ninguna de ellas. La verificación posterior de esas 108 citas textuales encontró 21 que no estaban en ninguna fuente en disco.

Un hook es ejecutado por el entorno de ejecución (harness), no por el asistente. El tema no puede influir en él. Ese es todo el argumento a favor de los hooks, y es la razón por la que esto es una herramienta y no una lista de verificación.

La misma medición tiene una segunda mitad: incluso cuando una cita textual **sí** está en el banco de citas, alguien tiene que copiarla — y un modelo produce texto en lugar de copiarlo. Al volver a teclear seis citas textuales del banco de citas a mano se perdieron dos marcadores de seis en el proyecto fuente. Así que el banco de citas lo escribe un portero, `krokai bank add`: usted da las palabras iniciales y las palabras finales, y la herramienta extrae el texto entre ellas del archivo fuente — la cita textual nunca está en los argumentos del comando, así que no hay dónde cometer un error de tipeo. La extracción se verifica *antes* de la escritura (una que se detiene una cláusula antes de `except as provided…` es rechazada, con la continuación omitida en pantalla), la referencia se verifica contra el archivo, el límite de *lo que esto NO prueba* es obligatorio, y una escritura exitosa marca la línea correspondiente de la cola por sí sola. Ejecución en seco por defecto; `--apply` escribe.

---

## Actualización y qué pasa por la red

La instalación son las cuatro líneas [del inicio](#comience-en-un-minuto).

### Actualizar una instalación existente

Un solo subcomando. Desde la carpeta del caso o desde cualquier lugar donde funcione su comando `krokai`:

```bash
python -m krokai upgrade         # o bien:  python /ruta/a/krokai-law/krokai upgrade
```

Detecta si esta copia está en `site-packages` (usa pip), en un clon git (usa git) o en una carpeta copiada (indica cómo volver a copiar), ejecuta la herramienta correcta, actualiza los hooks en el caso actual e imprime lo que cambió. `--dry-run` reporta la disposición detectada y el comando exacto que ejecutaría sin tocar nada.

Una instalación con pipx o uv tool se actualiza a través de su propio gestor (`pipx upgrade krokai`, `uv tool upgrade krokai`); luego `upgrade` actualiza los hooks Y el bloque de asistente del caso donde se ejecuta, lee la nueva versión desde un proceso nuevo, y le pide que vuelva a ejecutar `krokai check` — los veredictos pueden cambiar entre versiones, y `REPORT.md` nombra la versión que lo calificó. En Windows, ejecútelo como `python -m krokai upgrade` en una instalación con pip: pip no puede reemplazar un `krokai.exe` en ejecución, así que `upgrade` se detiene antes de pip e imprime ese comando.

**Qué pasa por la red.** Las citas textuales se verifican sin conexión, contra los archivos en su disco. La única solicitud que krokai hace por sí mismo: como máximo una vez al día, un GET HTTPS anónimo a `https://pypi.org/simple/krokai/` (la página que pip lee para instalar), para saber si existe una versión más nueva de krokai o si PyPI retiró la suya. No envía nada sobre usted, el caso ni la máquina — solo un User-Agent que nombra a krokai y su versión. Nunca se ejecuta desde un hook, nunca imprime a stdout, espera como máximo 3 s al final de un comando, y anuncia una nueva versión solo después de que haya estado en PyPI por 24 horas. Se desactiva con `KROKAI_UPDATE_CHECK=0` (o `NO_UPDATE_NOTIFIER`, `DO_NOT_TRACK=1`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC`); desactivado en CI y bajo `selftest`. `krokai doctor` muestra su estado. Nunca actualiza nada: `krokai upgrade` sí lo hace, cuando usted lo ejecuta.

**O entrégueselo a su IA.** Envíele el enlace del repositorio y diga *«actualiza esto para mí»* — el mismo archivo [INSTALL-FOR-AI.md](https://github.com/igorsaevets/krokai-law/blob/main/INSTALL-FOR-AI.md#updating-an-existing-install) tiene una sección «Updating» escrita para el asistente.

---

## Qué obtiene de vuelta

```
verdict                A filed B guides C research
truncated condition          2       0       0
operator                     1       0       1
found elsewhere              1       0       0
not found                    0       1       4
verified                    38      12      61
```

Sus propios escritos están separados por lo que cuesta equivocarse. Una cita textual imprecisa en una nota de investigación no es el mismo problema que una en un documento que sale del edificio, y mezclarlas corrompe el número en ambas direcciones.

Cada hallazgo nombra el archivo, la cita textual, la fuente donde se encontró, y **qué difiere específicamente** — no «hay una discrepancia» sino `not`, o «la fuente también tiene `*`», o *la fuente continúa: "…, but do not include instances where…"*.

**La página, de dos maneras.** Una coincidencia en un PDF nombra la página del archivo y la página que imprime la fuente: `PDF page 4 of 12, printed page 299` — el número que la página muestra en una línea propia, aceptado solo cuando las páginas numeradas del archivo coinciden en una secuencia (una página que no muestra ninguno se cuenta solo entre dos que sí lo hacen). Un texto del Federal Register o de Statutes at Large del GPO se pagina por sus propios marcadores de página (`printed pages 41300-41301`, `110 STAT. 3009-546`). Donde la fuente no prueba nada — sin números, dos secuencias, una página fuera de las numeradas — la línea dice `printed page unknown` y por qué. Es la página que el archivo imprime: una reimpresión del repertorio de jurisprudencia imprime la página del repertorio, una opinión en hoja suelta (slip opinion) imprime la suya, así que compare un pincite con ella solo cuando el archivo es la impresión del repertorio. `check` hace esa comparación por sí mismo para referencias de I&N Dec. y Federal Register cuya referencia nombra el archivo donde se encontraron las palabras: `🔴 PINCITE` en la consola y «Pincite and printed page disagree» en `REPORT.md` cuando las palabras están en otra página distinta a la que nombra el pincite — sin importar el veredicto, incluido VERIFIED, y nunca en el código de salida (corrija el pincite; borrarlo solo ocultaría la página del punto).

**La zona de una decisión.** En una decisión de I&N Dec., `quote` y `check` también nombran la parte donde están las palabras: `zone: the opinion`; `zone: the headnote only, not the opinion` — el sumario que EOIR agrega arriba de la opinión cuando publica la decisión (su Policy Manual, Part III, ch. 1.4: «Headnotes are added»), así que un pincite debería apoyarse en las propias palabras de la opinión; o `zone: a separate opinion only - «DISSENTING OPINION: …»`, que también marca la cita textual como `WRONG_SPEAKER`. Las partes se leen de las líneas que la decisión imprime entre ellas — la primera línea de counsel, charge o panel bajo la carátula, el encabezado de un voto disidente — y una decisión que no imprime ninguna es `zone unknown` y por qué. Un archivo se lee como decisión solo por su propia cabecera; las opiniones judiciales ordinarias no se dividen en zonas.

Junto a `REPORT.md`, cada `check` escribe `READING-LIST.md`: cada cita textual de los documentos presentados con la oración que la usa y el pasaje de la fuente a su alrededor, las señaladas primero. Si una cita textual verbatim realmente *apoya* su oración es una cuestión de lectura, así que las correctas no llevan una etiqueta de «aprobado» — solo los hechos simples que colocan una cita textual antes (un limitante junto a las palabras — en una lista, solo en las palabras de apertura de la lista, el elemento citado y lo que sigue al último elemento, nunca en un elemento adyacente — palabras omitidas, ninguna referencia junto a ella).

**Opcional: un modelo las lee primero (`check --judge <canal>`).** Desactivado a menos que usted lo solicite en la línea de comandos. Con un canal HTTP de `channels.json` que tenga su clave y `model` configurados, `check` envía una solicitud por cada lugar en el borrador de cada cita textual limpia presentada — la oración del borrador (y la oración anterior cuando la cita textual está sola), la cita textual, la referencia junto a ella y el pasaje de la fuente mostrado en la lista; sin nombre de archivo, nada más del borrador — y coloca las citas textuales que el modelo cuestiona (exageradas, una condición omitida, una excepción que cubre los propios hechos de la oración) primero en la parte 2 de `READING-LIST.md`. Ese orden es todo lo que cambia: sin veredicto, sin línea en `REPORT.md`, sin código de salida, y la etiqueta o razón del modelo nunca se escribe junto a una cita textual, porque una etiqueta junto a una fila es un consejo que las personas siguen. Cada solicitud pasa por `gate` con los `surnames` del caso primero; una solicitud que el control de salida detiene no se envía. Una clave faltante, un modelo sin configurar o un modelo que falla dejan la lista en su orden simple. La consola imprime qué se envió, qué se detuvo, el costo y el tiempo.

### Los veredictos, en palabras simples

| | |
|---|---|
| **verified** | las palabras están, exactamente, en un archivo **de su carpeta de fuentes** — lea la advertencia debajo de esta tabla |
| **truncated condition** | 🔴 exacta — y la fuente continúa con la cláusula que la limita |
| **truncated opening** | 🔴 exacta — pero una negación está delante de ella que usted cortó |
| **operator** | 🔴 una palabra como *not*, *unless*, *only*, *may*, *shall* difiere |
| **found elsewhere** | 🔴 las palabras existen, pero no en la disposición que usted citó |
| **spliced** | 🔴 su elipsis une dos documentos en una oración |
| **ellipsis hides** | los fragmentos están todos ahí; lo que el `…` eliminó reduce el alcance de la norma |
| **altered** | el inicio está en la fuente, el todo no — la parte final cambió |
| **partial** | la mitad está ahí — léala |
| **not found** | ausente: o no se descargó, o no es real |
| **wrong speaker** | verbatim — pero la fuente está citando a un *comentarista*, no enunciando la norma |
| **punctuation** | mismas palabras y orden, la puntuación se desvió |
| **typesetting** | su cita textual está bien; la copia en disco está dañada |
| **scattered** | cada oración es real; no están una al lado de la otra en la fuente |
| **assembled** | cita textual con elipsis, todos los fragmentos en orden, nada material oculto |

> 🔴 **Lo que `verified` no significa.** Significa que las palabras están en un archivo que usted colocó en su carpeta de fuentes. No significa que la norma esté vigente, que el archivo sea la edición actual, que la descarga se completó, ni que el sitio del que lo tomó fuera el real. Una regulación derogada se verifica perfectamente. También la edición anual del año pasado, y también un capítulo que perdió dos de sus seis viñetas en el camino a su disco.
>
> Este es el propio defecto principal de la herramienta señalado contra sí misma, y no es una suposición: se les preguntó a cuatro revisores externos independientes, por separado, qué no podría ver este diseño sobre sí mismo, y los cuatro respondieron con esto — el corpus es un conjunto de descargas cuya procedencia es **afirmada y nunca probada**. Nada aquí verifica una firma, una fecha de publicación ni una cadena de custodia. `krokai library` le dice qué tiene y cuándo lo descargó. Decidir que sigue siendo la ley vigente es tarea de un abogado, y esta herramienta no lo hace.

### El código de salida de `check`

Lo que un hook o un trabajo de CI lee:

| salida | qué significa |
|---|---|
| `0` | la ejecución terminó. Sin `--strict` este es el código sin importar lo que contenga el informe — lea `REPORT.md` |
| `1` | `--strict`: algo en los tiers A+B necesita a un humano (el resumen dice «needs a human in tiers A+B»). También: no hay caso aquí — no hay `casefile.json` en esta carpeta ni en las superiores |
| `2` | nada fue calificado: el corpus está vacío, o el registro de leyes existe y no puede leerse |
| `3` | `--strict`: un documento en los tiers A+B no pudo leerse, así que nada en él fue verificado |
| `4` | `--strict`: citas textuales en los tiers A+B nombran fuentes que usted no ha descargado («NOT CHECKED») |
| `5` | `--strict-address`: una cita textual en los tiers A+B no tiene referencia que pueda verificarse |

Cuando varios aplican, 2 detiene la ejecución antes de cualquier veredicto; `--strict` devuelve el primero de 1, 3 y 4; `--strict-address` devuelve 5 solo cuando ninguno de aquellos lo hizo.

---

## Herramientas que ya existen, y en qué se diferencia esta

La mayoría de estas fueron encontradas por los revisores externos de este diseño y no por su autor, que es la forma honesta de reportar arte previo; las filas de Westlaw y BriefCatch fueron agregadas el 28 de noviembre de 2026, las tres últimas el 9 de diciembre de 2026. Las descripciones de funciones provienen de la página propia de cada proyecto; ninguno fue probado aquí.

| | qué hace | en qué se diferencia esta |
|---|---|---|
| [eyecite](https://github.com/freelawproject/eyecite) (código abierto) | *"Find legal citations in any block of text"* (es decir: encontrar referencias jurídicas en cualquier bloque de texto) | extracción, no verificación. Excelente en el paso anterior a este |
| [citereview](https://github.com/kirinccchang/citereview) (código abierto) | valida referencias contra CourtListener, Cornell LII, GovInfo | verifica que la referencia **existe**; esta verifica las **palabras** contra una copia en su disco |
| Clearbrief, ProofBrief, briefcheckr (comerciales) | verificación de referencias dentro de Word, respaldada por bases de datos comerciales | integrado en Word y respaldado por bases de datos; esta es un corpus local que usted controla, sin conexión, sin licencia por puesto |
| Tracelaw (comercial) | ejecuta varios modelos de frontera y valida los hallazgos cruzándolos | lo más cercano a la mitad de segunda opinión — pero la validación cruzada es entre modelos, no contra texto primario que usted posee |
| [Westlaw Quick Check Quotation Analysis](https://legal.thomsonreuters.com/en/c/quick-check-quotation-analysis) (comercial) | en noviembre de 2026 su página decía *"shows differences such as missing, added, or changed language between case quotes in your uploaded document, and the cited case language on Westlaw Edge"* (es decir: muestra diferencias como lenguaje faltante, agregado o cambiado entre las citas de casos en su documento subido y el texto del caso citado en Westlaw Edge); para el 9 de diciembre la dirección abría la página Westlaw Advantage de Thomson Reuters | jurisprudencia en la base de datos del proveedor, sobre un documento subido; esta verifica leyes federales, regulaciones, guías de agencias y decisiones en su propio disco, y no sube nada |
| [BriefCatch RealityCheck](https://www.briefcatch.com/realitycheck) (comercial) | *"verifies cited cases and federal statutes"* (es decir: verifica casos citados y leyes federales) y señala *"Quotations that do not match the source text"* (es decir: citas textuales que no coinciden con el texto fuente) | un servicio de pago que verifica contra las fuentes del proveedor; esta compara con las copias que usted posee, en su propia computadora |
| [@tryversal/cite](https://www.npmjs.com/package/@tryversal/cite) (código abierto) | *"Deterministic, AI-free legal citation and quotation verification"* (es decir: verificación determinista de citas jurídicas y textuales, sin IA): redacción de citas textuales, atribución y pincites contra las páginas de la sentencia que usted proporcione, con una demostración en navegador sin subida de datos | la más cercana en método; esta añade regulaciones de EE.UU., el Policy Manual y decisiones de agencias, la cláusula justo después de una cita textual, descargas de la ley y la auditoría de segundas opiniones |
| [citefact](https://github.com/hearthresearch/citefact) (código abierto) | audita un manuscrito contra el texto completo de sus fuentes citadas: *"citations exist, quotes verbatim, claims supported"* (es decir: las referencias existen, las citas son textuales, las afirmaciones están respaldadas; la última por un modelo de lenguaje) | construida para manuscritos y bibliografías; esta lee formatos de citas jurídicas y las partes de una norma que una cita textual puede omitir |
| [PelAIkan](https://pelaikan-app.web.app/) | del autor de la base de datos AI Hallucination Cases: *"an automated reference checker that also detects hallucinations"* (es decir: un verificador automático de referencias que también detecta alucinaciones) | un verificador de referencias; esta compara las palabras citadas, cláusula por cláusula, con las copias que usted conserva |

No se encontró que ninguna de ellas haga la combinación: **verificación palabra por palabra — después de una normalización que está documentada en [FEATURES.md](https://github.com/igorsaevets/krokai-law/blob/main/FEATURES.md) — contra un corpus en su propio disco, más segundas opiniones de múltiples modelos cuyas citas textuales luego pasan por esa misma verificación.** Tres búsquedas independientes no reportaron confirmación de alguna. Eso es una afirmación sobre tres búsquedas, no prueba de que ninguna exista — si conoce una, por favor abra un issue, porque usarla sería menos trabajo que mantener esto.

---

## Qué no hace, dicho con claridad

- **No sabe si una norma sigue vigente.** Compara contra la copia en su disco. Una regulación derogada se verifica perfectamente.
- **Detecta las palabras correctas bajo un pincite que apunta a la página equivocada, pero solo cuando la fuente imprime números de página.** Una lista de verificación publicada una vez citó el sumario editorial de una decisión mientras citaba la página de la opinión, donde la oración difiere en una palabra que importaba. Ambas oraciones están genuinamente en el PDF, así que el veredicto dice *verified*, y siempre lo dirá; junto a él, `check` nombra el pincite cuando el archivo imprime sus números de página (una reimpresión de I&N Dec., los marcadores de página de un texto del GPO). Un archivo que no imprime ninguno, una referencia a la sección y un «Id.» siguen siendo una verificación humana.
- **No es un abogado y no da consejos.** Responde una pregunta: ¿están estas palabras en ese documento?
- **Un señalamiento puede significar que la herramienta está equivocada.** Su copia descargada de una fuente puede estar incompleta — medido: un capítulo de agencia extraído por scraping tenía cuatro de sus seis viñetas, así que una cita textual *correcta* del texto faltante regresó señalada. Antes de «corregir» un documento por un señalamiento, abra la página en vivo. El orden para descartar causas se imprime con cada falla.
- **Una cita en forma abreviada no constituye una referencia completa.** «Kamalthas, 251 F.3d at 1284» y «Id. at 1284» no vinculan una cita textual a ningún archivo: solo una referencia completa — los nombres de las partes con una referencia al repertorio de jurisprudencia, un número de expediente o una referencia de Westlaw — lo hace. Una cita textual que aparece junto solo a una forma abreviada se califica sin referencia (`NO_NEARBY_CITATION`); `--strict-address` hace que eso falle.

---

## También incluido

- **Una protección contra enviar datos del cliente a una IA.** 10 detectores de credenciales sin posibilidad de excepción, 12 de identificadores personales con una. Reporta el tipo y el número de línea y **nunca el valor** — imprimir la coincidencia para probar que la verificación funciona la filtraría al registro, que es el mismo error un paso antes.
- **Lenguaje para prompts que impide que un modelo rechace trabajo legal** — y la medición que muestra que el rechazo era cuestión de encuadre, no de materia. Las mismas seis preguntas, rechazadas como *estrategia*, respondidas completas como *verificación de fuentes*. [FEATURES.md](https://github.com/igorsaevets/krokai-law/blob/main/FEATURES.md#prompts)
- **Una línea que detuvo las citas textuales fabricadas en la prueba del autor:** *una cita textual fabricada es peor que un rechazo.* Con ella, un modelo respondió "I do not recall the exact wording" (es decir: no recuerdo la redacción exacta) en cada una de tres ejecuciones y nombró esa línea como su razón.
- **Sidecars de texto para PDF,** porque su herramienta de búsqueda no lee PDF y nunca se lo dijo. En una biblioteca eso era 67 archivos — el 35 % de ella — invisibles para cada búsqueda, así que cada «busqué y no encontré nada» sobre ellos había sido un falso negativo.
- **Un conjunto de pruebas de regresión** que muta citas textuales que el verificador ya aprobó — insertando un `not`, cortando antes de una condición, uniendo dos fuentes — y cuenta cuántas sigue llamando correctas. Huecos encontrados gratis en vez de en una presentación.

---

## Referencia

Referencia función por función completa, con el incidente detrás de cada una:
**[FEATURES.md](https://github.com/igorsaevets/krokai-law/blob/main/FEATURES.md)**

Si el lector es su asistente de IA, la disciplina de trabajo escrita para él está en
**[AGENTS.md](https://github.com/igorsaevets/krokai-law/blob/main/AGENTS.md)** — el mismo texto que `krokai agents` imprime desde cualquier instalación, clon o pip.

---

## ¿Encontró un error? ¿Quiere una función? ¿Quiere colaborar?

| qué | dónde |
|---|---|
| algo no funciona, o un veredicto es incorrecto | [abra un issue](https://github.com/igorsaevets/krokai-law/issues) — incluya la cita textual, el texto de la fuente, el veredicto que obtuvo y el que esperaba |
| una idea, una pregunta, una rama del derecho para la que quiere un paquete | [discussions](https://github.com/igorsaevets/krokai-law/discussions) |
| un problema de seguridad | [aviso privado](https://github.com/igorsaevets/krokai-law/security/advisories/new) — **no** un issue público |
| colaboración, consultoría, o simplemente conversar | [LinkedIn](https://www.linkedin.com/in/igorsaevets/) · [Facebook](https://facebook.com/igorsaevets) · [GitHub](https://github.com/igorsaevets) |

**Deliberadamente no hay correo de contacto.** La dirección en los commits de este repositorio es el relay de no-respuesta de GitHub: atribuye los commits correctamente y **no tiene registro de intercambio de correo**, así que el correo enviado ahí se descarta sin rebote. Un canal de reporte que silenciosamente se traga un reporte de error es peor que uno ausente. Use los enlaces de arriba.

Mantenido por **Igor Saevets** ([@igorsaevets](https://github.com/igorsaevets)), Los Ángeles.

Licencia: MIT. Nada aquí contacta a un proveedor de IA a menos que usted lo solicite, y ninguna prueba necesita una clave.
