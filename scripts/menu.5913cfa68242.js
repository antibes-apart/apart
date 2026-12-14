const toggle = document.querySelector('.menu-toggle');
const navLinks = document.querySelector('.nav-links');

if (toggle && navLinks) {
  toggle.closest('nav').classList.add('interactive');
  toggle.addEventListener('click', () => {
    toggle.setAttribute('aria-expanded', String(navLinks.classList.toggle('open')));
  });
}

const brand = document.querySelector('.navbar .logo');
if (brand && new URLSearchParams(window.location.search).get('lang') === 'fr') {
  brand.href = '/?lang=fr';
}
