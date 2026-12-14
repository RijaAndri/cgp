function initHeaderScroll() {
  const header = document.querySelector('[data-header]');
  if (!header) return;

  window.addEventListener('scroll', () => {
    const isScrolled = window.scrollY > 8;
    header.classList.toggle('is-scrolled', isScrolled);
  }, { passive: true });
}

function initMobileMenu() {
  const menuToggle = document.querySelector('[data-menu-toggle]');
  const nav = document.querySelector('[data-nav]');

  if (!menuToggle || !nav) return;

  const toggleMenu = (open) => {
    menuToggle.classList.toggle('is-open', open);
    nav.classList.toggle('is-open', open);
    menuToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  };

  menuToggle.addEventListener('click', () => {
    const isOpen = nav.classList.contains('is-open');
    toggleMenu(!isOpen);
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && nav.classList.contains('is-open')) {
      toggleMenu(false);
      menuToggle.focus();
    }
  });

  nav.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => {
      toggleMenu(false);
    });
  });

  document.addEventListener('click', (e) => {
    if (
      nav.classList.contains('is-open') &&
      !nav.contains(e.target) &&
      !menuToggle.contains(e.target)
    ) {
      toggleMenu(false);
    }
  });
}

function initNavScrollSpy() {
  const navLinks = document.querySelectorAll('[data-nav-link]');
  const sections = document.querySelectorAll('main > section[id]');

  if (navLinks.length === 0 || sections.length === 0) return;

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          const id = entry.target.id;
          navLinks.forEach((link) => {
            link.classList.toggle('is-active', link.href.endsWith(`#${id}`));
          });
        }
      });
    },
    { rootMargin: '-40% 0px -55% 0px' } // narrow band near mid-viewport marks the "active" section
  );

  sections.forEach((section) => {
    observer.observe(section);
  });
}

function initScrollReveal() {
  const reveals = document.querySelectorAll('[data-reveal]');

  if (reveals.length === 0 || !('IntersectionObserver' in window)) return;
  // Hidden-until-revealed only once this script runs: if it fails to load, content stays visible.
  document.documentElement.classList.add('reveal-ready');

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    },
    { rootMargin: '0px 0px -10% 0px' }
  );

  reveals.forEach((el) => {
    observer.observe(el);
  });
}

function initFooterYear() {
  document.querySelectorAll('[data-year]').forEach((el) => {
    el.textContent = new Date().getFullYear();
  });
}

initHeaderScroll();
initMobileMenu();
initNavScrollSpy();
initScrollReveal();
initFooterYear();
