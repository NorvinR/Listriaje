# Listriaje

**Listriaje** es una pantalla de triaje para decidir qué vocabulario de un curso merece tarjeta y cuál no, con una segunda pestaña de **Grammar** (checklist de puntos de gramática y registro de errores con repaso espaciado). Pensada para *American English File* (2.ª ed., Level 4), pero sirve para cualquier curso: las unidades se llaman simplemente **File 1–10**.

Es un único archivo HTML autocontenido: **sin instalación, sin servidor, sin internet y sin cuentas**. Todo se guarda en el propio navegador. Su favicon y su logo son la flor de lis de Listraductor (SVG embebido en el propio HTML).

La app tiene dos pestañas arriba a la izquierda: **Vocabulario** y **Grammar**. Comparten el selector de File y la copia de seguridad (`Guardar copia` / `Abrir copia`); el resto de este documento se organiza en esas dos partes.

---

## Cómo abrirla

Doble clic en `triaje.html` (Chrome, Edge o Firefox). Se abre directamente en el navegador.

---

## La idea

No es una app para *estudiar* vocabulario, es para **separar el grano de la paja** en unos 20 minutos:

- El libro ya trae mucho vocabulario; no todo merece una tarjeta de Anki.
- Aquí decides rápido qué palabras quieres **producir tú** (las importantes), cuáles basta con **reconocer** y cuáles se **descartan sin culpa**.
- Al final solo exportas a Anki las del primer grupo, con **tu propia frase**: pocas tarjetas, pero buenas.

Regla de oro: **si no la vas a volver a encontrar, no es vocabulario, es curiosidad.**

---

## Libro, File y lección

La cabecera tiene tres desplegables, en este orden:

```
[Student Book ▾]    File [4 ▾]    [A ▾]
```

| Selector | Valores | Qué es |
|---|---|---|
| **Libro** | Student Book / Workbook | El libro en el que estás |
| **File** | File 1–10 | La unidad numerada del libro |
| **Lección** | A / B / C | La lección dentro del File |

El tablero muestra solo las tarjetas de esa combinación: **Student Book · File 4 · A**. Cada combinación tiene su propio Inbox y sus columnas. Cambia cualquiera de los tres para ver otro tablero.

No confundas esto con el origen **`VB` / `R` / `L`**, que es otra cosa: la sección dentro del libro (Vocabulary Bank, Reading, Listening). Una tarjeta puede ser *Student Book · 4A · R* o *Workbook · 4A · VB*.

Los contadores de la cabecera (**Triados**, **Activos n/15**) y el freno de Inbox (40) se cuentan **por File completo**, sumando todos los libros y lecciones de ese File. Los números de cada columna son del tablero que estás viendo.

---

## Reglas de captura (durante el File)

El **Inbox** es el cajón de captura. Mientras estudias el File (lecciones, Practical English, Writing, Workbook) **solo capturas**; no clasificas.

1. **Deja la pestaña abierta todo el File.** El Inbox vive en la página: si cierras el navegador sin copia, se pierde.
2. **Elige Libro, File y lección** donde estás antes de capturar (por ejemplo, Student Book · File 4 · A). Así cada palabra queda guardada con su sitio.
3. **Marca el origen antes de añadir**: `VB`, `R` o `L`.
4. **Escribe la palabra y pulsa Enter.** Se queda en **Inbox**. No pulses `1` · `2` · `3` todavía: clasificar es para el triaje final.
5. **Captura con criterio**: solo lo que te llame la atención. Máximo **40 por File**; si el contador de Inbox se pone naranja, para de capturar y tria lo que hay.
6. **Antes de cerrar el navegador: Guardar copia.** El aviso «• sin guardar» de la cabecera te lo recuerda.
7. **Al terminar el File: sesión de triaje** (20 min, ver abajo): clasificar, frase en las de ①, Exportar a Anki y Guardar copia.

Estas reglas también están dentro de la app: pulsa el botón **`?`** en la cabecera de la columna Inbox.

---

## Uso paso a paso (triaje al cerrar el File)

1. **Elige Libro, File y lección** en los desplegables de arriba (Student Book / Workbook, File 1–10, lección A / B / C). El tablero muestra esa combinación. Si vienes de la fase de captura, aquí ya tendrás tus palabras en **Inbox**.
2. **Marca el origen** del vocabulario antes de añadir: `VB` (Vocabulary Bank), `R` (Reading) o `L` (Listening).
3. **Escribe o pega** la palabra o expresión en la caja y pulsa **Enter**. Entra en la columna **Inbox**.
4. **Clasifícala** con una tecla (el foco se queda en la caja, así que puedes encadenar palabras):
   - **`1`** → **① Activo**: la usarías hablando o escribiendo. Quieres producirla.
   - **`2`** → **② Pasivo**: la reconoces al verla, no la producirías.
   - **`3`** → **③ Descartar**: rara, de registro raro o que no volverás a ver.
5. **Solo en ①** escribe:
   - **Mi frase**: una frase tuya con la expresión dentro. Es lo que convierte la tarjeta en aprendizaje real.
   - **Significado / traducción** (opcional).
6. **Repite** hasta agotar el tiempo o llegar a **15 en ①**. El reloj de 20 minutos se arranca con **▶**. Si ① pasa de 15, la cabecera y la columna se marcan en naranja: **para**.
7. **Al terminar, pulsa Guardar copia**. Se descarga `triaje-copia.json`. La próxima vez, **Abrir copia** y eliges ese archivo.

### Criterio rápido

| Pregunta | Montón |
|---|---|
| ¿La usaría yo hablando o escribiendo? | ① Activo |
| ¿La reconozco y me ayuda a entender, pero no la produciría? | ② Pasivo |
| ¿Frecuencia baja, registro raro o solo aparece en este texto? | ③ Descartar |

También puedes **arrastrar** tarjetas entre columnas.

---

## Atajos de teclado

| Tecla | Acción |
|---|---|
| `Enter` (en la caja de añadir) | Añadir a Inbox |
| `1` · `2` · `3` | Mover la tarjeta seleccionada a Activo / Pasivo / Descartar |
| `1` · `2` · `3` (con la caja vacía y una tarjeta recién añadida) | Clasificarla sin soltar el foco |
| `Supr` / `Backspace` | Quitar la tarjeta seleccionada (recuperable con deshacer) |
| `Ctrl+Z` (o `Cmd+Z`) | Deshacer |
| `/` | Ir al buscador |
| `Esc` | Deseleccionar / cerrar diálogo |
| Clic en una tarjeta | Seleccionarla (para usar `1/2/3`/`Supr`) |

Los atajos no se disparan mientras escribes en un campo de texto. `1/2/3`, `Supr` y `/` solo funcionan en la pestaña **Vocabulario**; `Ctrl+Z` y `Esc` funcionan en ambas.

---

## Funciones

### Temporizador de 20 minutos
`▶` arranca/pausa, `↺` reinicia. Al llegar a cero avisa con un pitido y un mensaje. Puedes seguir trabajando, pero la idea es parar.

### Contadores de la cabecera

| Chip | Qué significa |
|---|---|
| **Triados x/y** | `x` = tarjetas ya clasificadas (las que **no** están en Inbox: ①, ② o ③). `y` = total de tarjetas guardadas en el **File seleccionado completo**, sumando Student Book + Workbook y las lecciones A, B y C. Ejemplo: `Triados 4/4` = el File tiene 4 tarjetas y las 4 ya están clasificadas; `Triados 3/5` = 5 tarjetas, 3 clasificadas y 2 aún en Inbox. El tooltip del chip y el botón `?` del Inbox lo recuerdan. |
| **Activos n/15** | Tarjetas en ① Activo del File completo. Se pone naranja si pasas de 15. |
| **• sin guardar** / **✓ copia guardada** | Si hay cambios que aún no están en tu última copia `.json`. |

### Frenos de captura y de tarjetas
- **Inbox**: el contador se pone naranja si pasas de **40** tarjetas sin clasificar y aparece un aviso en la columna: para de capturar y tria.
- **Activo**: la cabecera muestra **Activos n/15**. Si pasas de 15, se pone en naranja: estás tarjeteando de más.

Ambos frenos se cuentan **por File completo** (todos los libros y lecciones del File), no por el tablero que estés viendo. Los números de cada columna sí son del tablero actual.

### Reglas de captura
El botón **`?`** de la cabecera de la columna Inbox abre un resumen de las reglas de captura (las mismas de este README).

### Buscador
Filtra las tarjetas visibles por palabra, frase o significado. No modifica nada.

### Repaso pasivo (5 min)
Muestra en orden aleatorio las tarjetas de **② Pasivo** del tablero actual (Libro · File · lección):
- **La sabía** → siguiente.
- **No la sabía → ①** → la mueve a Activo (para que le escribas una frase) y suma una promovida.

### Exportar a Anki
Genera un CSV (separador coma, 3 campos) solo con las tarjetas de **① Activo**. Puedes exportar **solo el File actual (todas sus unidades)** o **todos los Files**.

Formato de cada fila:

1. **Frente**: tu frase con la expresión sustituida por `____`. Si la tarjeta no tiene frase, sale `____ (N letras)`.
2. **Dorso**: expresión `—` significado.
3. **Etiquetas**: `aef-sb-4a triaje` — libro (`sb` o `wb`) + File + lección en minúsculas.

En Anki: **Archivo → Importar**, separador coma, 3 campos. Ejemplo de fila:

```
"When I got to the check-in desk, they were ____.","nowhere in sight — en ningún lado / sin rastro","aef-sb-4a triaje"
```

### Guardar copia / Abrir copia
- **Guardar copia** descarga `triaje-copia.json` con toda la sesión (todos los Files).
- **Abrir copia** restaura ese archivo. **Reemplaza** la sesión actual (pide confirmación y se puede deshacer con Ctrl+Z).

> **Importante:** al abrir el archivo desde el disco (`file://`), algunos navegadores basados en Chromium **no conservan `localStorage` al recargar**. Por eso la cabecera muestra **• sin guardar** hasta que hagas una copia, y el navegador pide confirmación si intentas cerrar con cambios pendientes. Rutina: **triaje → Guardar copia → cerrar**. Si tu navegador sí conserva el almacenamiento local, al volver tendrás todo donde lo dejaste.

### Vaciar este File
Borra todas las tarjetas del File actual **y también su grammar** (puntos del checklist y errores registrados). Pide confirmación y se puede deshacer con Ctrl+Z.

### Restaurar ejemplos
Vuelve a poner los ejemplos en el **File 4**:

| Palabra | Columna | Contenido |
|---|---|---|
| nowhere in sight | ① | *When I got to the check-in desk, they were nowhere in sight.* — en ningún lado / sin rastro |
| long-term parking lot | ② | — |
| understanding (staff) | ③ | — |

Y en la pestaña Grammar:

- Punto de ejemplo: **Past perfect continuous (narrative tenses)**, en Student Book · File 4 · Lección A, estado *Practicado*.
- Error de ejemplo: *When I arrived, they already checked in.* → *When I arrived, they had already checked in.* (misma unidad).

No duplica: solo añade los que falten. Si estás en otro libro, File o lección, cambia a Student Book · File 4 · A para mostrarlos.

---

## Grammar

La pestaña **Grammar** (arriba a la izquierda, junto a *Vocabulario*) sirve para llevar el estudio de la gramática con el ciclo de 4 pasos. Usa los mismos selectores **Libro, File y Lección** que el vocabulario (el temporizador es solo de Vocabulario). La barra superior de Grammar indica la unidad activa: *Student Book · File 4 · Lección A*. Cada combinación **Libro · File · Lección** tiene su propio checklist y su propio registro de errores; los contadores **Producidos** y **Errores para hoy**, y el repaso de errores, se cuentan **por File completo** (todos los libros y lecciones), igual que en Vocabulario.

### Checklist de grammar

Añade cada punto del Grammar Bank de la unidad activa:

1. Elige arriba **Libro, File y Lección** (A · B · C) y escribe el **nombre del punto** → *Añadir*. Se guarda en esa unidad y entra en estado **Visto**.
2. Cada punto tiene cuatro estados que se pulsan directamente:
   - **Visto**: viste la regla / hiciste la lección.
   - **Practicado**: ejercicios hechos y corregidos.
   - **Producido**: frases tuyas o una nota de voz usando la estructura.
   - **Repasado**: hoja en blanco 48–72 h después.
3. Si un punto lleva más de **48 h en Producido**, aparece la etiqueta **«Toca repaso»**.
4. La barra superior muestra **Producidos n/total** del File completo (puntos en Producido o Repasado).

### Registro de errores

Anota tus fallos reales de la unidad activa (Libro · File · Lección):

1. **Lo que escribí o dije** (incorrecto), **Lo correcto** y **Por qué** (opcional) → *Añadir error* (o Enter en cualquier campo). Se guarda en la unidad elegida arriba.
2. Cada error entra en **repaso espaciado a 1, 3, 7, 14 y 30 días**. Debajo se ve cuándo toca: «Mañana», «En 3 días» o **«Toca repaso»** en naranja.
3. **Repasar (n)** abre los errores que tocan hoy **en todo el File** (de cualquier libro o lección). Se muestra lo incorrecto; pulsas **Ver corrección** y luego:
   - **Lo tenía** → avanza al siguiente intervalo (3, 7, 14, 30 días).
   - **Otra vez** → vuelve al día 1 y suma un fallo.
4. La barra superior muestra **Errores para hoy n** (en naranja si hay alguno). El botón *Repasar* se desactiva cuando n = 0.

### Guía paso a paso

**Antes de empezar.** Elige arriba **Libro, File y Lección**. El checklist y el registro de errores que ves son los de esa unidad; al cambiar cualquiera de los tres, cambias de unidad. Los chips de progreso y el repaso de errores van por File completo.

**Durante cada lección (A · B · C)**

1. **Intento a ciegas (10 min).** Cuando el libro presente el punto, haz el ejercicio del Grammar Bank *antes* de leer la regla. Lo que falles es tu diagnóstico.
2. **Lee la regla y resúmela (10 min).** En una tarjeta o media hoja: forma, uso, un ejemplo y tu error típico. Con tus palabras, sin copiar del libro.
3. **Regístralo en la app.** Pestaña **Grammar** → elige arriba Libro, File y lección → escribe el nombre del punto → *Añadir*. Queda en **Visto**.
4. **Practica y corrige (10–15 min).** Ejercicios del Workbook de ese punto; corrige con la clave. Si lo entiendes y te sale → pulsa **Practicado**.
5. **Anota los fallos.** Cada error real va al registro: *Lo que escribí o dije*, *Lo correcto* y *Por qué*. No inventes errores: solo los que has cometido tú.
6. **Produce (5–10 min).** Cinco frases tuyas de verdad o una nota de voz de 60 segundos usando la estructura → pulsa **Producido**.
7. **Recuerdo activo (48–72 h después, 5 min).** Hoja en blanco: escribe de memoria forma, usos y un ejemplo. Compara. Si te ha salido → **Repasado**. Si no, vuelve a **Practicado** y repite el ciclo.

**Repaso de errores (2–3 min, casi a diario)**

- Mira el chip **Errores para hoy n**: si está naranja, hay algo pendiente.
- Pulsa **Repasar (n)** e intenta corregir mentalmente **antes** de pulsar *Ver corrección*.
- **Lo tenía** → el error pasa a 3, 7, 14 y 30 días. **Otra vez** → vuelve a mañana.
- Si no hay nada para hoy, el botón está desactivado: no hace falta repasar por repasar.

**Semana tipo (un File cada 8–10 días)**

| Momento | En la pestaña Grammar |
|---|---|
| Al empezar la lección | Selecciona Libro/File/Lección arriba y añade el punto (queda en **Visto**) — 1 min |
| Tras el Grammar Bank | Intento a ciegas + resumen de la regla con tus palabras |
| Workbook | Ejercicios corregidos → **Practicado**; los fallos al registro |
| Al terminar la lección | Producción (5 frases o audio) → **Producido** |
| 48–72 h después | Hoja en blanco → **Repasado** |
| Cualquier día de estudio | Si hay errores para hoy: **Repasar** (2–3 min) |

**Ejemplo con los datos que trae la app (Student Book · File 4 · Lección A)**

- Punto *Past perfect continuous (narrative tenses)*, en **Practicado**: pruébalo marcándolo **Producido** cuando hayas escrito tus frases.
- Error *When I arrived, they already checked in.* → *When I arrived, they had already checked in.*: mañana aparecerá como «Toca repaso» y podrás pulsar **Repasar**.
- Los dos son ejemplos: bórralos con la **×** cuando añadas los tuyos (o recupéralos con *Restaurar ejemplos*).

**Consejos**

- No marques **Producido** sin haber escrito o hablado tú: el estado es un termómetro, no una medalla.
- Un punto = un punto del Grammar Bank. Si una lección trae dos, regístralos por separado.
- **Repasado** no es para siempre: si más adelante fallas ese punto en un ejercicio, bájalo a **Practicado** y repite el ciclo.
- La gramática se aprende en la producción: si solo te da tiempo a un paso, haz el 6.
- Los «por qué» escritos con tus palabras valen más que la regla copiada.

### Prueba rápida (5 minutos)

Para comprobar que todo funciona en tu navegador. Los ejemplos del File 4 sirven de conejillo de indias; si se borran, *Restaurar ejemplos*.

1. Abre `triaje.html` y pulsa la pestaña **Grammar**.
2. Arriba: **Student Book · File 4 · Lección A**. Deben verse el punto *Past perfect continuous (narrative tenses)* (en **Practicado**) y el error *When I arrived, they already checked in.* (con «Mañana»).
3. **Filtro por lección**: cambia Lección a **B** → el tablero queda vacío con su mensaje. Vuelve a **A**.
4. **Filtro por libro**: cambia Libro a **Workbook** → vacío. Vuelve a **Student Book**.
5. **Añadir punto**: con Lección **B**, escribe `Past simple vs past continuous` → *Añadir*. Aparece en **Visto**. Pulsa **Producido** → el chip **Producidos** sube a `1/2`.
6. **Añadir error**: en esa misma unidad, *He said me that* → *He told me that* → *tell + persona* → *Añadir error*. Queda con «Mañana».
7. **Contadores por File**: vuelve a Lección **A**. No ves el punto ni el error de B, pero el chip **Producidos** sigue en `1/2` (cuenta el File completo).
8. **Deshacer**: pulsa *Deshacer* (o Ctrl+Z) → se revierte el último cambio.
9. **Guardar copia** → se descarga `triaje-copia.json`. Pulsa *Vaciar este File* (acepta) y luego *Abrir copia* → vuelve todo, también el grammar.

El **repaso de errores** solo se abre cuando algún error llega a su fecha. Para probarlo hoy sin esperar a mañana: en tu copia `.json`, cambia el `due` de un error por uno de hace dos días y ábrela con *Abrir copia*; el error saldrá como «Toca repaso» y el botón **Repasar** se activará.

---

## Datos y privacidad

- Todo ocurre en tu navegador. **No hay servidor, ni cuentas, ni analítica, ni peticiones de red.**
- Almacenamiento local: `localStorage`, clave `triaje-vocab-aef4-v1`.
- La copia `.json` tiene esta forma:

```json
{
  "app": "triaje-vocab",
  "version": 1,
  "exportedAt": "2026-12-14T...",
  "state": {
    "book": "SB",
    "file": "4",
    "lesson": "A",
    "origin": "R",
    "intro": false,
    "view": "vocab",
    "cards": [
      {
        "id": "abc123",
        "book": "SB",
        "file": "4",
        "lesson": "A",
        "word": "nowhere in sight",
        "origin": "R",
        "pile": "active",
        "sentence": "When I got to the check-in desk, they were nowhere in sight.",
        "meaning": "en ningún lado / sin rastro",
        "created": 1790000000000
      }
    ],
    "grammar": {
      "points": [
        {
          "id": "p1",
          "book": "SB",
          "file": "4",
          "lesson": "A",
          "name": "Past perfect continuous (narrative tenses)",
          "status": "practicado",
          "created": 1790000000000,
          "updated": 1790000000000
        }
      ],
      "errors": [
        {
          "id": "e1",
          "book": "SB",
          "file": "4",
          "lesson": "A",
          "wrong": "When I arrived, they already checked in.",
          "right": "When I arrived, they had already checked in.",
          "why": "La acción anterior a otra pasada va en past perfect.",
          "created": 1790000000000,
          "step": 0,
          "due": 1790086400000,
          "reviews": 0,
          "misses": 0
        }
      ]
    }
  }
}
```

- `view` es `vocab` o `grammar` (la pestaña activa).
- `book` es `SB` (Student Book) o `WB` (Workbook).
- `lesson` es `A`, `B` o `C`.
- `pile` es uno de `inbox`, `active`, `passive`, `discard`.
- `origin` es `VB`, `R` o `L`.
- `grammar.points[]` y `grammar.errors[]` llevan también `book` y `lesson`: la unidad a la que pertenecen.
- `grammar.points[].status` es `visto`, `practicado`, `producido` o `repasado`.
- `grammar.errors[].step` es el índice en `ERR_INTERVALS` y `due` es el inicio del día en que toca el próximo repaso (timestamp en ms). `reviews` y `misses` cuentan repasos hechos y veces falladas.

Las copias antiguas se siguen pudiendo abrir: las tarjetas sin `book`/`lesson` se migran a **Student Book · A**, el grammar que no tenga `book` pasa a **Student Book** y sus errores sin `lesson` a la **lección A**. Si la copia no trae `grammar`, empieza vacío.

---

## Personalizar

Todo está en `triaje.html`. Las constantes están al principio del `<script>`:

| Constante | Valor | Qué controla |
|---|---|---|
| `BOOKS` | `{SB:'Student Book', WB:'Workbook'}` | Libros del selector (las opciones están en `#bookSel`) |
| `LESSONS` | `['A','B','C']` | Lecciones válidas del selector (las opciones están en `#lessonSel`) |
| `ACTIVE_CAP` | `15` | Máximo recomendado de tarjetas en ① antes del aviso |
| `CAPTURE_CAP` | `40` | Máximo recomendado de tarjetas en Inbox (fase de captura) antes del aviso |
| `SESSION_MS` | `20*60*1000` | Duración de la sesión en milisegundos |
| `STATUSES` / `STATUS_LABELS` | `visto`, `practicado`, `producido`, `repasado` | Estados del checklist de grammar |
| `ERR_INTERVALS` | `[1,3,7,14,30]` | Días entre repasos de cada error de grammar |
| `REVIEW_AFTER_H` | `48` | Horas que un punto debe estar en «Producido» para mostrar «Toca repaso» |
| `LS_KEY` | `'triaje-vocab-aef4-v1'` | Clave de `localStorage` |
| `PILE_META` | — | Títulos y descripciones de las columnas |

El repaso pasivo dura 5 minutos: está en `openReview` (`var left = 5*60;`).
Las tarjetas de ejemplo están en `seedTemplates()`.

No hay dependencias externas: CSS y JavaScript van embebidos en el mismo archivo.

---

## Solución de problemas

| Problema | Causa / solución |
|---|---|
| Al recargar se ha perdido lo que había | Tu navegador no conserva `localStorage` en `file://`. Usa **Guardar copia** antes de cerrar y **Abrir copia** al volver. |
| El aviso de los ejemplos no desaparece | Pulsa **Entendido**; se guarda en la sesión. Si recargas y vuelve a salir, es por el punto anterior. |
| El botón Exportar no descarga nada | No hay tarjetas en ① Activo. Clasifica alguna y escribe su frase. |
| El CSV abre raro en Excel | Está pensado para Anki; en Anki: Archivo → Importar → separador coma → 3 campos. |
| «Vaciar este File» ha borrado algo que quería | Pulsa **Deshacer** (Ctrl+Z) inmediatamente; si ya cerraste, recupera desde tu última copia. |
| El navegador pide confirmación al cerrar | Hay cambios sin guardar (`• sin guardar`). Guarda copia o acepta para salir. |
| El botón **Repasar** de errores está desactivado | No hay errores que toquen hoy: se activa cuando alguno llega a su fecha `due` (y se ve «Toca repaso» en naranja). |
| Cambio de Libro, File o Lección en Grammar y desaparecen puntos/errores | El checklist y el registro son por unidad (Libro · File · Lección): cambia los selectores de arriba para ver otra. |

---

## Licencia y créditos

- **Licencia**: MIT. Texto completo en [`LICENSE`](LICENSE).
- **Código**: autoría de **DeepSeek** (modelo DeepSeek V4.1 Flash), que lo escribió a partir de las instrucciones, decisiones y revisiones del autor.
- **Ideas, diseño, método y documentación**: © 2026 **NorvinR**. El concepto de Listriaje, el sistema de triaje (Inbox → ① Activo / ② Pasivo / ③ Descartar), el flujo de Grammar (checklist + registro de errores con repaso espaciado), la estructura, los textos y este manual son autoría del autor del proyecto.
- **Favicon y logo**: la flor de lis de la app **Listraductor**, del mismo autor.

---

## Estructura de la carpeta

```
triaje/
├── triaje.html        # la aplicación completa (un solo archivo)
├── PLAN-ESTUDIO.md    # plan de una sesión de estudio de 2 horas
├── README.md          # este documento (manual de la app)
└── LICENSE            # licencia MIT
```
