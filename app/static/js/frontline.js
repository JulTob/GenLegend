(() => {
  // Links shared before addresses moved into the path kept everything in the
  // hash, which never reaches the server: #/1/Elf/..., #npc/..., #dm/5/42.
  function addressFromHash(hash) {
    const parts = hash.replace(/^#\/?/, '').split('/').filter(Boolean);
    const kind = (parts[0] || '').toLowerCase();
    if (['character', 'npc', 'dm'].includes(kind)) {
      return parts.length > 2 ? `/${kind}/${parts.slice(1).join('/')}` : null;
    }
    return parts.length >= 6 ? `/character/${parts.join('/')}` : null;
  }

  const shared = addressFromHash(window.location.hash);
  if (shared) {
    window.location.replace((document.documentElement.lang === 'es' ? '/es' : '') + shared);
    return;
  }

  // ---- Pickers: the system's own list is white and blue on every desktop,
  // so each select.choice hands its popup to a scrap of vellum. The select
  // stays in the form, holding the value and working alone without scripts.
  const scrap = document.createElement('ul');
  scrap.id = 'scrap';
  scrap.setAttribute('role', 'listbox');
  scrap.setAttribute('popover', 'manual');
  document.body.append(scrap);
  let open = null;    // { select, word } whose options are on the scrap
  let marked = -1;
  let typed = '';
  let typedAt = 0;

  function mark(index) {
    const { word } = open;
    scrap.children[marked]?.classList.remove('is-marked');
    marked = Math.max(0, Math.min(scrap.children.length - 1, index));
    const item = scrap.children[marked];
    item.classList.add('is-marked');
    item.scrollIntoView({ block: 'nearest' });
    word.setAttribute('aria-activedescendant', item.id);
  }

  function shutPicker() {
    if (!open) return;
    open.word.setAttribute('aria-expanded', 'false');
    open.word.removeAttribute('aria-activedescendant');
    open = null;
    scrap.hidePopover();
  }

  function choose(index) {
    const { select } = open;
    shutPicker();
    if (select.selectedIndex === index) return;
    select.selectedIndex = index;
    select.dispatchEvent(new Event('change', { bubbles: true }));
  }

  function openPicker(select, word) {
    shutPicker();
    word.focus({ preventScroll: true });    // Safari does not focus a clicked button
    open = { select, word };
    scrap.setAttribute('aria-label', select.getAttribute('aria-label'));
    scrap.replaceChildren(...[...select.options].map((option, index) => {
      const item = document.createElement('li');
      item.id = `scrap-${index}`;
      item.setAttribute('role', 'option');
      item.setAttribute('aria-selected', String(option.selected));
      item.textContent = option.text;
      return item;
    }));
    marked = -1;
    scrap.showPopover();
    word.setAttribute('aria-expanded', 'true');

    // Below the word when it fits, above when there is more room there.
    const at = word.getBoundingClientRect();
    const below = window.innerHeight - at.bottom - 16;
    const above = at.top - 16;
    const under = below >= Math.min(scrap.scrollHeight, 260) || below >= above;
    scrap.style.maxHeight = `${Math.min(under ? below : above, 380)}px`;
    const left = at.left + (at.width - scrap.offsetWidth) / 2;
    scrap.style.left = `${Math.max(8, Math.min(left, document.documentElement.clientWidth - scrap.offsetWidth - 8))}px`;
    scrap.style.top = `${under ? at.bottom + 6 : at.top - scrap.offsetHeight - 6}px`;
    mark(select.selectedIndex);
  }

  function pickerKey(event, select, word) {
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    const { key } = event;
    const isOpen = open?.select === select;
    if (!isOpen) {
      if (!['ArrowDown', 'ArrowUp', 'Enter', ' '].includes(key)) return;
      event.preventDefault();
      openPicker(select, word);
      return;
    }
    const moves = { ArrowDown: marked + 1, ArrowUp: marked - 1, PageDown: marked + 8, PageUp: marked - 8, Home: 0, End: Infinity };
    if (key in moves) {
      event.preventDefault();
      mark(moves[key]);
    } else if (key === 'Enter' || (key === ' ' && !typed)) {
      event.preventDefault();
      choose(marked);
    } else if (key === 'Escape') {
      event.preventDefault();
      shutPicker();
    } else if (key === 'Tab') {
      choose(marked);
    } else if (key.length === 1) {
      event.preventDefault();
      typed = event.timeStamp - typedAt < 700 ? typed + key.toLowerCase() : key.toLowerCase();
      typedAt = event.timeStamp;
      const found = [...scrap.children].findIndex((item) => item.textContent.toLowerCase().startsWith(typed));
      if (found >= 0) mark(found);
    }
  }

  document.querySelectorAll('select.choice').forEach((select) => {
    const word = document.createElement('button');
    word.type = 'button';
    word.className = 'choice';
    word.setAttribute('role', 'combobox');
    word.setAttribute('aria-haspopup', 'listbox');
    word.setAttribute('aria-controls', 'scrap');
    word.setAttribute('aria-expanded', 'false');
    word.setAttribute('aria-label', select.getAttribute('aria-label'));
    const write = () => { word.textContent = select.selectedOptions[0].text; };
    write();
    select.addEventListener('change', write);
    word.addEventListener('click', () => {
      if (open?.select === select) shutPicker(); else openPicker(select, word);
    });
    word.addEventListener('keydown', (event) => {
      if (event.timeStamp - typedAt > 700) typed = '';
      pickerKey(event, select, word);
    });
    word.addEventListener('blur', shutPicker);
    select.hidden = true;
    select.before(word);
  });
  // Keep focus on the word while the scrap is pressed or scrolled.
  scrap.addEventListener('pointerdown', (event) => { event.preventDefault(); });
  scrap.addEventListener('mousedown', (event) => { event.preventDefault(); });
  scrap.addEventListener('pointermove', (event) => {
    const item = event.target.closest('li');
    if (item && !item.classList.contains('is-marked')) mark([...scrap.children].indexOf(item));
  });
  scrap.addEventListener('click', (event) => {
    const item = event.target.closest('li');
    if (item) choose([...scrap.children].indexOf(item));
  });
  window.addEventListener('scroll', shutPicker, { passive: true });
  window.addEventListener('resize', shutPicker);

  // Specializations follow the chosen class.
  const catalogued = document.querySelector('form[data-specializations]');
  if (catalogued) {
    const catalogue = JSON.parse(catalogued.dataset.specializations);
    const { char_class: guild, specialization } = catalogued.elements;
    guild.addEventListener('change', () => {
      specialization.replaceChildren(
        specialization.options[0].cloneNode(true),    // the unmade choice
        ...(catalogue[guild.value] || []).map(([value, text]) => new Option(text, value)),
      );
      specialization.dispatchEvent(new Event('change'));
    });
  }

  // Ctrl+P prints the plain sheet; only the button asks for the parchment.
  document.querySelectorAll('[data-print]').forEach((button) => {
    button.addEventListener('click', () => {
      document.body.classList.toggle('print-original', button.dataset.print === 'original');
      window.print();
    });
  });
  window.addEventListener('afterprint', () => { document.body.classList.remove('print-original'); });

  const share = document.querySelector('[data-share]');
  if (share) {
    const status = document.querySelector('.share-status');
    share.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(window.location.href);
        status.textContent = share.dataset.share;
        window.setTimeout(() => { status.textContent = ''; }, 2600);
      } catch {
        window.prompt(share.textContent, window.location.href);
      }
    });
  }

  // ---- The summoning: the circle burns until the next page arrives ----
  // Neither turns the page before it has been seen whole.
  const SHOWN_MS = { ritual: 1100, summon: 1200 };
  const still = window.matchMedia('(prefers-reduced-motion: reduce)');
  const ritual = document.querySelector('.ritual');
  const omen = (ritual || document.getElementById('loader')).querySelector('.omen');
  const lines = JSON.parse(document.getElementById('loader').dataset.lines);
  const restingOmen = omen.textContent;
  const die = document.querySelector('.die span');
  let timers = [];

  function speak() {
    omen.textContent = lines[Math.floor(Math.random() * lines.length)];
  }

  function kindle(kind) {
    document.body.dataset.summoning = kind;
    document.body.classList.add('is-summoning');
    speak();
    timers.push(window.setInterval(speak, 2200));
    if (die && !still.matches) {
      const roll = window.setInterval(() => {
        die.textContent = 1 + Math.floor(Math.random() * 20);
      }, 70);
      timers.push(roll, window.setTimeout(() => {
        window.clearInterval(roll);
        die.textContent = 20;
      }, SHOWN_MS.ritual - 250));
    }
  }

  function quench() {
    timers.forEach((timer) => { window.clearInterval(timer); });
    timers = [];
    document.body.classList.remove('is-summoning');
    delete document.body.dataset.summoning;
    omen.textContent = restingOmen;
    if (die) die.textContent = 20;
  }

  document.addEventListener('submit', (event) => {
    const form = event.target;
    if (!form.matches('[data-summons]')) return;
    if (document.body.classList.contains('is-summoning')) return;
    const kind = form === ritual ? 'ritual' : 'summon';
    kindle(kind);
    if (still.matches) return;
    event.preventDefault();
    timers.push(window.setTimeout(() => form.requestSubmit(event.submitter), SHOWN_MS[kind]));
  });
  document.addEventListener('click', (event) => {
    if (event.defaultPrevented || event.button || event.metaKey || event.ctrlKey || event.shiftKey) return;
    const link = event.target.closest('a[data-summons]');
    if (!link) return;
    event.preventDefault();
    if (document.body.classList.contains('is-summoning')) return;
    kindle('summon');
    timers.push(window.setTimeout(() => { window.location.assign(link.href); }, still.matches ? 0 : SHOWN_MS.summon));
  });

  // ---- The margin: what each long section holds, and where the reader is ----
  const contents = [];    // [section, its nav, [[heading, its link], ...]]

  function writeContents() {
    contents.length = 0;
    document.querySelectorAll('.sheet-main > .sheet-branch').forEach((section, number) => {
      const title = section.querySelector(':scope > h2');
      const headings = [...section.querySelectorAll('h3, .feature-lead, .spell-title')];
      if (!title || headings.length < 3) return;
      const nav = document.createElement('nav');
      nav.className = 'margin-contents';
      nav.setAttribute('aria-label', title.textContent.trim());
      const links = headings.map((heading, index) => {
        heading.id = `entry-${number}-${index}`;
        const link = document.createElement('a');
        link.href = `#${heading.id}`;
        link.className = heading.matches('h3') ? 'is-chapter' : '';
        link.textContent = heading.textContent.trim().replace(/\.$/, '');
        link.addEventListener('click', (event) => {
          event.preventDefault();
          heading.scrollIntoView({ behavior: still.matches ? 'auto' : 'smooth', block: 'start' });
        });
        return [heading, link];
      });
      nav.append(...links.map(([, link]) => link));
      title.after(nav);
      contents.push([section, nav, links]);
    });
    fitContents();
  }

  // Titles may take several lines; the contents start under them.
  function fitContents() {
    contents.forEach(([section]) => {
      section.style.setProperty('--title-height', `${section.querySelector(':scope > h2').offsetHeight}px`);
    });
    followReader();
  }

  function followReader() {
    const line = window.innerHeight * 0.3;
    contents.forEach(([section, nav, links]) => {
      const { top, bottom } = section.getBoundingClientRect();
      if (bottom < 0 || top > window.innerHeight) return;
      const passed = links.filter(([heading]) => heading.getBoundingClientRect().top <= line);
      const [, here] = passed.at(-1) ?? links[0];
      if (here.getAttribute('aria-current')) return;
      nav.querySelector('[aria-current]')?.removeAttribute('aria-current');
      here.setAttribute('aria-current', 'true');
      nav.scrollTop = here.offsetTop - nav.clientHeight / 2;
    });
  }

  let isFollowing = false;
  window.addEventListener('scroll', () => {
    if (isFollowing) return;
    isFollowing = true;
    window.requestAnimationFrame(() => { isFollowing = false; followReader(); });
  }, { passive: true });
  window.addEventListener('resize', fitContents);
  writeContents();
  document.fonts?.ready.then(fitContents);

  // Going back can restore a page frozen mid-ritual.
  window.addEventListener('pageshow', (event) => { if (event.persisted) quench(); });
})();
