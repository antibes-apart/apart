(() => {
    const fields = ['arrival', 'departure', 'guests', 'full_name', 'email', 'note'];
    const params = new URLSearchParams(location.search);
    const locale = params.get('lang') === 'fr' ? 'fr' : 'en';
    const section = document.querySelector('#enquiry-form');
    const template = document.querySelector(`template[data-enquiry-locale="${locale}"]`);
    if (!section || !template) {
        return;
    }

    const content = template.content.cloneNode(true);
    const form = content.querySelector('form');
    const status = content.querySelector('[role="status"]');
    const submit = form.querySelector('button');
    // Only validated date pairs may be prefilled. Nothing is submitted automatically.
    const arrival = params.get('arrival');
    const departure = params.get('departure');
    const validDate = value => {
        if (!value || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
        const day = new Date(value + 'T00:00:00Z');
        return !Number.isNaN(day.getTime()) && day.toISOString().slice(0, 10) === value;
    };
    const parts = Object.fromEntries(new Intl.DateTimeFormat('en-CA', {
        timeZone: 'Europe/Paris', year: 'numeric', month: '2-digit', day: '2-digit'
    }).formatToParts(new Date()).map(part => [part.type, part.value]));
    const today = [parts.year, parts.month, parts.day].join('-');
    if (validDate(arrival) && validDate(departure) && arrival >= today && departure > arrival &&
        Date.parse(departure) - Date.parse(today) <= 731 * 86400000 &&
        form.elements.namedItem('arrival') && form.elements.namedItem('departure')) {
        form.elements.namedItem('arrival').value = arrival;
        form.elements.namedItem('departure').value = departure;
        const hint = document.createElement('p');
        hint.id = 'suggested-event-dates';
        hint.textContent = locale === 'fr'
            ? 'Dates proposées pour l’ensemble de l’événement. Modifiez-les selon votre séjour ; aucune disponibilité n’est garantie.'
            : 'Suggested dates cover the whole event. Edit them to fit your stay; availability is not guaranteed.';
        form.before(hint);
        for (const name of ['arrival', 'departure']) {
            form.elements.namedItem(name).setAttribute('aria-describedby', hint.id);
        }
    }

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

