# Triaje de vocabulario

Pantalla de triaje para decidir qué vocabulario de un curso merece tarjeta y cuál no. Pensada para el vocabulario de *American English File* (2.ª ed., Level 4), pero sirve para cualquier lista de palabras: las unidades se llaman simplemente **File 1–10**.

Es un único archivo HTML autocontenido: **sin instalación, sin servidor, sin internet y sin cuentas**. Todo se guarda en el propio navegador.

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

Los atajos no se disparan mientras escribes en un campo de texto.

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
Borra todas las tarjetas del File actual (pide confirmación). Se puede deshacer con Ctrl+Z.

### Restaurar ejemplos
Vuelve a poner las 3 tarjetas de ejemplo en **Student Book · File 4 · Lección A**:

| Palabra | Columna | Contenido |
|---|---|---|
| nowhere in sight | ① | *When I got to the check-in desk, they were nowhere in sight.* — en ningún lado / sin rastro |
| long-term parking lot | ② | — |
| understanding (staff) | ③ | — |

No duplica: solo añade las que falten. Si estás en otro libro, File o lección, cambia a Student Book · File 4 · A para mostrarlas.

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
    ]
  }
}
```

- `book` es `SB` (Student Book) o `WB` (Workbook).
- `lesson` es `A`, `B` o `C`.
- `pile` es uno de `inbox`, `active`, `passive`, `discard`.
- `origin` es `VB`, `R` o `L`.

Las copias antiguas (sin `book` ni `lesson`) se siguen pudiendo abrir: sus tarjetas se migran a **Student Book · A**.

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

---

## Estructura de la carpeta

```
triaje/
├── triaje.html   # la aplicación completa (un solo archivo)
└── README.md     # este documento
```
