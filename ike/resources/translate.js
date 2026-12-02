// Local text translation. I.K.E. injects this script in ApplicationWorld on the
// tab being translated; all communication stays in its existing web channel.
(() => {
  'use strict';
  if (window.__ikeTranslate || window !== window.top) return;

  const ATTRIBUTES = ['title', 'placeholder', 'aria-label'];
  const EXCLUDED = new Set([
    'HEAD', 'SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'CODE', 'PRE', 'KBD', 'SAMP',
    'VAR', 'MATH', 'EMBED', 'OBJECT', 'INPUT', 'TEXTAREA', 'SELECT', 'OPTION',
  ]);
  const BLOCKS = new Set([
    'ADDRESS', 'ARTICLE', 'ASIDE', 'BLOCKQUOTE', 'BODY', 'BUTTON', 'CAPTION',
    'DD', 'DETAILS', 'DIALOG', 'DIV', 'DL', 'DT', 'FIELDSET', 'FIGCAPTION',
    'FIGURE', 'FOOTER', 'FORM', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6', 'HEADER',
    'HGROUP', 'HR', 'LI', 'MAIN', 'NAV', 'OL', 'P', 'SECTION', 'SUMMARY',
    'TABLE', 'TBODY', 'TD', 'TH', 'THEAD', 'TR', 'UL',
  ]);
  const INLINE = new Set([
    'A', 'ABBR', 'B', 'BDI', 'BDO', 'CITE', 'DEL', 'EM', 'I', 'INS', 'LABEL',
    'MARK', 'Q', 'S', 'SMALL', 'SPAN', 'STRONG', 'SUB', 'SUP', 'TIME', 'U',
  ]);
  const MAX_TEXT = 1500;
  const MAX_ACTIVE = 16;
  const RATE = 200;
  const MUTATIONS = {
    subtree: true, childList: true, characterData: true, attributes: true,
    attributeOldValue: true,
    attributeFilter: [...ATTRIBUTES, 'class', 'lang', 'translate', 'contenteditable', 'hidden', 'aria-hidden'],
  };
  const CONTENT = 0;
  const ATTRIBUTE = 1;

  function language(value) {
    return (value || '').trim().toLowerCase().split(/[-_]/, 1)[0];
  }

  function divide(text, limit) {
    if (text.length <= limit) return text.length;
    const prefix = text.slice(0, limit);
    let at = 0;
    for (const match of prefix.matchAll(/[.!?。！？](?:\s+|$)/gu)) {
      at = match.index + match[0].length;
    }
    if (at > limit / 2) return at;
    at = Math.max(prefix.lastIndexOf(' '), prefix.lastIndexOf('\n')) + 1;
    if (at > limit / 2) return at;
    const last = text.charCodeAt(limit - 1);
    return last >= 0xD800 && last <= 0xDBFF ? limit - 1 : limit;
  }

  class PageTranslation {
    constructor(generation, source) {
      this.generation = generation;
      this.lang = language(document.documentElement.lang) || language(source);
      this.originals = new WeakMap();
      this.written = new Set();
      this.connectedWrites = new Set();
      this.writtenNodes = new WeakSet();
      this.collector = new FinalizationRegistry(ref => this.written.delete(ref));
      this.removedText = new WeakMap();
      this.slots = new WeakMap();
      this.contexts = new Map();
      this.tasks = new Map();
      this.targets = [new Map(), new Map()];
      this.ready = [new Set(), new Set(), new Set()];
      this.pending = new Map();
      this.outgoing = [];
      this.writes = new Set();
      this.dirty = new Set();
      this.displays = new WeakMap();
      this.nextId = 0;
      this.nextKey = 0;
      this.lastY = window.scrollY;
      this.down = true;
      this.running = true;
      this.idle = this.frame = this.timer = this.retry = 0;
      this.initial = true;
      this.mutation = new MutationObserver(records => this.mutations(records));
      this.observers = [CONTENT, ATTRIBUTE].map(kind => [false, true].map(near =>
        new IntersectionObserver(entries => this.intersections(kind, near, entries), {
          rootMargin: near ? '100% 25%' : '0px',
        })));
      this.onVisibility = () => this.wake();
      this.onScroll = () => {
        const y = window.scrollY;
        if (y === this.lastY) return;
        const down = y > this.lastY;
        this.lastY = y;
        if (down !== this.down) {
          this.down = down;
          for (const target of [...this.ready[0], ...this.ready[1]]) this.mark(target);
        }
      };
      this.onReply = raw => this.reply(raw);
      document.addEventListener('visibilitychange', this.onVisibility);
      window.addEventListener('scroll', this.onScroll, {passive: true});
      this.addRoot(document, null);
      this.connect(0);
    }

    connect(attempt) {
      if (!this.running) return;
      const bridge = window.__ikeBridge;
      if (bridge && typeof bridge.translate === 'function' && bridge.translated) {
        this.bridge = bridge;
        bridge.translated.connect(this.onReply);
        this.wake();
      } else if (attempt < 100) {
        this.retry = window.setTimeout(() => this.connect(attempt + 1), 50);
      }
    }

    excluded(element) {
      const explicitLang = language(element.getAttribute('lang'));
      return EXCLUDED.has(element.tagName.toUpperCase()) ||
        element.getAttribute('translate')?.toLowerCase() === 'no' ||
        element.classList.contains('notranslate') || element.hasAttribute('contenteditable') ||
        element.hasAttribute('hidden') || element.getAttribute('aria-hidden') === 'true' ||
        Boolean(this.lang && explicitLang && explicitLang !== this.lang);
    }

    allowed(element) {
      while (element) {
        if (!element.isConnected || this.excluded(element)) return false;
        if (element.parentElement) {
          element = element.parentElement;
        } else {
          const root = element.getRootNode();
          const context = this.contexts.get(root);
          if (!context || (context.owner && root.nodeType === Node.DOCUMENT_NODE &&
              context.owner.contentDocument !== root)) return false;
          element = context.owner;
        }
      }
      return true;
    }

    addRoot(root, owner) {
      if (!root || this.contexts.has(root)) return;
      const context = {owner};
      this.contexts.set(root, context);
      if (root.nodeType === Node.DOCUMENT_NODE) {
        context.load = event => {
          if (event.target.tagName === 'IFRAME') {
            this.pruneContexts();
            this.addFrame(event.target);
          }
        };
        root.addEventListener('load', context.load, true);
      }
      this.mutation.observe(root, MUTATIONS);
      this.scan(root);
    }

    addFrame(frame) {
      if (frame.contentDocument && this.allowed(frame)) this.addRoot(frame.contentDocument, frame);
    }

    pruneContexts() {
      let changed = false;
      for (const [root, context] of this.contexts) {
        const owner = context.owner;
        if (!owner || (this.allowed(owner) &&
            (root.nodeType !== Node.DOCUMENT_NODE || owner.contentDocument === root))) continue;
        if (context.load) root.removeEventListener('load', context.load, true);
        this.contexts.delete(root);
        this.dropScan(root);
        changed = true;
      }
      if (changed) this.resetObserver();
    }

    resetObserver() {
      const records = this.mutation.takeRecords();
      this.mutation.disconnect();
      for (const root of this.contexts.keys()) this.mutation.observe(root, MUTATIONS);
      if (records.length) this.mutations(records);
    }

    blockFor(element) {
      let ancestor = element;
      while (ancestor) {
        if (BLOCKS.has(ancestor.tagName) || this.blockDisplay(ancestor)) return ancestor;
        ancestor = ancestor.parentElement;
      }
      return element.getRootNode().host || element;
    }

    blockDisplay(element) {
      if (INLINE.has(element.tagName)) return false;
      let block = this.displays.get(element);
      if (block === undefined) {
        const display = element.ownerDocument.defaultView?.getComputedStyle(element).display || '';
        block = /^(block|flow-root|flex|grid|list-item|table)/.test(display);
        this.displays.set(element, block);
      }
      return block;
    }

    scan(root) {
      if (!this.running || this.tasks.has(root)) return;
      if (root.nodeType === Node.ELEMENT_NODE && !this.allowed(root)) return;
      if (root.nodeType !== Node.ELEMENT_NODE && !this.contexts.has(root)) return;
      const walker = (root.ownerDocument || root).createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT, {
        acceptNode: node => node.nodeType === Node.ELEMENT_NODE && this.excluded(node) ?
          NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
      });
      this.tasks.set(root, {root, walker, node: root.nodeType === Node.ELEMENT_NODE ? root : walker.nextNode(),
        block: null, parts: [], size: 0, building: null});
      this.wake();
    }

    dropScan(root) {
      const task = this.tasks.get(root);
      if (!task) return;
      this.resolve(task, null);
      if (task.building) this.discard(task.building.slot);
      this.tasks.delete(root);
    }

    wake() {
      if (!this.running || document.hidden) return;
      if (!this.idle && (this.tasks.size || this.dirty.size || this.prunable)) {
        this.idle = window.requestIdleCallback(deadline => this.work(deadline), {timeout: 200});
      }
      if (!this.frame && this.writes.size) this.frame = requestAnimationFrame(() => this.write());
      this.send();
    }

    work(deadline) {
      this.idle = 0;
      if (!this.running || document.hidden) return;
      const until = performance.now() + 8;
      do {
        if (this.dirty.size) {
          const element = this.dirty.values().next().value;
          this.dirty.delete(element);
          this.revisit(element);
          continue;
        }
        if (this.prunable) {
          if (this.prunable.next().done) this.prunable = null;
        }
        const task = this.tasks.values().next().value;
        if (task) this.step(task);
        else if (!this.prunable) break;
      } while (performance.now() < until && (deadline.didTimeout || deadline.timeRemaining() > 0));
      this.wake();
    }

    step(task) {
      if (task.building) {
        this.addPart(task);
        return;
      }
      const node = task.node;
      if (!node) {
        this.flush(task);
        this.tasks.delete(task.root);
        return;
      }
      task.node = task.walker.nextNode();
      if (node.nodeType === Node.ELEMENT_NODE) {
        if (node.tagName === 'BR' || node.tagName === 'HR') this.flush(task);
        if (!this.allowed(node)) return;
        if (node.shadowRoot) this.addRoot(node.shadowRoot, node);
        if (node.tagName === 'IFRAME') this.addFrame(node);
        for (const attr of ATTRIBUTES) this.attribute(node, attr);
      } else if (node.parentElement && this.allowed(node.parentElement)) {
        const block = this.blockFor(node.parentElement);
        if (block !== task.block) this.flush(task);
        task.block = block;
        const slot = this.capture(node, '', block, CONTENT);
        if (slot) task.building = {slot, offset: 0, link: Boolean(node.parentElement.closest('a[href]'))};
      } else if (node.parentNode?.host && this.allowed(node.parentNode.host)) {
        const block = node.parentNode.host;
        if (block !== task.block) this.flush(task);
        task.block = block;
        const slot = this.capture(node, '', block, CONTENT);
        if (slot) task.building = {slot, offset: 0, link: false};
      }
    }

    capture(node, attr, owner, kind) {
      let slots = this.slots.get(node);
      if (!slots) {
        slots = new Map();
        this.slots.set(node, slots);
      }
      const expected = attr ? node.getAttribute(attr) : node.nodeValue;
      const previous = slots.get(attr);
      if (previous?.expected === expected) return null;
      if (previous) this.discard(previous);
      if (!expected) return null;
      const snapshot = this.originals.get(node)?.get(attr);
      // A page that restores the source text gets the last word.
      if (snapshot?.translated === expected || snapshot?.original === expected) return null;
      if (!attr && this.removedText.get(owner)?.delete(expected)) return null;
      const slot = {node, attr, owner, kind, expected, parts: [], remaining: 0, complete: false, failed: false};
      slots.set(attr, slot);
      return slot;
    }

    attribute(node, attr) {
      const value = node.getAttribute(attr);
      if (!value || !value.trim() || value.length > MAX_TEXT) return;
      const slot = this.capture(node, attr, node, ATTRIBUTE);
      if (!slot) return;
      slot.parts.push(slot.expected);
      slot.remaining = 1;
      slot.complete = true;
      this.queue(node, ATTRIBUTE, [{slot, index: 0, link: false}]);
    }

    addPart(task) {
      const building = task.building;
      const {slot, link} = building;
      if (slot.failed) {
        task.building = null;
        return;
      }
      if (MAX_TEXT - task.size < 2) this.flush(task);
      const left = slot.expected.slice(building.offset);
      const length = divide(left, MAX_TEXT - task.size);
      const part = {slot, index: slot.parts.length, link};
      slot.parts.push(left.slice(0, length));
      slot.remaining += 1;
      task.parts.push(part);
      task.size += length;
      building.offset += length;
      if (building.offset === slot.expected.length) {
        slot.complete = true;
        task.building = null;
      } else {
        this.flush(task);
      }
    }

    flush(task) {
      if (!task.parts.length) return;
      const parts = task.parts;
      task.parts = [];
      task.size = 0;
      this.queue(task.block, CONTENT, parts);
    }

    queue(element, kind, parts) {
      const runs = parts.map(({slot, index}) => slot.parts[index]);
      if (!runs.some(run => run.trim())) {
        this.resolve({parts}, runs);
        return;
      }
      const links = parts.flatMap(({link}, i) => link && runs[i].trim() ? [i] : []);
      let target = this.targets[kind].get(element);
      if (!target) {
        target = {element, kind, units: [], batch: null, near: false, visible: false, rect: null, priority: -1};
        this.targets[kind].set(element, target);
        for (const observer of this.observers[kind]) observer.observe(element);
      }
      target.units.push({payload: {k: String(this.nextKey++), runs, links}, parts});
      this.mark(target);
    }

    intersections(kind, near, entries) {
      for (const entry of entries) {
        const target = this.targets[kind].get(entry.target);
        if (!target) continue;
        target[near ? 'near' : 'visible'] = entry.isIntersecting;
        if (near) target.rect = entry.boundingClientRect;
        if (!target.near && !target.visible && target.batch !== null) this.cancel(target, false);
        this.mark(target);
      }
      this.send();
    }

    mark(target) {
      if (target.priority >= 0) this.ready[target.priority].delete(target);
      target.priority = -1;
      if (!target.units.length || target.batch !== null || (!target.near && !target.visible)) return;
      const ahead = target.rect && (this.down ? target.rect.top >= 0 : target.rect.bottom <= window.innerHeight);
      target.priority = target.visible ? 2 : (ahead ? 1 : 0);
      this.ready[target.priority].add(target);
    }

    releaseTarget(target) {
      if (target.units.length || target.batch !== null) return;
      this.mark(target);
      this.targets[target.kind].delete(target.element);
      for (const observer of this.observers[target.kind]) observer.unobserve(target.element);
    }

    send() {
      if (!this.running || !this.bridge || document.hidden) return;
      if (this.timer) clearTimeout(this.timer);
      this.timer = 0;
      const now = performance.now();
      while (this.outgoing.length && this.outgoing[0] <= now - 1000) this.outgoing.shift();
      while (this.pending.size < MAX_ACTIVE) {
        const queue = this.ready[2].size ? this.ready[2] : this.ready[this.ready[1].size ? 1 : 0];
        const target = queue.values().next().value;
        if (!target) return;
        const count = Math.min(RATE - this.outgoing.length, this.initial ? 8 : 24);
        if (!count) {
          this.timer = window.setTimeout(() => this.send(), Math.max(1, this.outgoing[0] + 1001 - now));
          return;
        }
        const units = target.units.splice(0, count).filter(unit => {
          if (unit.parts.every(({slot}) => this.current(slot))) return true;
          this.resolve(unit, null);
          return false;
        });
        if (!units.length) {
          this.mark(target);
          this.releaseTarget(target);
          continue;
        }
        const id = this.nextId++;
        const priority = target.priority;
        target.batch = id;
        this.pending.set(id, {target, units});
        this.mark(target);
        for (const unit of units) this.outgoing.push(now);
        this.initial = false;
        this.bridge.translate(JSON.stringify({generation: this.generation, id, priority,
          segs: units.map(unit => unit.payload)}));
      }
    }

    current(slot) {
      const {node, attr} = slot;
      const element = attr ? node : node.parentElement || node.parentNode?.host;
      if (slot.failed || !element || !this.allowed(element)) return false;
      if (attr) return node.getAttribute(attr) === slot.expected;
      return (node.parentElement ? this.blockFor(element) : node.parentNode.host) === slot.owner &&
        node.nodeValue === slot.expected;
    }

    reply(raw) {
      if (!this.running) return;
      let reply;
      try { reply = JSON.parse(raw); } catch (_) { return; }
      if (!reply || reply.generation !== this.generation) return;
      const pending = this.pending.get(reply.id);
      if (!pending) return;
      this.pending.delete(reply.id);
      const {target, units} = pending;
      target.batch = null;
      const output = new Map();
      if (Array.isArray(reply.out)) {
        for (const segment of reply.out) {
          if (segment && typeof segment.k === 'string') output.set(segment.k, segment.runs);
        }
      }
      for (const unit of units) {
        const runs = output.get(unit.payload.k);
        const valid = Array.isArray(runs) && runs.length === unit.parts.length &&
          runs.every(run => typeof run === 'string') &&
          unit.payload.links.every(index => runs[index].trim());
        this.resolve(unit, valid ? runs : null);
      }
      this.mark(target);
      this.releaseTarget(target);
      this.wake();
    }

    resolve(unit, runs) {
      for (let i = 0; i < unit.parts.length; i++) {
        const {slot, index} = unit.parts[i];
        if (!runs) this.discard(slot);
        else if (!slot.failed) {
          slot.parts[index] = runs[i];
          slot.remaining -= 1;
          if (slot.complete && !slot.remaining) this.writes.add(slot);
        }
      }
    }

    discard(slot) {
      slot.failed = true;
      this.writes.delete(slot);
      const slots = this.slots.get(slot.node);
      if (slots?.get(slot.attr) === slot) slots.delete(slot.attr);
    }

    cancel(target, discard) {
      if (target.batch !== null) {
        const id = target.batch;
        target.batch = null;
        const {units} = this.pending.get(id);
        this.pending.delete(id);
        if (discard) {
          units.forEach(unit => this.resolve(unit, null));
        } else {
          target.units.unshift(...units);
        }
        this.bridge.cancelTranslate(JSON.stringify({generation: this.generation, ids: [id]}));
      }
      if (discard) {
        target.units.forEach(unit => this.resolve(unit, null));
        target.units.length = 0;
        this.releaseTarget(target);
      }
    }

    mutations(records) {
      let prunable = false;
      for (const record of records) {
        const node = record.target;
        const element = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement || node.parentNode?.host;
        if (!element) {
          const root = node.getRootNode();
          if (this.contexts.has(root)) this.scan(root);
          continue;
        }
        if (record.attributeName === 'class' &&
            /(?:^|\s)notranslate(?:\s|$)/.test(record.oldValue || '') === element.classList.contains('notranslate')) {
          continue;
        }
        if (record.removedNodes.length) {
          prunable = true;
          // Replacing a translated text node with its source is also a revert.
          const owner = this.blockFor(element);
          for (const removed of record.removedNodes) {
            const old = this.originals.get(removed)?.get('');
            if (old && old.original !== old.translated) {
              let sources = this.removedText.get(owner);
              if (!sources) this.removedText.set(owner, sources = new Set());
              if (sources.size < 64) sources.add(old.original);
            }
          }
        }
        this.dirty.add(element);
      }
      if (prunable) {
        if (this.contexts.size > 1) this.pruneContexts();
        if (!this.prunable) this.prunable = this.pruneRemoved();
      }
      this.wake();
    }

    *pruneRemoved() {
      for (const targets of this.targets) {
        for (const target of targets.values()) {
          if (!this.allowed(target.element)) this.cancel(target, true);
          yield;
        }
      }
      for (const node of this.connectedWrites) {
        const element = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement || node.parentNode?.host;
        if (!element || !this.allowed(element)) this.connectedWrites.delete(node);
        yield;
      }
    }

    revisit(element) {
      if (!element.isConnected) return;
      const block = this.blockFor(element);
      const content = this.targets[CONTENT].get(block);
      const attrs = this.targets[ATTRIBUTE].get(element);
      if (content) this.cancel(content, true);
      if (attrs) this.cancel(attrs, true);
      // Start again from a block boundary when a page changes one of its runs.
      this.dropScan(block);
      this.scan(block);
      if (block !== element && element.shadowRoot) this.scan(element.shadowRoot);
    }

    write() {
      this.frame = 0;
      if (!this.running || document.hidden) return;
      const records = this.mutation.takeRecords();
      if (records.length) this.mutations(records);
      this.mutation.disconnect();
      const until = performance.now() + 8;
      for (const slot of this.writes) {
        this.writes.delete(slot);
        if (this.slots.get(slot.node)?.get(slot.attr) === slot) this.slots.get(slot.node).delete(slot.attr);
        if (this.current(slot)) {
          const translated = slot.parts.join('');
          let record = this.originals.get(slot.node);
          if (!record) {
            record = new Map();
            this.originals.set(slot.node, record);
          }
          record.set(slot.attr, {original: slot.expected, translated});
          this.connectedWrites.add(slot.node);
          if (!this.writtenNodes.has(slot.node)) {
            const ref = new WeakRef(slot.node);
            this.writtenNodes.add(slot.node);
            this.written.add(ref);
            this.collector.register(slot.node, ref);
          }
          if (translated !== slot.expected) this.setValue(slot.node, slot.attr, translated);
        }
        if (performance.now() >= until) break;
      }
      for (const root of this.contexts.keys()) this.mutation.observe(root, MUTATIONS);
      this.wake();
    }

    setValue(node, attr, value) {
      if (attr) node.setAttribute(attr, value);
      else node.nodeValue = value;
    }

    stop() {
      this.running = false;
      window.cancelIdleCallback(this.idle);
      cancelAnimationFrame(this.frame);
      clearTimeout(this.timer);
      clearTimeout(this.retry);
      document.removeEventListener('visibilitychange', this.onVisibility);
      window.removeEventListener('scroll', this.onScroll);
      this.mutation.disconnect();
      for (const pair of this.observers) for (const observer of pair) observer.disconnect();
      for (const [root, context] of this.contexts) {
        if (context.load) root.removeEventListener('load', context.load, true);
      }
      if (this.bridge) {
        const ids = [...this.pending.keys()];
        if (ids.length) this.bridge.cancelTranslate(JSON.stringify({generation: this.generation, ids}));
        this.bridge.translated.disconnect(this.onReply);
      }
      for (const ref of this.written) {
        const node = ref.deref();
        if (!node) continue;
        for (const [attr, value] of this.originals.get(node)) {
          const current = attr ? node.getAttribute(attr) : node.nodeValue;
          if (current === value.translated && current !== value.original) this.setValue(node, attr, value.original);
        }
      }
    }
  }

  let active;
  function stop() {
    if (active) active.stop();
    active = null;
  }

  function start(generation, origin, source) {
    if (!Number.isSafeInteger(generation) || generation < 0 || !/^https?:$/.test(location.protocol) ||
        location.origin !== origin || !document.documentElement) return false;
    if (active?.generation === generation) return true;
    stop();
    active = new PageTranslation(generation, source);
    return true;
  }

  Object.defineProperty(window, '__ikeTranslate', {value: Object.freeze({start, stop})});
})();
