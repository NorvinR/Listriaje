(function(){
  'use strict';

  var API_URL = '/api/state/';
  var SYNC_DELAY = 400;
  var PILES = ['inbox','active','passive','discard'];
  var PILE_META = {
    inbox:   {label:'Inbox',       desc:'sin clasificar'},
    active:  {label:'① Activo',    desc:'lo produzco yo'},
    passive: {label:'② Pasivo',    desc:'solo reconocer'},
    discard: {label:'③ Descartar', desc:'fuera sin culpa'}
  };
  var ORIGINS = {VB:'Vocabulary Bank', R:'Reading', L:'Listening'};
  var BOOKS = {SB:'Student Book', WB:'Workbook'};
  var LESSONS = ['A','B','C'];
  var ACTIVE_CAP = 15;
  var CAPTURE_CAP = 40;
  var SESSION_MS = 20*60*1000;
  var STATUSES = ['visto','practicado','producido','repasado'];
  var STATUS_LABELS = {visto:'Visto', practicado:'Practicado', producido:'Producido', repasado:'Repasado'};
  var ERR_INTERVALS = [1,3,7,14,30];   // días entre repasos de un error
  var REVIEW_AFTER_H = 48;             // horas tras «Producido» para que toque el repaso
  var DAY = 24*60*60*1000;

  var $ = function(sel){ return document.querySelector(sel); };

  var state = emptyState();
  var undoStack = [];
  var selectedId = null;
  var serverRev = 0;
  var syncTimer = null;
  var syncInFlight = false;
  var syncPending = false;
  var syncStatus = 'saved'; // saved | saving | error
  var timerRemaining = SESSION_MS;
  var timerRunning = false;
  var timerHandle = null;
  var reviewHandle = null;

  /* ---------------- persistencia ---------------- */

  function uid(){
    return Date.now().toString(36) + Math.random().toString(36).slice(2,7);
  }

  function normalizeCard(c){
    if(PILES.indexOf(c.pile) === -1) c.pile = 'inbox';
    if(!BOOKS[c.book]) c.book = 'SB';
    if(!c.file) c.file = '4';
    if(LESSONS.indexOf(c.lesson) === -1) c.lesson = 'A';
    if(!c.sentence) c.sentence = '';
    if(!c.meaning) c.meaning = '';
    if(typeof c.translation !== 'string') c.translation = '';
    if(!Array.isArray(c.translationOptions)) c.translationOptions = [];
    if(!Array.isArray(c.translationSelected)) c.translationSelected = [];
    if(!Array.isArray(c.translationCustom)) c.translationCustom = [];
    if(typeof c.definition !== 'string') c.definition = '';
    if(typeof c.phonetic !== 'string') c.phonetic = '';
    if(!c.id) c.id = uid();
    return c;
  }

  function seedTemplates(){
    return [
      {book:'SB', file:'4', lesson:'A', word:'nowhere in sight', origin:'R', pile:'active',
       sentence:'When I got to the check-in desk, they were nowhere in sight.',
       meaning:'en ningún lado / sin rastro'},
      {book:'SB', file:'4', lesson:'A', word:'long-term parking lot', origin:'R', pile:'passive',
       sentence:'', meaning:''},
      {book:'SB', file:'4', lesson:'A', word:'understanding (staff)', origin:'R', pile:'discard',
       sentence:'', meaning:''}
    ];
  }

  function seedCards(){
    var now = Date.now();
    return seedTemplates().map(function(base){
      var c = Object.assign({}, base);
      c.id = uid();
      c.created = now;
      return c;
    });
  }

  /* ---------------- grammar: datos ---------------- */

  function dayStart(ts){
    var d = new Date(ts === undefined ? Date.now() : ts);
    d.setHours(0,0,0,0);
    return d.getTime();
  }
  function today(){
    return dayStart();
  }

  function normalizeGrammar(g){
    if(!g || typeof g !== 'object') g = {};
    if(!Array.isArray(g.points)) g.points = [];
    if(!Array.isArray(g.errors)) g.errors = [];

    g.points = g.points.filter(function(p){ return p && p.name; }).map(function(p){
      if(STATUSES.indexOf(p.status) === -1) p.status = 'visto';
      if(!BOOKS[p.book]) p.book = 'SB';
      if(LESSONS.indexOf(p.lesson) === -1) p.lesson = 'A';
      if(!p.file) p.file = '4';
      if(!p.id) p.id = uid();
      if(!p.created) p.created = Date.now();
      if(!p.updated) p.updated = p.created;
      return p;
    });

    g.errors = g.errors.filter(function(e){ return e && e.wrong && e.right; }).map(function(e){
      if(!e.file) e.file = '4';
      if(!BOOKS[e.book]) e.book = 'SB';
      if(LESSONS.indexOf(e.lesson) === -1) e.lesson = 'A';
      if(!e.why) e.why = '';
      if(!e.id) e.id = uid();
      if(typeof e.step !== 'number' || e.step < 0) e.step = 0;
      if(!e.due) e.due = today() + ERR_INTERVALS[0]*DAY;
      if(!e.created) e.created = Date.now();
      if(typeof e.reviews !== 'number') e.reviews = 0;
      if(typeof e.misses !== 'number') e.misses = 0;
      return e;
    });

    return g;
  }

  function seedGrammarTemplates(){
    var now = Date.now();
    return {
      points: [
        {book:'SB', file:'4', lesson:'A', name:'Past perfect continuous (narrative tenses)', status:'practicado', created:now, updated:now}
      ],
      errors: [
        {book:'SB', file:'4', lesson:'A', wrong:'When I arrived, they already checked in.',
         right:'When I arrived, they had already checked in.',
         why:'La acción anterior a otra pasada va en past perfect.',
         created:now, step:0, due:today() + ERR_INTERVALS[0]*DAY, reviews:0, misses:0}
      ]
    };
  }

  function seedGrammar(){
    var g = seedGrammarTemplates();
    g.points.forEach(function(p){ p.id = uid(); });
    g.errors.forEach(function(e){ e.id = uid(); });
    return g;
  }

  function restoreExamples(){
    var existing = state.cards.filter(function(c){ return c.file === '4'; })
      .map(function(c){ return c.word.toLowerCase(); });
    var missing = seedTemplates().filter(function(c){
      return existing.indexOf(c.word.toLowerCase()) === -1;
    });

    var gTpl = seedGrammarTemplates();
    var existingPoints = state.grammar.points.filter(function(p){ return p.file === '4'; })
      .map(function(p){ return ((p.book || 'SB') + '|' + p.lesson + '|' + p.name).toLowerCase(); });
    var missingPoints = gTpl.points.filter(function(p){
      return existingPoints.indexOf((p.book + '|' + p.lesson + '|' + p.name).toLowerCase()) === -1;
    });
    var existingErrors = state.grammar.errors.filter(function(e){ return e.file === '4'; })
      .map(function(e){ return ((e.book || 'SB') + '|' + (e.lesson || 'A') + '|' + e.wrong).toLowerCase(); });
    var missingErrors = gTpl.errors.filter(function(e){
      return existingErrors.indexOf((e.book + '|' + e.lesson + '|' + e.wrong).toLowerCase()) === -1;
    });

    state.book = 'SB';
    state.file = '4';
    state.lesson = 'A';
    bookSel.value = 'SB';
    fileSel.value = '4';
    lessonSel.value = 'A';

    if(!missing.length && !missingPoints.length && !missingErrors.length){
      selectedId = null;
      render();
      toast('Los ejemplos ya están en el File 4');
      return;
    }

    snapshot();
    var now = Date.now();
    missing.forEach(function(base){
      var c = Object.assign({}, base);
      c.id = uid();
      c.created = now;
      state.cards.push(c);
    });
    missingPoints.forEach(function(base){
      var p = Object.assign({}, base);
      p.id = uid();
      p.updated = now;
      state.grammar.points.push(p);
    });
    missingErrors.forEach(function(base){
      var e = Object.assign({}, base);
      e.id = uid();
      state.grammar.errors.push(e);
    });
    selectedId = null;
    save();
    render();
    toast('Ejemplos restaurados en el File 4');
  }

  /* ---------------- persistencia con la API de Django ---------------- */

  function emptyState(){
    return {book:'SB', file:'4', lesson:'A', origin:'R', intro:false, view:'vocab',
            cards:[], grammar:{points:[], errors:[]}};
  }

  function applyServerState(payload){
    if(!payload || typeof payload !== 'object') return;
    if(typeof payload.rev === 'number') serverRev = payload.rev;
    var prefs = payload.prefs || {};
    var cards = Array.isArray(payload.cards) ? payload.cards : [];
    cards.forEach(function(c){ normalizeCard(c); });
    state = {
      book: BOOKS[prefs.book] ? prefs.book : 'SB',
      file: prefs.file ? String(prefs.file) : '4',
      lesson: LESSONS.indexOf(prefs.lesson) !== -1 ? prefs.lesson : 'A',
      origin: ORIGINS[prefs.origin] ? prefs.origin : 'R',
      intro: !!prefs.intro,
      view: prefs.view === 'grammar' ? 'grammar' : 'vocab',
      cards: cards,
      grammar: normalizeGrammar(payload.grammar)
    };
  }

  function toPayload(){
    return {
      rev: serverRev,
      prefs: {book: state.book, file: String(state.file), lesson: state.lesson,
              origin: state.origin, view: state.view, intro: !!state.intro},
      cards: state.cards,
      grammar: state.grammar
    };
  }

  function getCookie(name){
    var m = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'));
    return m ? decodeURIComponent(m[1]) : '';
  }

  function loadFromServer(){
    return fetch(API_URL, {headers: {'Accept': 'application/json'}, cache: 'no-store'})
      .then(function(res){
        if(!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(function(payload){ applyServerState(payload); });
  }

  function afterServerState(){
    syncControls();
    applyView();
    paintTimer();
    paintSaved();
    render();
  }

  function scheduleSync(){
    if(syncTimer) clearTimeout(syncTimer);
    syncTimer = setTimeout(function(){ syncTimer = null; flushSync(); }, SYNC_DELAY);
  }

  function flushSync(keepalive){
    if(syncTimer){ clearTimeout(syncTimer); syncTimer = null; }
    if(syncInFlight){ syncPending = true; return; }
    syncInFlight = true;
    syncPending = false;
    syncStatus = 'saving';
    paintSaved();

    var opts = {
      method: 'POST',
      headers: {'Content-Type': 'application/json', 'X-CSRFToken': getCookie('csrftoken')},
      body: JSON.stringify(toPayload())
    };
    if(keepalive) opts.keepalive = true;

    fetch(API_URL, opts)
      .then(function(res){
        return res.json().catch(function(){ return {}; }).then(function(data){
          return {res: res, data: data};
        });
      })
      .then(function(r){
        syncInFlight = false;
        if(r.res.status === 409 && r.data && r.data.state){
          syncPending = false;
          applyServerState(r.data.state);
          syncStatus = 'saved';
          afterServerState();
          toast('Se cambió en otra pestaña: estado recargado');
          return;
        }
        if(!r.res.ok){
          throw new Error(r.data && r.data.error ? r.data.error : ('HTTP ' + r.res.status));
        }
        if(typeof r.data.rev === 'number') serverRev = r.data.rev;
        syncStatus = 'saved';
        paintSaved();
        if(syncPending){
          syncPending = false;
          flushSync();
        }
      })
      .catch(function(err){
        syncInFlight = false;
        syncStatus = 'error';
        paintSaved();
        toast('No se pudo guardar: ' + (err && err.message ? err.message : 'error de conexión'));
      });
  }

  function save(track){
    syncStatus = 'saving';
    paintSaved();
    scheduleSync();
  }

  function paintSaved(){
    var chip = $('#chipSaved');
    if(!chip) return;
    if(syncStatus === 'error'){
      chip.textContent = '⚠ Error al guardar';
      chip.classList.add('warn');
      chip.title = 'No se pudo guardar en el servidor. Haz clic para reintentar.';
    }else if(syncStatus === 'saving'){
      chip.textContent = 'Guardando…';
      chip.classList.remove('warn');
      chip.title = 'Guardando en la base de datos…';
    }else{
      chip.textContent = '✓ Guardado';
      chip.classList.remove('warn');
      chip.title = 'Todo guardado en la base de datos (SQLite).';
    }
  }

  function downloadBackup(){
    var payload = {app:'triaje-vocab', version:1, exportedAt:new Date().toISOString(), state:state};
    var blob = new Blob([JSON.stringify(payload, null, 1)], {type:'application/json'});
    var a = el('a', {href:URL.createObjectURL(blob), download:'triaje-copia.json'});
    document.body.append(a);
    a.click();
    setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 1200);
    toast('Copia guardada en Descargas');
  }

  function importBackup(file){
    var reader = new FileReader();
    reader.onload = function(){
      var raw;
      try{ raw = JSON.parse(reader.result); }catch(e){ toast('Esa copia no se puede leer'); return; }
      var incoming = (raw && raw.state) ? raw.state : raw;
      if(!incoming || !Array.isArray(incoming.cards)){ toast('El archivo no tiene el formato de copia'); return; }
      if(!window.confirm('¿Reemplazar la sesión actual por la copia (' + incoming.cards.length + ' tarjetas)?')) return;

      snapshot();
      incoming.cards.forEach(function(c){ normalizeCard(c); });
      state.cards = incoming.cards;
      state.grammar = normalizeGrammar(incoming.grammar);
      if(incoming.file) state.file = incoming.file;
      state.book = BOOKS[incoming.book] ? incoming.book : 'SB';
      state.lesson = LESSONS.indexOf(incoming.lesson) !== -1 ? incoming.lesson : 'A';
      state.origin = incoming.origin || state.origin;
      state.intro = false;
      state.view = incoming.view === 'grammar' ? 'grammar' : 'vocab';
      bookSel.value = state.book;
      fileSel.value = state.file;
      lessonSel.value = state.lesson;
      applyView();
      paintOrigin();
      selectedId = null;
      save();
      render();
      toast('Copia cargada: ' + state.cards.length + ' tarjetas');
    };
    reader.onerror = function(){ toast('No pude leer el archivo'); };
    reader.readAsText(file);
  }

  function snapshot(){
    undoStack.push(JSON.stringify({cards:state.cards, grammar:state.grammar}));
    if(undoStack.length > 50) undoStack.shift();
  }

  /* ---------------- utilidades ---------------- */

  function el(tag, attrs, kids){
    var n = document.createElement(tag);
    attrs = attrs || {};
    Object.keys(attrs).forEach(function(k){
      var v = attrs[k];
      if(k === 'class') n.className = v;
      else if(k === 'text') n.textContent = v;
      else if(k.indexOf('on') === 0) n[k] = v;
      else n.setAttribute(k, v);
    });
    (kids || []).forEach(function(kid){
      if(kid === null || kid === undefined) return;
      n.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
    });
    return n;
  }

  var toastEl = $('#toast'), toastTimer = null;
  function toast(msg){
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function(){ toastEl.classList.remove('show'); }, 2200);
  }

  function byId(id){
    for(var i=0;i<state.cards.length;i++) if(state.cards[i].id === id) return state.cards[i];
    return null;
  }

  function fileCards(){
    return state.cards.filter(function(c){ return c.file === state.file; });
  }

  function currentCards(){
    return fileCards().filter(function(c){
      return c.book === state.book && c.lesson === state.lesson;
    });
  }

  /* ---------------- render ---------------- */

  function matches(c, q){
    if(!q) return true;
    var hay = (c.word + ' ' + (c.sentence||'') + ' ' + (c.meaning||'')).toLowerCase();
    return hay.indexOf(q) !== -1;
  }

  function render(){
    var q = ($('#search').value || '').trim().toLowerCase();
    var cards = currentCards();      // tablero actual: libro + File + lección
    var whole = fileCards();         // el File completo (todos los libros y lecciones)

    var inboxInFile = whole.filter(function(c){ return c.pile === 'inbox'; }).length;
    var activeInFile = whole.filter(function(c){ return c.pile === 'active'; }).length;
    var inboxHot = inboxInFile > CAPTURE_CAP;

    PILES.forEach(function(pile){
      var body = document.querySelector('[data-drop="' + pile + '"]');
      body.innerHTML = '';
      var all = cards.filter(function(c){ return c.pile === pile; });
      var list = all.filter(function(c){ return matches(c, q); });

      if(pile === 'inbox' && inboxHot){
        body.append(el('div', {class:'col-note', text:'El File ' + state.file + ' tiene ' + inboxInFile + ' en Inbox entre libros y lecciones (máx. recomendado ' + CAPTURE_CAP + '). Para de capturar y tria lo que hay.'}));
      }

      if(!list.length){
        var msg = q ? 'Sin coincidencias aquí.' :
          (pile === 'inbox' ? 'Captura aquí lo que te llame la atención mientras estudias el File. Déjalo en Inbox: clasificar (1 · 2 · 3) es para el triaje final.' :
           pile === 'active' ? 'Las palabras que querrías usar tú. Máximo 15.' :
           pile === 'passive' ? 'Las que reconoces pero no producirías. Para el repaso de 5 min.' :
           'Raras, de registro raro o que no volverás a ver. Aquí no pasa nada.');
        body.append(el('div', {class:'empty', text:msg}));
      }else{
        list.forEach(function(c){ body.append(cardEl(c)); });
      }

      var counter = document.querySelector('[data-count="' + pile + '"]');
      counter.textContent = all.length;
      var hot = (pile === 'active' && activeInFile > ACTIVE_CAP) || (pile === 'inbox' && inboxHot);
      counter.classList.toggle('hot', hot);
      if(pile === 'inbox') counter.title = 'En el File ' + state.file + ': ' + inboxInFile + ' en Inbox (máx. recomendado ' + CAPTURE_CAP + ')';
      else if(pile === 'active') counter.title = 'En el File ' + state.file + ': ' + activeInFile + ' activos (máx. recomendado ' + ACTIVE_CAP + ')';
    });

    var triaged = whole.filter(function(c){ return c.pile !== 'inbox'; }).length;
    $('#chipTriaged').innerHTML = 'Triados <b>' + triaged + '/' + whole.length + '</b>';
    $('#chipTriaged').title = 'Triados = tarjetas ya clasificadas (fuera de Inbox) / total de tarjetas del File ' + state.file + ' completo (todos los libros y lecciones).';

    var chip = $('#chipActive');
    chip.innerHTML = 'Activos <b>' + activeInFile + '/' + ACTIVE_CAP + '</b>';
    chip.classList.toggle('warn', activeInFile > ACTIVE_CAP);
    chip.title = activeInFile > ACTIVE_CAP
      ? 'El File ' + state.file + ' tiene ' + activeInFile + ' activos: estás tarjeteando de más.'
      : 'Activos en el File ' + state.file + ' (todos los libros y lecciones)';

    renderGrammar();
  }

  /* ---------------- grammar: vista ---------------- */

  function findPoint(id){
    for(var i=0;i<state.grammar.points.length;i++) if(state.grammar.points[i].id === id) return state.grammar.points[i];
    return null;
  }

  function errDue(e){
    var days = Math.round((dayStart(e.due) - today()) / DAY);
    if(days <= 0) return {hot:true, text:'Toca repaso'};
    if(days === 1) return {hot:false, text:'Mañana'};
    return {hot:false, text:'En ' + days + ' días'};
  }

  function pointEl(p){
    var card = el('div', {class:'gpoint s-' + p.status});
    var del = el('button', {class:'x', text:'×', title:'Quitar punto'});
    del.addEventListener('click', function(){ removePoint(p.id); });

    var top = el('div', {class:'gp-top'}, [
      el('span', {class:'gp-lesson', text:p.lesson, title:'Lección ' + p.lesson}),
      el('span', {class:'gp-name', text:p.name})
    ]);

    var since = Date.now() - (p.updated || p.created || Date.now());
    if(p.status === 'producido' && since >= REVIEW_AFTER_H*3600*1000){
      top.append(el('span', {class:'gp-due', text:'Toca repaso', title:'Producido hace más de ' + REVIEW_AFTER_H + ' h: haz la hoja en blanco y márcalo como Repasado.'}));
    }
    top.append(del);
    card.append(top);

    var steps = el('div', {class:'steps'});
    var current = STATUSES.indexOf(p.status);
    STATUSES.forEach(function(s, i){
      var st = el('button', {type:'button',
        class:'step' + (i === current ? ' on' : '') + (i < current ? ' past' : ''),
        text:STATUS_LABELS[s], 'data-s':s});
      st.addEventListener('click', function(){ setPointStatus(p.id, s); });
      steps.append(st);
    });
    card.append(steps);
    return card;
  }

  function errEl(e){
    var card = el('div', {class:'gerr'});
    var del = el('button', {class:'x', text:'×', title:'Quitar error'});
    del.addEventListener('click', function(){ removeError(e.id); });

    var due = errDue(e);
    card.append(
      el('div', {class:'ge-wrong', text:e.wrong}),
      el('div', {class:'ge-right', text:e.right})
    );
    if(e.why) card.append(el('div', {class:'ge-why', text:e.why}));
    card.append(el('div', {class:'ge-meta'}, [
      el('span', {class:'due' + (due.hot ? ' hot' : ''), text:due.text,
                  title:'Repasos hechos: ' + (e.reviews||0) + ' · fallado: ' + (e.misses||0)}),
      del
    ]));
    return card;
  }

  function renderGrammar(){
    var file = state.file;
    var wholePts = state.grammar.points.filter(function(p){ return p.file === file; });
    var wholeErrs = state.grammar.errors.filter(function(e){ return e.file === file; });

    // tablero actual: Libro + File + lección
    var pts = wholePts.filter(function(p){ return (p.book || 'SB') === state.book && p.lesson === state.lesson; });
    var errs = wholeErrs.filter(function(e){ return (e.book || 'SB') === state.book && (e.lesson || 'A') === state.lesson; });

    var gPoints = $('#gPoints');
    gPoints.innerHTML = '';
    if(!pts.length){
      gPoints.append(el('div', {class:'empty', text:'Añade aquí los puntos del Grammar Bank de esta unidad (Libro · File · Lección). Cada uno avanza: Visto → Practicado → Producido → Repasado.'}));
    }else{
      pts.slice().sort(function(a,b){ return (a.created||0) - (b.created||0); })
        .forEach(function(p){ gPoints.append(pointEl(p)); });
    }
    var pc = document.querySelector('[data-gcount="points"]');
    if(pc) pc.textContent = pts.length;

    var gErrors = $('#gErrors');
    gErrors.innerHTML = '';
    if(!errs.length){
      gErrors.append(el('div', {class:'empty', text:'Anota aquí tus fallos reales de esta unidad: lo que escribiste o dijiste, lo correcto y por qué. Cada uno entra en repaso a los 1, 3, 7, 14 y 30 días.'}));
    }else{
      errs.slice().sort(function(a,b){ return (a.due||0) - (b.due||0); })
        .forEach(function(e){ gErrors.append(errEl(e)); });
    }

    var dueToday = wholeErrs.filter(function(e){ return (e.due || 0) <= today(); });
    var produced = wholePts.filter(function(p){ return p.status === 'producido' || p.status === 'repasado'; }).length;

    var gfl = $('#gFileLabel');
    if(gfl) gfl.textContent = BOOKS[state.book] + ' · File ' + file + ' · Lección ' + state.lesson;

    var cp = $('#gChipPoints');
    if(cp){
      cp.innerHTML = 'Producidos <b>' + produced + '/' + wholePts.length + '</b>';
      cp.title = 'Puntos del checklist del File ' + file + ' completo (todos los libros y lecciones) marcados como Producido o Repasado / total.';
    }
    var cd = $('#gChipDue');
    if(cd){
      cd.innerHTML = 'Errores para hoy <b>' + dueToday.length + '</b>';
      cd.title = 'Errores del File ' + file + ' completo (todos los libros y lecciones) a los que les toca repaso hoy.';
      cd.classList.toggle('warn', dueToday.length > 0);
    }
    var rb = $('#reviewErrorsBtn');
    if(rb){
      rb.textContent = 'Repasar (' + dueToday.length + ')';
      rb.disabled = dueToday.length === 0;
    }
  }

  function addPoint(){
    var nameEl = $('#pointName');
    var name = (nameEl.value || '').trim();
    if(!name){ nameEl.focus(); toast('Escribe el nombre del punto de gramática'); return; }

    var dup = state.grammar.points.filter(function(p){
      return (p.book || 'SB') === state.book && p.file === state.file && p.lesson === state.lesson &&
             p.name.toLowerCase() === name.toLowerCase();
    })[0];
    if(dup){ toast('Ese punto ya está en esta unidad (' + BOOKS[state.book] + ' · ' + state.file + state.lesson + ')'); return; }

    snapshot();
    var now = Date.now();
    state.grammar.points.push({id:uid(), book:state.book, file:state.file, lesson:state.lesson, name:name,
                               status:'visto', created:now, updated:now});
    save();
    nameEl.value = '';
    renderGrammar();
    nameEl.focus();
  }

  function setPointStatus(id, status){
    var p = findPoint(id);
    if(!p || p.status === status) return;
    snapshot();
    p.status = status;
    p.updated = Date.now();
    save();
    renderGrammar();
  }

  function removePoint(id){
    snapshot();
    state.grammar.points = state.grammar.points.filter(function(p){ return p.id !== id; });
    save();
    renderGrammar();
    toast('Punto quitado — Ctrl+Z para recuperarlo');
  }

  function addError(){
    var wrong = $('#errWrong'), right = $('#errRight'), why = $('#errWhy');
    var w = (wrong.value || '').trim(), r = (right.value || '').trim(), y = (why.value || '').trim();
    if(!w || !r){
      toast('Escribe lo incorrecto y lo correcto');
      (w ? right : wrong).focus();
      return;
    }
    snapshot();
    var now = Date.now();
    state.grammar.errors.push({id:uid(), book:state.book, file:state.file, lesson:state.lesson,
                               wrong:w, right:r, why:y,
                               created:now, step:0, due:today() + ERR_INTERVALS[0]*DAY, reviews:0, misses:0});
    save();
    wrong.value = ''; right.value = ''; why.value = '';
    renderGrammar();
    wrong.focus();
    toast('Error añadido: primer repaso mañana');
  }

  function removeError(id){
    snapshot();
    state.grammar.errors = state.grammar.errors.filter(function(e){ return e.id !== id; });
    save();
    renderGrammar();
    toast('Error quitado — Ctrl+Z para recuperarlo');
  }

  function openErrorReview(){
    var file = state.file;
    var due = state.grammar.errors.filter(function(e){ return e.file === file && (e.due || 0) <= today(); });
    if(!due.length){ toast('No hay errores para repasar hoy'); return; }

    var queue = shuffle(due.slice());
    snapshot();
    var m = openModal('Repaso de errores');
    var index = 0, good = 0, bad = 0;

    var stage = el('div', {class:'review-card err-review'});
    var row = el('div', {class:'row'});
    var progress = el('p', {class:'note', text:''});
    m.body.append(stage, row, progress);

    function finish(){
      stage.innerHTML = '';
      stage.append(
        el('div', {class:'review-word', text:'Fin del repaso'}),
        el('div', {class:'review-meta', text:'Repasados ' + queue.length + ' · lo tenías ' + good + ' · otra vez ' + bad})
      );
      progress.textContent = 'Los fallados vuelven mañana; los acertados se espacian (3, 7, 14 y 30 días).';
      row.innerHTML = '';
      var close = el('button', {class:'btn primary', text:'Cerrar'});
      close.addEventListener('click', function(){ renderGrammar(); closeModal(); });
      row.append(close);
      renderGrammar();
    }

    function grade(e, ok){
      if(ok){
        e.step = Math.min((e.step||0) + 1, ERR_INTERVALS.length - 1);
        good++;
      }else{
        e.step = 0;
        e.misses = (e.misses||0) + 1;
        bad++;
      }
      e.due = today() + ERR_INTERVALS[e.step]*DAY;
      e.reviews = (e.reviews||0) + 1;
      e.lastReview = Date.now();
      save();
      index++;
      paint();
    }

    function paint(){
      if(index >= queue.length){ finish(); return; }
      var e = queue[index];
      stage.innerHTML = '';
      stage.append(
        el('div', {class:'err-label', text:'Lo que escribí o dije'}),
        el('div', {class:'review-word', text:e.wrong})
      );
      progress.textContent = (index + 1) + ' / ' + queue.length + ' · lo tenía ' + good + ' · otra vez ' + bad;
      row.innerHTML = '';

      var see = el('button', {class:'btn primary', text:'Ver corrección'});
      see.addEventListener('click', function(){
        var box = el('div', {class:'err-reveal'}, [
          el('div', {class:'err-label', text:'Lo correcto'}),
          el('div', {class:'review-word err-right', text:e.right})
        ]);
        if(e.why) box.append(el('div', {class:'err-why', text:e.why}));
        stage.append(box);
        row.innerHTML = '';

        var ok = el('button', {class:'btn ok', text:'Lo tenía'});
        ok.addEventListener('click', function(){ grade(e, true); });
        var no = el('button', {class:'btn no', text:'Otra vez'});
        no.addEventListener('click', function(){ grade(e, false); });
        row.append(ok, no);
      });
      row.append(see);
    }

    paint();
  }

  /* ---------------- vistas ---------------- */

  function applyView(){
    var isG = state.view === 'grammar';
    document.body.classList.toggle('view-grammar', isG);
    document.body.classList.toggle('view-vocab', !isG);
    Array.prototype.forEach.call($('#viewTabs').children, function(b){
      b.classList.toggle('on', b.getAttribute('data-view') === state.view);
    });
    Array.prototype.forEach.call(document.querySelectorAll('.vocab-dim'), function(n){
      n.setAttribute('aria-disabled', isG ? 'true' : 'false');
      if(n.id === 'timerBox'){
        n.title = isG ? 'El temporizador solo se usa en Vocabulario' : '';
      }
    });
  }

  function setView(v){
    state.view = v === 'grammar' ? 'grammar' : 'vocab';
    applyView();
    save();
    render();
  }

  function cardEl(c){
    var card = el('article', {class:'card pile-' + c.pile, draggable:'true', 'data-id':c.id});
    if(c.id === selectedId) card.classList.add('sel');

    var badge = el('span', {class:'badge ' + c.origin, text:c.origin, title:ORIGINS[c.origin] || ''});
    var del = el('button', {class:'x', text:'×', title:'Quitar tarjeta'});
    del.addEventListener('click', function(e){ e.stopPropagation(); removeCard(c.id); });

    card.append(el('div', {class:'card-top'}, [
      el('div', {class:'word', text:c.word}),
      badge,
      del
    ]));

    // Diccionario: transcripción fonética, traducciones (pulsables y propias) y definición en inglés
    var hasOptions = Array.isArray(c.translationOptions) && c.translationOptions.length > 0;
    var hasDict = !!(c.phonetic || c.translation || c.definition || hasOptions);
    if(c._lookup){
      card.append(el('div', {class:'dict dict-loading', text:'buscando en el diccionario…'}));
    }else{
      var dict = el('div', {class:'dict'});
      var dictLine = el('div', {class:'dict-line'});
      if(c.phonetic) dictLine.append(el('span', {class:'dict-ipa', text:c.phonetic}));
      if(c.translation && !hasOptions) dictLine.append(el('span', {class:'dict-tr', text:c.translation}));
      if(hasDict){
        var refreshBtn = el('button', {type:'button', class:'dict-refresh', text:'↻', title:'Volver a consultar el diccionario', 'aria-label':'Volver a consultar el diccionario'});
        refreshBtn.addEventListener('click', function(e){ e.stopPropagation(); lookupForCard(c.id); });
        dictLine.append(refreshBtn);
      }
      if(dictLine.childNodes.length) dict.append(dictLine);

      var optsBox = el('div', {class:'dict-opts', role:'group', 'aria-label':'Traducciones al español (clic para marcar o quitar)'});
      (c.translationOptions || []).forEach(function(opt){
        var on = (c.translationSelected || []).indexOf(opt) !== -1;
        var isCustom = (c.translationCustom || []).indexOf(opt) !== -1;
        var pill = el('button', {type:'button', class:'tr-opt' + (on ? ' on' : ''), text:opt,
                                 'aria-pressed': on ? 'true' : 'false',
                                 title: on ? 'Quitar esta traducción' : 'Usar esta traducción'});
        pill.addEventListener('click', function(e){ e.stopPropagation(); toggleTranslation(c.id, opt); });
        if(isCustom){
          var wrap = el('span', {class:'tr-wrap' + (on ? ' on' : '')}, [pill]);
          var ed = el('button', {type:'button', class:'tr-edit', text:'✎', title:'Editar esta traducción propia', 'aria-label':'Editar traducción propia: ' + opt});
          ed.addEventListener('click', function(e){ e.stopPropagation(); startEditTranslation(c.id, opt, wrap); });
          var rm = el('button', {type:'button', class:'tr-x', text:'×', title:'Quitar esta traducción propia', 'aria-label':'Quitar traducción propia: ' + opt});
          rm.addEventListener('click', function(e){ e.stopPropagation(); removeCustomTranslation(c.id, opt); });
          wrap.append(ed, rm);
          optsBox.append(wrap);
        }else{
          optsBox.append(pill);
        }
      });
      var addPill = el('button', {type:'button', class:'tr-opt tr-add', text:'＋ traducción', title:'Añadir una traducción tuya'});
      addPill.addEventListener('click', function(e){ e.stopPropagation(); startAddTranslation(c.id, addPill); });
      optsBox.append(addPill);
      dict.append(optsBox);

      if(c.definition) dict.append(el('div', {class:'dict-def', text:c.definition, title:c.definition}));
      card.append(dict);

      if(!hasDict){
        var lookupBtn = el('button', {type:'button', class:'dict-btn', text:'Buscar datos en el diccionario'});
        lookupBtn.addEventListener('click', function(e){ e.stopPropagation(); lookupForCard(c.id); });
        card.append(lookupBtn);
      }
    }

    if(c.pile === 'active'){
      var sentence = el('textarea', {class:'inp', rows:'2', placeholder:'Mi frase, con la expresión dentro…'});
      sentence.value = c.sentence || '';
      sentence.addEventListener('input', function(){ c.sentence = sentence.value; save(); });
      sentence.addEventListener('click', function(e){ e.stopPropagation(); });
      sentence.addEventListener('keydown', function(e){ e.stopPropagation(); });

      var meaning = el('input', {class:'inp', placeholder:'Significado / traducción (opcional)'});
      meaning.value = c.meaning || '';
      meaning.addEventListener('input', function(){ c.meaning = meaning.value; save(); });
      meaning.addEventListener('click', function(e){ e.stopPropagation(); });
      meaning.addEventListener('keydown', function(e){ e.stopPropagation(); });

      card.append(sentence, meaning);
    }else if(c.pile === 'inbox'){
      card.append(el('div', {class:'hint', text:'pulsa 1 · 2 · 3 para clasificar'}));
    }

    card.addEventListener('click', function(){ select(c.id); });
    card.addEventListener('dragstart', function(e){
      e.dataTransfer.setData('text/plain', c.id);
      e.dataTransfer.effectAllowed = 'move';
      card.classList.add('drag');
    });
    card.addEventListener('dragend', function(){ card.classList.remove('drag'); });

    return card;
  }

  function select(id){
    selectedId = id;
    render();
  }

  /* ---------------- acciones ---------------- */

  function addCard(){
    var input = $('#wordInput');
    var word = (input.value || '').trim();
    if(!word){ input.focus(); return; }

    var dup = currentCards().filter(function(c){
      return c.word.toLowerCase() === word.toLowerCase();
    })[0];
    if(dup){ toast('Ya está en esta unidad (' + PILE_META[dup.pile].label + ')'); select(dup.id); input.select(); return; }

    snapshot();
    var card = {id:uid(), book:state.book, file:state.file, lesson:state.lesson, word:word,
                origin:state.origin, pile:'inbox', sentence:'', meaning:'',
                translation:'', definition:'', phonetic:'', created:Date.now()};
    state.cards.push(card);
    save();
    input.value = '';
    selectedId = card.id;
    render();
    input.focus();
    lookupForCard(card.id);
  }

  /* ---------------- diccionario (traducción automática) ---------------- */

  function lookupForCard(id){
    var c = byId(id);
    if(!c) return;
    if(c._lookup) return;
    c._lookup = true;
    render();

    fetch('/api/lookup/?q=' + encodeURIComponent(c.word), {headers: {'Accept': 'application/json'}})
      .then(function(res){
        if(!res.ok) throw new Error('HTTP ' + res.status);
        return res.json();
      })
      .then(function(data){
        var card = byId(id);
        if(!card) return;
        delete card._lookup;
        if(data && data.found){
          var dictOpts = Array.isArray(data.translations) ? data.translations.slice(0, 20) : [];
          var custom = Array.isArray(card.translationCustom) ? card.translationCustom.slice() : [];
          var opts = dictOpts.slice();
          custom.forEach(function(t){ if(opts.indexOf(t) === -1) opts.push(t); });

          var prevSel = Array.isArray(card.translationSelected) ? card.translationSelected.slice() : [];
          var oldTr = card.translation || '';
          card.translationOptions = opts;
          card.definition = data.definition || '';
          card.phonetic = data.phonetic || '';

          var selected = [];
          if(prevSel.length){
            selected = opts.filter(function(o){ return prevSel.indexOf(o) !== -1; });
          }
          if(!selected.length && opts.length){
            selected = [opts[0]];
          }
          card.translationSelected = selected;
          card.translation = selected.length ? selected.join(', ') : (opts.length ? '' : (data.translation || ''));
          if(!card.meaning){
            if(card.translation) card.meaning = card.translation;
          }else if(card.meaning === oldTr){
            card.meaning = card.translation;
          }
          save();
        }
        render();
      })
      .catch(function(){
        var card = byId(id);
        if(card){ delete card._lookup; render(); }
      });
  }

  function startAddTranslation(id, btn){
    var input = el('input', {type:'text', class:'tr-input', placeholder:'Tu traducción…', maxlength:'200', 'aria-label':'Nueva traducción al español'});
    btn.replaceWith(input);
    input.focus();
    var done = false;
    function finish(commit){
      if(done) return;
      done = true;
      if(commit) addCustomTranslation(id, input.value);
      else render();
    }
    input.addEventListener('keydown', function(e){
      e.stopPropagation();
      if(e.key === 'Enter'){ e.preventDefault(); finish(true); }
      if(e.key === 'Escape'){ e.preventDefault(); finish(false); }
    });
    input.addEventListener('blur', function(){ finish(true); });
    input.addEventListener('click', function(e){ e.stopPropagation(); });
  }

  function startEditTranslation(id, option, wrap){
    var input = el('input', {type:'text', class:'tr-input', placeholder:'Editar traducción…', maxlength:'200', 'aria-label':'Editar traducción al español'});
    input.value = option;
    wrap.replaceWith(input);
    input.focus();
    input.select();
    var done = false;
    function finish(commit){
      if(done) return;
      done = true;
      if(commit) editCustomTranslation(id, option, input.value);
      else render();
    }
    input.addEventListener('keydown', function(e){
      e.stopPropagation();
      if(e.key === 'Enter'){ e.preventDefault(); finish(true); }
      if(e.key === 'Escape'){ e.preventDefault(); finish(false); }
    });
    input.addEventListener('blur', function(){ finish(true); });
    input.addEventListener('click', function(e){ e.stopPropagation(); });
  }

  function editCustomTranslation(id, oldText, raw){
    var c = byId(id);
    if(!c) return;
    var newText = String(raw || '').replace(/\s+/g, ' ').trim().slice(0, 200);
    if(!newText || newText === oldText){ render(); return; }

    var opts = Array.isArray(c.translationOptions) ? c.translationOptions.slice() : [];
    var custom = Array.isArray(c.translationCustom) ? c.translationCustom.slice() : [];
    var selected = Array.isArray(c.translationSelected) ? c.translationSelected.slice() : [];
    var optIdx = opts.indexOf(oldText);
    if(optIdx === -1){ render(); return; }
    var customIdx = custom.indexOf(oldText);
    var wasSelected = selected.indexOf(oldText) !== -1;

    opts.splice(optIdx, 1);
    if(customIdx !== -1) custom.splice(customIdx, 1);
    selected = selected.filter(function(o){ return o !== oldText; });

    if(opts.indexOf(newText) === -1){
      opts.splice(optIdx, 0, newText);
      custom.splice(customIdx !== -1 ? customIdx : custom.length, 0, newText);
    }
    if(wasSelected && selected.indexOf(newText) === -1) selected.push(newText);

    var oldTr = c.translation || '';
    c.translationOptions = opts;
    c.translationCustom = custom;
    c.translationSelected = opts.filter(function(o){ return selected.indexOf(o) !== -1; });
    c.translation = c.translationSelected.join(', ');
    if(!c.meaning) c.meaning = c.translation;
    else if(c.meaning === oldTr) c.meaning = c.translation;
    save();
    render();
  }

  function addCustomTranslation(id, raw){
    var text = String(raw || '').trim().slice(0, 200);
    var c = byId(id);
    if(!c) return;
    if(!text){ render(); return; }

    var opts = Array.isArray(c.translationOptions) ? c.translationOptions.slice() : [];
    var custom = Array.isArray(c.translationCustom) ? c.translationCustom.slice() : [];
    var selected = Array.isArray(c.translationSelected) ? c.translationSelected.slice() : [];
    if(opts.indexOf(text) === -1){
      opts.push(text);
      if(custom.indexOf(text) === -1) custom.push(text);
    }
    if(selected.indexOf(text) === -1) selected.push(text);

    var oldTr = c.translation || '';
    c.translationOptions = opts;
    c.translationCustom = custom;
    c.translationSelected = opts.filter(function(o){ return selected.indexOf(o) !== -1; });
    c.translation = c.translationSelected.join(', ');
    if(!c.meaning) c.meaning = c.translation;
    else if(c.meaning === oldTr) c.meaning = c.translation;
    save();
    render();
  }

  function removeCustomTranslation(id, option){
    var c = byId(id);
    if(!c) return;
    var oldTr = c.translation || '';
    c.translationOptions = (Array.isArray(c.translationOptions) ? c.translationOptions : [])
      .filter(function(o){ return o !== option; });
    c.translationCustom = (Array.isArray(c.translationCustom) ? c.translationCustom : [])
      .filter(function(o){ return o !== option; });
    c.translationSelected = (Array.isArray(c.translationSelected) ? c.translationSelected : [])
      .filter(function(o){ return o !== option; });
    c.translation = c.translationSelected.join(', ');
    if(!c.meaning) c.meaning = c.translation;
    else if(c.meaning === oldTr) c.meaning = c.translation;
    save();
    render();
  }

  function toggleTranslation(id, option){
    var c = byId(id);
    if(!c) return;
    var selected = Array.isArray(c.translationSelected) ? c.translationSelected.slice() : [];
    var idx = selected.indexOf(option);
    if(idx === -1) selected.push(option); else selected.splice(idx, 1);
    if(Array.isArray(c.translationOptions)){
      selected = c.translationOptions.filter(function(o){ return selected.indexOf(o) !== -1; });
    }
    var oldTr = c.translation || '';
    c.translationSelected = selected;
    c.translation = selected.join(', ');
    if(!c.meaning) c.meaning = c.translation;
    else if(c.meaning === oldTr) c.meaning = c.translation;
    save();
    render();
  }

  function moveCard(id, pile){
    var c = byId(id);
    if(!c || c.pile === pile) return;
    snapshot();
    c.pile = pile;
    save();
    selectedId = id;
    render();
  }

  function removeCard(id){
    var c = byId(id);
    if(!c) return;
    snapshot();
    state.cards = state.cards.filter(function(x){ return x.id !== id; });
    if(selectedId === id) selectedId = null;
    save();
    render();
    toast('Fuera — Ctrl+Z para recuperarla');
  }

  function undo(){
    if(!undoStack.length){ toast('Nada que deshacer'); return; }
    var prev = JSON.parse(undoStack.pop());
    if(prev && Array.isArray(prev.cards)){
      state.cards = prev.cards;
      if(prev.grammar) state.grammar = prev.grammar;
    }else{
      state.cards = prev; // compatibilidad con instantáneas antiguas
    }
    save();
    render();
    toast('Deshecho');
  }

  /* ---------------- temporizador ---------------- */

  function fmt(ms){
    var s = Math.max(0, Math.ceil(ms/1000));
    var m = Math.floor(s/60);
    var r = s % 60;
    return (m < 10 ? '0' : '') + m + ':' + (r < 10 ? '0' : '') + r;
  }

  function paintTimer(){
    $('#timerText').textContent = fmt(timerRemaining);
    var box = $('#timerBox');
    box.classList.toggle('running', timerRunning);
    box.classList.toggle('done', timerRemaining <= 0);
    $('#timerToggle').textContent = timerRunning ? '❚❚' : '▶';
  }

  function tickTimer(){
    if(timerRemaining > 0){
      timerRemaining -= 1000;
      if(timerRemaining <= 0){
        timerRemaining = 0;
        stopTimer();
        beep();
        toast('⏰ 20 minutos. Para aquí, aunque queden palabras.');
      }
      paintTimer();
    }
  }

  function startTimer(){
    if(timerRemaining <= 0) timerRemaining = SESSION_MS;
    if(timerRunning) return;
    timerRunning = true;
    timerHandle = setInterval(tickTimer, 1000);
    paintTimer();
  }

  function stopTimer(){
    timerRunning = false;
    clearInterval(timerHandle);
    paintTimer();
  }

  function beep(){
    try{
      var Ctx = window.AudioContext || window.webkitAudioContext;
      if(!Ctx) return;
      var ctx = new Ctx();
      var osc = ctx.createOscillator();
      var gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.value = 660;
      gain.gain.value = 0.07;
      osc.connect(gain); gain.connect(ctx.destination);
      osc.start();
      setTimeout(function(){ osc.stop(); try{ ctx.close(); }catch(e){} }, 420);
    }catch(e){}
  }

  /* ---------------- modal ---------------- */

  function openModal(title){
    $('#mTitle').textContent = title;
    var body = $('#mBody'), foot = $('#mFoot');
    body.innerHTML = ''; foot.innerHTML = '';
    $('#overlay').hidden = false;
    return {body:body, foot:foot};
  }

  function closeModal(){
    $('#overlay').hidden = true;
    clearInterval(reviewHandle);
    reviewHandle = null;
  }

  /* ---------------- reglas ---------------- */

  function openRules(){
    var m = openModal('Reglas de captura (Inbox)');
    var items = [
      ['Mientras estudias, solo captura.',
       'Deja esta pestaña abierta mientras estudias. Cuando aparezca una palabra que te llame la atención, escríbela y pulsa Enter: se queda en Inbox. No pulses 1 · 2 · 3 todavía.'],
      ['Elige Libro, File y lección, y marca el origen.',
       'Arriba: Student Book o Workbook, el File y la lección (A · B · C). El origen VB / R / L dice la sección: Vocabulary Bank, Reading o Listening.'],
      ['Captura con criterio: solo lo que te tire.',
       'Máximo ' + CAPTURE_CAP + ' por File. Si el contador de Inbox se pone naranja, para de capturar y tria lo que hay.'],
      ['El progreso se guarda solo en la base de datos.',
       'Cada cambio se guarda en SQLite; el chip de arriba muestra Guardando… / ✓ Guardado / ⚠ Error al guardar. «Guardar copia» descarga un respaldo .json cuando quieras.'],
      ['Tria cuando toque: con 10–15 palabras en el Inbox del File, o al cerrar la lección.',
       'Pestaña Vocabulario: clasifica con 1 · 2 · 3, escribe tu frase solo en las de ①, Exportar a Anki y Guardar copia.']
    ];

    var ol = el('ol', {class:'rules'});
    items.forEach(function(it){
      var li = el('li', {}, [
        el('b', {text:it[0]}),
        el('span', {class:'why', text:it[1]})
      ]);
      ol.append(li);
    });

    var legend = el('div', {class:'rules-legend'}, [
      el('b', {text:'Qué significan los contadores de la cabecera'}),
      el('span', {class:'why', text:'Triados x/y → x: tarjetas ya clasificadas (fuera de Inbox, es decir en ①, ② o ③). y: total de tarjetas del File seleccionado completo, sumando Student Book + Workbook y las lecciones A, B y C. «Triados 4/4» = el File tiene 4 tarjetas y las 4 ya están clasificadas.'}),
      el('span', {class:'why', text:'Activos n/15 → tarjetas en ① Activo del File completo. Se pone naranja si pasas de 15.'}),
      el('span', {class:'why', text:'✓ Guardado / Guardando… / ⚠ Error al guardar → estado del guardado en la base de datos (SQLite).'})
    ]);

    m.body.append(
      el('p', {class:'note', text:'El Inbox es tu cajón de captura mientras estudias; la clasificación (triaje) se hace cuando toque: con 10–15 palabras en el Inbox del File o al cerrar la lección.'}),
      ol,
      legend
    );
    m.foot.append(el('button', {class:'btn primary', text:'Entendido', onclick:closeModal}));
  }

  /* ---------------- exportar ---------------- */

  function csvCell(v){
    return '"' + String(v).replace(/"/g, '""') + '"';
  }

  function blankOut(sentence, word){
    try{
      var escaped = word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
      var re = new RegExp(escaped, 'gi');
      var out = sentence.replace(re, '____');
      return out === sentence ? sentence + '  (____)' : out;
    }catch(e){
      return sentence;
    }
  }

  function cardTag(c){
    return 'aef-' + String(c.book || 'SB').toLowerCase() + '-' + c.file + String(c.lesson || 'A').toLowerCase();
  }

  function buildRows(allFiles){
    return state.cards
      .filter(function(c){ return c.pile === 'active' && (allFiles || c.file === state.file); })
      .map(function(c){
        var front = (c.sentence || '').trim()
          ? blankOut(c.sentence.trim(), c.word)
          : '____  (' + c.word.length + ' letras)';
        var back = c.word + (c.meaning ? ' — ' + c.meaning : '');
        var tags = cardTag(c) + ' triaje';
        return [front, back, tags].map(csvCell).join(',');
      });
  }

  function openExport(){
    var m = openModal('Exportar a Anki');
    var rowsThis = buildRows(false).length;
    var rowsAll = buildRows(true).length;

    var thisLabel = el('label', {class:'radio'});
    var thisInput = el('input', {type:'radio', name:'scope', value:'this'});
    thisInput.checked = true;
    thisLabel.append(thisInput, el('span', {text:'Solo este File, todas sus unidades (' + rowsThis + ' tarjetas)'}));

    var allLabel = el('label', {class:'radio'});
    var allInput = el('input', {type:'radio', name:'scope', value:'all'});
    allLabel.append(allInput, el('span', {text:'Todos los Files (' + rowsAll + ' tarjetas)'}));

    m.body.append(
      el('p', {class:'note', text:'Se exportan solo las tarjetas de ① Activo. Cada fila: frente (tu frase con hueco), dorso (expresión + significado), etiquetas (p. ej. aef-sb-4a triaje).'}),
      thisLabel,
      allLabel,
      el('p', {class:'note', text:'En Anki: Archivo → Importar, separador coma, 3 campos. Si alguna tarjeta no tiene frase, el frente sale como «____ (n letras)».'})
    );

    var download = el('button', {class:'btn primary', text:'Descargar .csv'});
    download.addEventListener('click', function(){
      var all = allInput.checked;
      var rows = buildRows(all);
      if(!rows.length){ toast('No hay tarjetas activas que exportar'); return; }
      var blob = new Blob([rows.join('\r\n')], {type:'text/csv;charset=utf-8'});
      var a = el('a', {href:URL.createObjectURL(blob), download:'triaje-file' + (all ? 'all' : state.file) + '.csv'});
      document.body.append(a);
      a.click();
      setTimeout(function(){ URL.revokeObjectURL(a.href); a.remove(); }, 1200);
      toast('Exportadas ' + rows.length + ' tarjetas');
      closeModal();
    });

    m.foot.append(el('button', {class:'btn', text:'Cerrar', onclick:closeModal}), download);
  }

  /* ---------------- repaso pasivo ---------------- */

  function shuffle(arr){
    for(var i = arr.length - 1; i > 0; i--){
      var j = Math.floor(Math.random() * (i + 1));
      var t = arr[i]; arr[i] = arr[j]; arr[j] = t;
    }
    return arr;
  }

  function openReview(){
    var queue = shuffle(currentCards().filter(function(c){ return c.pile === 'passive'; }));
    if(!queue.length){ toast('No hay tarjetas pasivas en este File'); return; }

    var m = openModal('Repaso pasivo · 5 min');
    var index = 0, known = 0, promoted = 0, left = 5*60;

    var clock = el('div', {class:'chip', text:'05:00'});
    var stage = el('div', {class:'review-card'});
    var row = el('div', {class:'row'});
    var progress = el('p', {class:'note', text:''});

    m.body.append(clock, stage, row, progress);

    reviewHandle = setInterval(function(){
      left--;
      clock.textContent = fmt(left*1000);
      if(left <= 0) finish();
    }, 1000);

    function paint(){
      if(index >= queue.length){ finish(); return; }
      var c = queue[index];
      stage.innerHTML = '';
      stage.append(
        el('div', {class:'review-word', text:c.word}),
        el('div', {class:'review-meta', text:'Origen: ' + (ORIGINS[c.origin] || c.origin)})
      );
      progress.textContent = (index + 1) + ' / ' + queue.length + '  ·  sabidas ' + known + '  ·  promovidas ' + promoted;
      row.innerHTML = '';

      var ok = el('button', {class:'btn ok', text:'La sabía'});
      ok.addEventListener('click', function(){ known++; index++; paint(); });

      var no = el('button', {class:'btn no', text:'No la sabía → ①'});
      no.addEventListener('click', function(){
        snapshot();
        c.pile = 'active';
        save();
        promoted++;
        index++;
        render();
        paint();
      });

      row.append(ok, no);
    }

    function finish(){
      clearInterval(reviewHandle);
      reviewHandle = null;
      row.innerHTML = '';
      stage.innerHTML = '';
      stage.append(
        el('div', {class:'review-word', text:'Fin del repaso'}),
        el('div', {class:'review-meta', text:'Repasadas ' + Math.min(index, queue.length) + ' · sabidas ' + known + ' · promovidas a ① ' + promoted})
      );
      progress.textContent = 'Las promovidas ya están en ①: escríbeles una frase antes de exportar.';
      var close = el('button', {class:'btn primary', text:'Cerrar'});
      close.addEventListener('click', closeModal);
      row.append(close);
    }

    paint();
  }

  /* ---------------- borrar ---------------- */

  function wipe(){
    var fx = state.file;
    var n = fileCards().length;
    var nPoints = state.grammar.points.filter(function(p){ return p.file === fx; }).length;
    var nErrors = state.grammar.errors.filter(function(e){ return e.file === fx; }).length;
    if(!n && !nPoints && !nErrors){ toast('Este File ya está vacío'); return; }

    var detalle = n + ' tarjetas';
    if(nPoints || nErrors) detalle += ' y el grammar (' + nPoints + ' puntos, ' + nErrors + ' errores)';
    if(!window.confirm('¿Vaciar el File ' + fx + ': ' + detalle + '? (puedes deshacerlo con Ctrl+Z)')) return;

    snapshot();
    state.cards = state.cards.filter(function(c){ return c.file !== fx; });
    state.grammar.points = state.grammar.points.filter(function(p){ return p.file !== fx; });
    state.grammar.errors = state.grammar.errors.filter(function(e){ return e.file !== fx; });
    selectedId = null;
    save();
    render();
    toast('File ' + fx + ' vaciado');
  }

  /* ---------------- eventos ---------------- */

  var fileSel = $('#fileSel');
  for(var f = 1; f <= 10; f++){
    fileSel.append(el('option', {value:String(f), text:'File ' + f}));
  }
  fileSel.addEventListener('change', function(){
    state.file = fileSel.value;
    selectedId = null;
    save();
    render();
  });

  var bookSel = $('#bookSel');
  var lessonSel = $('#lessonSel');
  bookSel.addEventListener('change', function(){
    state.book = bookSel.value;
    selectedId = null;
    save();
    render();
  });
  lessonSel.addEventListener('change', function(){
    state.lesson = lessonSel.value;
    selectedId = null;
    save();
    render();
  });

  var seg = $('#originSeg');
  function paintOrigin(){
    Array.prototype.forEach.call(seg.children, function(b){
      b.classList.toggle('on', b.getAttribute('data-origin') === state.origin);
    });
  }
  seg.addEventListener('click', function(e){
    var b = e.target.closest('button[data-origin]');
    if(!b) return;
    state.origin = b.getAttribute('data-origin');
    save();
    paintOrigin();
    $('#wordInput').focus();
  });

  function syncControls(){
    fileSel.value = state.file;
    bookSel.value = state.book;
    lessonSel.value = state.lesson;
    paintOrigin();
    var introEl = $('#intro');
    if(introEl) introEl.hidden = !state.intro;
  }

  $('#addBtn').addEventListener('click', addCard);
  $('#wordInput').addEventListener('keydown', function(e){
    if(e.key === 'Enter'){ e.preventDefault(); addCard(); return; }
    // con la caja vacía, 1/2/3 clasifican la tarjeta recién añadida sin soltar el foco
    if((e.key === '1' || e.key === '2' || e.key === '3') && !$('#wordInput').value && selectedId){
      e.preventDefault();
      moveCard(selectedId, PILES[Number(e.key)]);
    }
  });

  $('#search').addEventListener('input', render);

  $('#timerToggle').addEventListener('click', function(){
    if(state.view !== 'vocab') return;
    if(timerRunning) stopTimer(); else startTimer();
  });
  $('#timerReset').addEventListener('click', function(){
    if(state.view !== 'vocab') return;
    stopTimer();
    timerRemaining = SESSION_MS;
    paintTimer();
  });

  $('#exportBtn').addEventListener('click', openExport);
  $('#reviewBtn').addEventListener('click', openReview);
  $('#undoBtn').addEventListener('click', undo);
  $('#wipeBtn').addEventListener('click', wipe);
  $('#restoreBtn').addEventListener('click', restoreExamples);
  $('#rulesBtn').addEventListener('click', openRules);
  $('#saveBtn').addEventListener('click', downloadBackup);
  $('#openBtn').addEventListener('click', function(){ $('#fileInput').click(); });
  $('#fileInput').addEventListener('change', function(e){
    var f = e.target.files && e.target.files[0];
    if(f) importBackup(f);
    e.target.value = '';
  });
  $('#mClose').addEventListener('click', closeModal);
  $('#overlay').addEventListener('click', function(e){ if(e.target === this) closeModal(); });

  // vista grammar
  $('#viewTabs').addEventListener('click', function(e){
    var b = e.target.closest('button[data-view]');
    if(!b) return;
    setView(b.getAttribute('data-view'));
  });
  $('#pointForm').addEventListener('submit', function(e){ e.preventDefault(); addPoint(); });
  $('#addErrBtn').addEventListener('click', addError);
  $('#reviewErrorsBtn').addEventListener('click', openErrorReview);
  ['#errWrong', '#errRight', '#errWhy'].forEach(function(sel){
    $(sel).addEventListener('keydown', function(e){
      if(e.key === 'Enter'){ e.preventDefault(); addError(); }
    });
  });

  function flushPending(){
    if(syncTimer || syncPending){ flushSync(true); }
  }
  window.addEventListener('pagehide', flushPending);
  document.addEventListener('visibilitychange', function(){
    if(document.visibilityState === 'hidden') flushPending();
  });
  window.addEventListener('beforeunload', function(e){
    flushPending();
    if(syncStatus === 'error'){
      e.preventDefault();
      e.returnValue = '';
    }
  });
  $('#chipSaved').addEventListener('click', function(){
    if(syncStatus === 'error' || syncTimer || syncPending){
      syncStatus = 'saving';
      paintSaved();
      flushSync();
    }
  });

  var intro = $('#intro');
  $('#introClose').addEventListener('click', function(){
    state.intro = false;
    save();
    intro.hidden = true;
  });

  // drag & drop
  Array.prototype.forEach.call(document.querySelectorAll('[data-drop]'), function(zone){
    zone.addEventListener('dragover', function(e){
      e.preventDefault();
      e.dataTransfer.dropEffect = 'move';
      zone.parentElement.classList.add('over');
    });
    zone.addEventListener('dragleave', function(e){
      if(!zone.contains(e.relatedTarget)) zone.parentElement.classList.remove('over');
    });
    zone.addEventListener('drop', function(e){
      e.preventDefault();
      zone.parentElement.classList.remove('over');
      var id = e.dataTransfer.getData('text/plain');
      if(id) moveCard(id, zone.getAttribute('data-drop'));
    });
  });

  // atajos
  document.addEventListener('keydown', function(e){
    var t = e.target;
    var typing = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT');
    var modalOpen = !$('#overlay').hidden;

    if(e.key === 'Escape'){
      if(modalOpen){ closeModal(); return; }
      selectedId = null;
      render();
      return;
    }
    if(typing || modalOpen) return;

    if((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z'){
      e.preventDefault();
      undo();
      return;
    }
    if(state.view !== 'vocab') return;

    if(e.key === '1' || e.key === '2' || e.key === '3'){
      if(!selectedId) return;
      e.preventDefault();
      moveCard(selectedId, PILES[Number(e.key)]);
      return;
    }
    if(e.key === 'Delete' || e.key === 'Backspace'){
      if(!selectedId) return;
      e.preventDefault();
      removeCard(selectedId);
      return;
    }
    if(e.key === '/'){
      e.preventDefault();
      $('#search').focus();
    }
  });

  // arranque
  applyView();
  paintTimer();
  paintSaved();
  render();
  loadFromServer().then(function(){
    afterServerState();
  }).catch(function(err){
    syncStatus = 'error';
    paintSaved();
    toast('No se pudo cargar el estado: ' + (err && err.message ? err.message : 'error de conexión'));
  });
})();
