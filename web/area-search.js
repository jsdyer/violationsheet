const lookup = document.getElementById('area-filter');
lookup.hidden=lookup.labels[0].hidden=false;
const entries = [...document.querySelectorAll('.places li')];
const fold = text => text.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'').trim();
const matches = document.getElementById('area-matches');
const panel = document.createElement('div');
panel.className = 'chips';
matches.after(panel);
lookup.oninput = () => {
  const key = fold(lookup.value);
  const hits = [];
  for (const entry of entries) {
    entry.hidden = !fold(entry.querySelector('a').textContent).includes(key);
    if (!entry.hidden) hits.push(entry);
  }
  matches.textContent = !key ? '' : hits.length ? hits.length+' in the list below' : 'No matches. Try a shorter name.';
  panel.replaceChildren(...(key ? hits.slice(0,3).map(item=>item.querySelector('a').cloneNode(true)) : []));
};
lookup.onkeydown = event => {
  if (event.key==='Enter') panel.querySelector('a')?.focus();
};
