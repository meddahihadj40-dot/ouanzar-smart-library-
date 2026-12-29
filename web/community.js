'use strict';
// V2.20 staff cards: requested books, activities with registrations, heritage corner.
(() => {
  const { h, card, btn, api, base, report } = window.slr1;
  const guard = (out, fn) => async () => { try { out.textContent = ''; await fn(); } catch (e) { report(out, e); } };
  const input = (id, label, type = 'text') => h('input', { id, type, placeholder: label, 'aria-label': label, dir: 'auto' });
  const area = (id, label) => h('textarea', { id, placeholder: label, 'aria-label': label, dir: 'auto', rows: 4, style: 'width:100%' });
  const line = (text, ...buttons) => h('div', { class: 'row', dir: 'auto' }, text, ...buttons);

  function wishCard() {
    const msg = h('p', { class: 'notice' }), list = h('div', { id: 'wishList' });
    const load = guard(msg, async () => {
      const d = await api('/api/v2/wishes');
      list.replaceChildren(...(d.items.length ? d.items.map(w => line(`${w.count} × ${w.title}${w.author ? ' — ' + w.author : ''}`,
        btn('✓ Traité', guard(msg, async () => { await api('/api/v2/wishes/' + w.id, { method: 'DELETE' }); await load(); }), 'secondary')))
        : ['Aucune demande']));
    });
    load();
    return card('🔎 Livres demandés par les visiteurs', btn('Actualiser', load, 'secondary'), list, msg);
  }

  function activityCard() {
    const msg = h('p', { class: 'notice', id: 'actMsg' }), list = h('div', { id: 'actList' });
    const ar = input('actAr', 'العنوان بالعربية'), fr = input('actFr', 'Titre en français'), day = input('actDay', 'Date', 'date'),
      time = input('actTime', 'Heure (14:00)'), seats = input('actSeats', 'Places', 'number');
    const load = guard(msg, async () => {
      const d = await api('/api/v2/activities');
      list.replaceChildren(...(d.items.length ? d.items.map(a => {
        const names = h('div', {});
        return h('div', {}, line(`${a.day} ${a.time} · ${a.title_ar || a.title_fr} · ${a.capacity - a.places_left}/${a.capacity} inscrits`,
          btn('👥 Inscrits', guard(msg, async () => {
            const r = await api(`/api/v2/activities/${a.id}/registrations`);
            names.replaceChildren(...(r.items.length ? r.items.map(x => line(`• ${x.name} · ${x.contact}`,
              btn('Retirer', guard(msg, async () => { await api('/api/v2/registrations/' + x.id, { method: 'DELETE' }); await load(); }), 'secondary')))
              : ['Personne pour le moment']));
          }), 'secondary'),
          btn('Supprimer', guard(msg, async () => {
            if (!confirm('Supprimer cette activité et ses inscriptions ?')) return;
            await api('/api/v2/activities/' + a.id, { method: 'DELETE' }); await load();
          }), 'secondary')), names);
      }) : ['Aucune activité à venir']));
    });
    const save = guard(msg, async () => {
      if (!(ar.value.trim() || fr.value.trim()) || !day.value || !(+seats.value > 0)) throw new Error('Saisissez un titre, une date et le nombre de places.');
      await api('/api/v2/activities', { json: { title_ar: ar.value, title_fr: fr.value, day: day.value, time: time.value, capacity: +seats.value } });
      ar.value = fr.value = time.value = seats.value = ''; await load(); msg.textContent = 'Activité publiée';
    });
    load();
    return card('🗓️ Activités et inscriptions', h('div', { class: 'row' }, ar, fr, day, time, seats, btn('Publier l’activité', save)), list, msg);
  }

  function heritageCard() {
    const msg = h('p', { class: 'notice', id: 'herMsg' }), list = h('div', {});
    const ar = input('herAr', 'العنوان'), fr = input('herFr', 'Titre en français'), textAr = area('herTextAr', 'النص بالعربية'),
      textFr = area('herTextFr', 'Texte en français'), credit = input('herCredit', 'Source / crédit photo'),
      photo = h('input', { type: 'file', accept: 'image/*', id: 'herPhoto' }), removePhoto = btn('Retirer la photo', guard(msg, async () => {
        await api('/api/v2/heritage/' + editing + '/image', { method: 'DELETE' }); await load(); msg.textContent = 'Photo retirée';
      }), 'secondary');
    let editing = null;
    const clear = () => {
      editing = null;
      ar.value = fr.value = textAr.value = textFr.value = credit.value = photo.value = '';
      removePhoto.style.display = 'none';
    };
    const load = guard(msg, async () => {
      const d = await api('/api/v2/heritage');
      list.replaceChildren(...d.items.map(x => line(`${x.image ? '🖼️ ' : ''}${x.title_ar}`,
        btn('✏️ Modifier', () => {
          editing = x.id; ar.value = x.title_ar; fr.value = x.title_fr || '';
          textAr.value = x.text_ar; textFr.value = x.text_fr || ''; credit.value = x.credit || '';
          removePhoto.style.display = x.image ? '' : 'none';
          msg.textContent = 'Modification de la fiche n° ' + x.id;
        }, 'secondary'),
        btn('Supprimer', guard(msg, async () => {
          if (!confirm('Supprimer cette fiche ?')) return;
          await api('/api/v2/heritage/' + x.id, { method: 'DELETE' }); await load();
        }), 'secondary'))));
    });
    const save = guard(msg, async () => {
      if (ar.value.trim().length < 2 || textAr.value.trim().length < 2) throw new Error('Le titre et le texte en arabe sont obligatoires.');
      const payload = { title_ar: ar.value, title_fr: fr.value, text_ar: textAr.value, text_fr: textFr.value, credit: credit.value };
      const wasEditing = !!editing;
      const id = editing || (await api('/api/v2/heritage', { json: payload })).id;
      if (wasEditing) await api('/api/v2/heritage/' + id, { method: 'PUT', json: payload });
      if (photo.files[0]) { const f = new FormData(); f.append('image', photo.files[0]); await api(`/api/v2/heritage/${id}/image`, { body: f }); }
      clear(); await load(); msg.textContent = wasEditing ? 'Fiche mise à jour' : 'Fiche publiée';
    });
    clear(); load();
    return card('🏺 كنوز سعيدة · Trésors de Saïda', h('p', { class: 'notice' }, 'Publiez uniquement des textes vérifiés et des photos dont vous avez le droit.'),
      h('div', { class: 'row' }, ar, fr), textAr, textFr, h('div', { class: 'row' }, credit, photo, removePhoto, btn('Publier la fiche', save)), list, msg);
  }

  const earlier = window.slr1.adminExtra;
  window.slr1.adminExtra = root => { earlier?.(root); root.append(wishCard(), activityCard(), heritageCard()); };
})();
