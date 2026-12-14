(() => {
    const fields = ['arrival', 'departure', 'guests', 'full_name', 'email', 'note'];
    const locale = new URLSearchParams(location.search).get('lang') === 'fr' ? 'fr' : 'en';
    const section = document.querySelector('#enquiry-form');
    const template = document.querySelector(`template[data-enquiry-locale="${locale}"]`);
    if (!section || !template) {
        return;
    }

    const content = template.content.cloneNode(true);
    const form = content.querySelector('form');
    const status = content.querySelector('[role="status"]');
    const submit = form.querySelector('button');
    let sending = false;
    let accepted = false;

    function show(message, focus = true) {
        status.textContent = status.dataset[message];
        if (focus) {
            status.focus();
        }
    }

    function markField(name, invalid) {
        const field = form.elements.namedItem(name);
        const error = form.querySelector(`#${name}-error`);
        error.hidden = !invalid;
        if (invalid) {
            field.setAttribute('aria-invalid', 'true');
            field.setAttribute('aria-describedby', error.id);
        } else {
            field.removeAttribute('aria-invalid');
            field.removeAttribute('aria-describedby');
        }
    }

    const visibleFields = fields.filter(name => form.elements.namedItem(name));
    for (const name of visibleFields) {
        form.elements.namedItem(name).addEventListener('input', () => markField(name, false));
    }

    form.addEventListener('submit', async event => {
        event.preventDefault();
        if (sending || accepted || !form.reportValidity()) {
            return;
        }
        const values = new FormData(form);
        const payload = { locale, website: values.get('website') };
        for (const name of visibleFields) {
            payload[name] = values.get(name);
        }
        for (const name of visibleFields) {
            markField(name, false);
        }
        sending = true;
        submit.disabled = true;
        form.setAttribute('aria-busy', 'true');
        show('sending', false);
        try {
            const response = await fetch(form.action, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                credentials: 'omit',
                redirect: 'error',
                body: JSON.stringify(payload),
                signal: AbortSignal.timeout(15_000),
            });
            const result = await response.json();
            if (response.status === 200 && result?.ok === true) {
                accepted = true;
                form.reset();
                form.hidden = true;
                show('success');
            } else if (response.status === 422 && result?.code === 'invalid' && Array.isArray(result.fields)) {
                for (const name of visibleFields) {
                    markField(name, result.fields.includes(name));
                }
                show('invalid');
            } else {
                show(response.status === 429 ? 'limit' : 'retry');
            }
        } catch {
            show('retry');
        } finally {
            sending = false;
            submit.disabled = accepted;
            form.removeAttribute('aria-busy');
        }
    });

    section.append(content);
})();
