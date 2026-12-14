(() => {
    if (new URLSearchParams(window.location.search).get('lang') !== 'fr') {
        return;
    }

    const shortcuts = document.querySelector('.contact-shortcuts');
    const enquiry = shortcuts.querySelector('.contact-shortcuts-enquiry');
    const whatsapp = shortcuts.querySelector('.contact-shortcuts-whatsapp');
    shortcuts.lang = 'fr';
    shortcuts.setAttribute('aria-label', 'Raccourcis de contact');
    enquiry.textContent = 'Demander un séjour';
    enquiry.href = '/contact.html?lang=fr#enquiry';
    whatsapp.setAttribute('aria-label', 'Écrire sur WhatsApp');
    whatsapp.title = 'Écrire sur WhatsApp';
})();
