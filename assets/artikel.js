document.addEventListener('DOMContentLoaded', () => {
  const content = document.querySelector('.article-content');
  if (!content) return;

  const headings = Array.from(content.querySelectorAll('h2'));
  // Tampilkan TOC hanya jika artikel punya minimal 2 subjudul H2
  if (headings.length < 2) return;

  const usedIds = new Set();
  const makeId = (text, index) => {
    let base = text
      .toLowerCase()
      .replace(/[^a-z0-9\s-]/g, '')
      .trim()
      .replace(/\s+/g, '-')
      .slice(0, 50);
    if (!base) base = `bagian-${index + 1}`;
    let id = base;
    let n = 2;
    while (usedIds.has(id) || document.getElementById(id)) {
      id = `${base}-${n++}`;
    }
    usedIds.add(id);
    return id;
  };

  const toc = document.createElement('details');
  toc.className = 'article-toc';
  // Di desktop langsung terbuka; di HP tertutup agar tidak menghabiskan layar awal
  if (window.innerWidth >= 768) {
    toc.setAttribute('open', '');
  }

  const summary = document.createElement('summary');
  summary.textContent = 'Daftar Isi';
  toc.appendChild(summary);

  const list = document.createElement('ol');
  headings.forEach((h2, idx) => {
    if (!h2.id) {
      h2.id = makeId(h2.textContent, idx);
    }
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.href = `#${h2.id}`;
    a.textContent = h2.textContent.trim();
    li.appendChild(a);
    list.appendChild(li);
  });

  toc.appendChild(list);
  content.insertBefore(toc, content.firstChild);
});
