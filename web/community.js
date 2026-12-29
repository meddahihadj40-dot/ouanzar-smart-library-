'use strict';
// V2.20 staff cards: requested books and activities with registrations.
(() => {
  const { h, card, btn, api, base, report } = window.slr1;
  const guard = (out, fn) => async () => { try { out.textContent = ''; await fn(); } catch (e) { report(out, e); } };
  const input = (id, label, type = 'text') => h('input', { id, type, placeholder: label, 'aria-label': label, dir: 'auto' });
  const line = (text, ...buttons) => h('div', { class: 'row', dir: 'auto' }, text, ...buttons);

  function wishCard() {
    const msg = h('p', { class: 'notice' }), list = h('div', { id: 'wishList' });
    const load = guard(msg, async () => {
      const d = await api('/api/v2/wishes');
      list.replaceChildren(...(d.items.length ? d.items.map(w => line(`${w.count} Ã— ${w.title}${w.author ? ' â€” ' + w.author : ''}`,
        btn('âœ“ TraitÃ©', guard(msg, async () => { await api('/api/v2/wishes/' + w.id, { method: 'DELETE' }); await load(); }), 'secondary')))
        : ['Aucune demande']));
    });
    load();
    return card('ðŸ”Ž Livres demandÃ©s par les visiteurs', btn('Actualiser', load, 'secondary'), list, msg);
  }

  function activityCard() {
    const msg = h('p', { class: 'notice', id: 'actMsg' }), list = h('div', { id: 'actList' });
    const ar = input('actAr', 'Ø§Ù„Ø¹Ù†ÙˆØ§Ù† Ø¨Ø§Ù„Ø¹Ø±Ø¨ÙŠØ©'), fr = input('actFr', 'Titre en franÃ§ais'), day = input('actDay', 'Date', 'date'),
      time = input('actTime', 'Heure (14:00)'), seats = input('actSeats', 'Places', 'number');
    const load = guard(msg, async () => {
      const d = await api('/api/v2/activities');
      list.replaceChildren(...(d.items.length ? d.items.map(a => {
        const names = h('div', {});
        return h('div', {}, line(`${a.day} ${a.time} Â· ${a.title_ar || a.title_fr} Â· ${a.capacity - a.places_left}/${a.capacity} inscrits`,
          btn('ðŸ‘¥ Inscrits', guard(msg, async () => {
            const r = await api(`/api/v2/activities/${a.id}/registrations`);
            names.replaceChildren(...(r.items.length ? r.items.map(x => line(`â€¢ ${x.name} Â· ${x.contact}`,
              btn('Retirer', guard(msg, async () => { await api('/api/v2/registrations/' + x.id, { method: 'DELETE' }); await load(); }), 'secondary')))
              : ['Personne pour le moment']));
          }), 'secondary'),
          btn('Supprimer', guard(msg, async () => {
            if (!confirm('Supprimer cette activitÃ© et ses inscriptions ?')) return;
            await api('/api/v2/activities/' + a.id, { method: 'DELETE' }); await load();
          }), 'secondary')), names);
      }) : ['Aucune activitÃ© Ã  venir']));
    });
    const save = guard(msg, async () => {
      if (!(ar.value.trim() || fr.value.trim()) || !day.value || !(+seats.value > 0)) throw new Error('Saisissez un titre, une date et le nombre de places.');
      await api('/api/v2/activities', { json: { title_ar: ar.value, title_fr: fr.value, day: day.value, time: time.value, capacity: +seats.value } });
      ar.value = fr.value = time.value = seats.value = ''; await load(); msg.textContent = 'ActivitÃ© publiÃ©e';
    });
    load();
    return card('ðŸ—“ï¸ ActivitÃ©s et inscriptions', h('div', { class: 'row' }, ar, fr, day, time, seats, btn('Publier lâ€™activitÃ©', save)), list, msg);
  }

  const earlier = window.slr1.adminExtra;
  window.slr1.adminExtra = root => { earlier?.(root); root.append(wishCard(), activityCard()); };
})();
