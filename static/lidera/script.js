'use strict';

document.addEventListener('DOMContentLoaded', () => {
    // Navegación móvil: un único menú para todo el sitio.
    const menuButton = document.querySelector('[data-menu-button]');
    const navigation = document.getElementById('site-nav');
    if (menuButton && navigation) {
        menuButton.addEventListener('click', () => {
            const isOpen = menuButton.getAttribute('aria-expanded') === 'true';
            menuButton.setAttribute('aria-expanded', String(!isOpen));
            menuButton.setAttribute('aria-label', isOpen ? 'Abrir menú' : 'Cerrar menú');
            navigation.classList.toggle('is-open', !isOpen);
        });
        document.addEventListener('keydown', (event) => {
            if (event.key === 'Escape' && navigation.classList.contains('is-open')) {
                navigation.classList.remove('is-open');
                menuButton.setAttribute('aria-expanded', 'false');
                menuButton.setAttribute('aria-label', 'Abrir menú');
                menuButton.focus();
            }
        });
    }

    // Órbita: datos procedentes de core/data.py, insertados con json_script.
    const orbit = document.querySelector('[data-orbit]');
    const areaJSON = document.getElementById('areas-json');
    if (orbit && areaJSON) {
        const areas = JSON.parse(areaJSON.textContent);
        const tabs = [...orbit.querySelectorAll('[role="tab"][data-area]')];
        const panel = document.getElementById('linea-detalle');
        const title = orbit.querySelector('[data-line-title]');
        const description = orbit.querySelector('[data-line-description]');
        const accent = orbit.querySelector('.orbit-description-accent');
        const colors = { clima: '#bc8c38', muografia: '#58b7cb', humedad: '#6bb387', instrumentacion: '#a994ea', simulacion: '#8eace8' };

        function activate(tab, moveFocus = false) {
            const area = areas.find((item) => item.code === tab.dataset.area);
            if (!area) return;
            tabs.forEach((button) => {
                const active = button === tab;
                button.setAttribute('aria-selected', String(active));
                button.tabIndex = active ? 0 : -1;
            });
            title.textContent = area.name;
            description.textContent = area.descripcion;
            panel.setAttribute('aria-labelledby', tab.id);
            accent.style.backgroundColor = colors[area.code] || '#58b7cb';
            if (moveFocus) tab.focus();
        }

        tabs.forEach((tab, index) => {
            tab.addEventListener('click', () => activate(tab));
            tab.addEventListener('keydown', (event) => {
                if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft' && event.key !== 'Home' && event.key !== 'End') return;
                event.preventDefault();
                let target = index;
                if (event.key === 'ArrowRight') target = (index + 1) % tabs.length;
                if (event.key === 'ArrowLeft') target = (index - 1 + tabs.length) % tabs.length;
                if (event.key === 'Home') target = 0;
                if (event.key === 'End') target = tabs.length - 1;
                activate(tabs[target], true);
            });
        });
        if (tabs.length) activate(tabs[0]);
    }

    // Ventanas de perfil: <dialog> nativo, sin librerías.
    document.querySelectorAll('[data-open-dialog]').forEach((button) => {
        button.addEventListener('click', () => {
            const dialog = document.getElementById(button.dataset.openDialog);
            if (dialog) dialog.showModal();
        });
    });
    document.querySelectorAll('[data-close-dialog]').forEach((button) => {
        button.addEventListener('click', () => button.closest('dialog')?.close());
    });
    document.querySelectorAll('dialog.member-dialog').forEach((dialog) => {
        dialog.addEventListener('click', (event) => {
            if (event.target === dialog) dialog.close();
        });
    });

    // Copia de referencias bibliográficas existentes.
    document.querySelectorAll('[data-copy]').forEach((button) => {
        button.addEventListener('click', async () => {
            try {
                await navigator.clipboard.writeText(button.dataset.copy);
                button.textContent = 'Cita copiada';
                button.setAttribute('aria-label', 'Cita copiada al portapapeles');
            } catch {
                button.textContent = 'No se pudo copiar';
            }
        });
    });
});
