'use strict';

// Navegación móvil
const navButton = document.querySelector('[data-nav-toggle]');
const nav = document.getElementById('site-nav');
if (navButton && nav) {
  const closeNav = () => {
    nav.dataset.open = 'false';
    navButton.setAttribute('aria-expanded', 'false');
  };
  navButton.addEventListener('click', () => {
    const isOpen = nav.dataset.open === 'true';
    nav.dataset.open = String(!isOpen);
    navButton.setAttribute('aria-expanded', String(!isOpen));
  });
  nav.querySelectorAll('a').forEach(a => a.addEventListener('click', closeNav));
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeNav();
  });
}

// Órbita: tabulación accesible con mouse, teclado y panel informativo
const orbit = document.querySelector('[data-orbit]');
if (orbit) {
  const dataNode = document.getElementById('lidera-lines');
  const lines = dataNode ? JSON.parse(dataNode.textContent) : [];
  const tabs = Array.from(orbit.querySelectorAll('.node[role="tab"]'));
  const panel = orbit.querySelector('#reading');
  const select = (tab, focus = false) => {
    const line = lines.find(item => item.code === tab.dataset.line);
    if (!line || !panel) return;
    tabs.forEach(item => {
      const selected = item === tab;
      item.setAttribute('aria-selected', String(selected));
      item.tabIndex = selected ? 0 : -1;
    });
    panel.dataset.line = line.code;
    panel.setAttribute('aria-labelledby', tab.id);
    panel.querySelector('[data-reading-title]').textContent = line.name;
    panel.querySelector('[data-reading-text]').textContent = line.descripcion;
    panel.querySelector('[data-reading-link]').href = `/proyectos/?linea=${encodeURIComponent(line.code)}`;
    if (focus) tab.focus();
  };
  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => select(tab));
    tab.addEventListener('keydown', event => {
      let next;
      if (event.key === 'ArrowRight' || event.key === 'ArrowDown') next = (index + 1) % tabs.length;
      else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') next = (index - 1 + tabs.length) % tabs.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = tabs.length - 1;
      if (next !== undefined) {
        event.preventDefault();
        select(tabs[next], true);
      }
    });
  });
}

// Filtros de la biblioteca en pantallas pequeñas
const filters = document.querySelector('[data-filters]');
const filtersToggle = document.querySelector('[data-filters-toggle]');
if (filters && filtersToggle) {
  filtersToggle.addEventListener('click', () => {
    const isOpen = filters.dataset.open === 'true';
    filters.dataset.open = String(!isOpen);
    filtersToggle.setAttribute('aria-expanded', String(!isOpen));
  });
}

// Ordenación con GET, manteniendo la búsqueda y filtros actuales
for (const element of document.querySelectorAll('[data-auto-submit]')) {
  element.addEventListener('change', () => element.form?.requestSubmit());
}

// Ventanas nativas de perfiles; Escape y foco son gestionados por <dialog>
for (const trigger of document.querySelectorAll('[data-profile-open]')) {
  trigger.addEventListener('click', () => {
    const dialog = document.getElementById(trigger.dataset.profileOpen);
    if (dialog?.showModal) dialog.showModal();
  });
}
for (const trigger of document.querySelectorAll('[data-profile-close]')) {
  trigger.addEventListener('click', () => trigger.closest('dialog')?.close());
}
for (const dialog of document.querySelectorAll('dialog.profile')) {
  dialog.addEventListener('click', event => {
    if (event.target === dialog) dialog.close();
  });
}

// Copia de citas bibliográficas desde datos reales, sin dependencias externas
const toast = document.getElementById('toast');
let toastTimeout;
function notify(message) {
  if (!toast) return;
  toast.textContent = message;
  toast.dataset.show = 'true';
  window.clearTimeout(toastTimeout);
  toastTimeout = window.setTimeout(() => toast.dataset.show = 'false', 2600);
}
for (const trigger of document.querySelectorAll('[data-copy-citation]')) {
  trigger.addEventListener('click', async () => {
    const citation = trigger.dataset.citation;
    try {
      await navigator.clipboard.writeText(citation);
      notify('Cita copiada al portapapeles');
    } catch {
      // Alternativa para contextos sin acceso a Clipboard API
      const temp = document.createElement('textarea');
      temp.value = citation;
      temp.style.position = 'fixed';
      temp.style.opacity = '0';
      document.body.append(temp);
      temp.select();
      const copied = document.execCommand('copy');
      temp.remove();
      notify(copied ? 'Cita copiada al portapapeles' : 'No se pudo copiar la cita');
    }
  });
}
