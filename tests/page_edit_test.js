const sleep = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 60 && !document.getElementById('status').textContent.includes('saved'); i++) await sleep(100);
const out = {};
const row = id => document.querySelector('.row[data-id="' + id + '"]');
out.rows = document.querySelectorAll('.row').length;
out.badgesOnTom = [...row('cddb61ae').querySelectorAll('.badge')].map(b => b.textContent);
row('89dc0a30').querySelector('input[type=checkbox]').click();
row('582e071b').querySelector('.who').click();          // click the name also ticks
row('582e071b').querySelector('.who').click();          // and again unticks
row('cddb61ae').querySelector('.editbtn').click();
let inp = row('cddb61ae').querySelector('input[data-k=first]'); inp.value = 'Tom'; inp.dispatchEvent(new Event('input'));
inp = row('cddb61ae').querySelector('input[data-k=prefix]'); inp.value = 'Dr'; inp.dispatchEvent(new Event('input'));
inp = row('cddb61ae').querySelector('input[data-k=last]'); inp.value = 'Smith'; inp.dispatchEvent(new Event('input'));
[...row('cddb61ae').querySelectorAll('.ed button')].find(b => b.textContent === '+ number').click();
const ni = [...row('cddb61ae').querySelectorAll('input[data-k=phones]')].pop(); ni.value = '+44 7700 900555'; ni.dispatchEvent(new Event('input'));
// edit then undo on another contact: must not stay marked as edited
row('b0aa9bb8').querySelector('.editbtn').click();
inp = row('b0aa9bb8').querySelector('input[data-k=first]'); inp.value = 'Mike'; inp.dispatchEvent(new Event('input'));
out.mikeEditedBefore = row('b0aa9bb8').classList.contains('edited');
[...row('b0aa9bb8').querySelectorAll('.ed button')].find(b => b.textContent === 'Undo my changes').click();
out.mikeEditedAfter = row('b0aa9bb8').classList.contains('edited');
await sleep(1500);
out.status = document.getElementById('status').textContent;
out.tomName = row('cddb61ae').querySelector('.nm').textContent;
const f = document.getElementById('filter');
f.value = 'dup'; f.dispatchEvent(new Event('change'));
out.dupGroups = document.querySelectorAll('.sep').length; out.dupRows = document.querySelectorAll('#list .row').length;
f.value = 'ticked'; f.dispatchEvent(new Event('change')); out.tickedRows = document.querySelectorAll('#list .row').length;
f.value = 'all'; f.dispatchEvent(new Event('change'));
const q = document.getElementById('q'); q.value = 'jansen'; q.dispatchEvent(new Event('input'));
out.searchJansen = document.querySelectorAll('#list .row').length;
q.value = '0000 0006'; q.dispatchEvent(new Event('input')); out.searchNumber = document.querySelectorAll('#list .row').length;
q.value = 'مریم'; q.dispatchEvent(new Event('input')); out.searchPersian = document.querySelectorAll('#list .row').length;
return JSON.stringify(out);
