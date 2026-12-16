
// 侧边栏手风琴：默认折叠，点击部标题展开 / 收起
(function(){
  const toc = document.querySelector('.toc');
  if(!toc) return;
  const partLinks = [...toc.querySelectorAll('a.part')];
  const groups = partLinks.map(part => ({part, items: [], open: false}));
  const map = new Map(groups.map(g => [g.part, g]));
  let cur = null;
  [...toc.children].forEach(el => {
    if(el.matches && el.matches('a.part')) cur = map.get(el);
    else if(cur && el.matches && el.matches('a.item')) cur.items.push(el);
  });
  // 当前章节高亮（默认仍折叠，只在部标题上标记）
  const path = location.pathname.split('/').pop() || 'index.html';
  groups.forEach(g => {
    g.items.forEach(it => {
      const href = it.getAttribute('href') || '';
      if(href.split('/').pop() === path){
        it.classList.add('active');
        g.part.classList.add('has-active');
      }
    });
  });
  const KEY = 'androidbook_open_parts';
  let saved = [];
  try{ saved = JSON.parse(localStorage.getItem(KEY) || '[]') || []; }catch(e){ saved = []; }
  groups.forEach(g => {
    g.open = saved.includes(g.part.getAttribute('href') || '');
    g.part.title = '点击展开 / 折叠章节（Ctrl/⌘+点击打开部页）';
    g.part.setAttribute('aria-expanded', 'false');
  });
  function save(){
    try{
      localStorage.setItem(KEY, JSON.stringify(groups.filter(g => g.open)
        .map(g => g.part.getAttribute('href') || '')));
    }catch(e){}
  }
  function render(queryText){
    const query = (queryText || '').trim().toLowerCase();
    toc.classList.toggle('searching', !!query);
    groups.forEach(g => {
      const partMatch = !!query && g.part.textContent.toLowerCase().includes(query);
      let any = false;
      g.items.forEach(it => {
        const match = !query || partMatch || it.textContent.toLowerCase().includes(query);
        it.classList.toggle('open', query ? match : g.open);
        it.style.display = query ? (match ? '' : 'none') : '';
        if(query && match) any = true;
      });
      const showPart = !query || partMatch || any;
      g.part.style.display = showPart ? '' : 'none';
      const open = query ? showPart : g.open;
      g.part.classList.toggle('open', open);
      g.part.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }
  partLinks.forEach(part => {
    const g = map.get(part);
    part.addEventListener('click', e => {
      if(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return; // 允许新标签打开部页
      e.preventDefault();
      g.open = !g.open;
      save();
      render(q ? q.value : '');
    });
  });
  const q = document.getElementById('q');
  if(q){
    q.addEventListener('input', () => render(q.value));
  }
  render('');
})();
// 复制按钮
document.querySelectorAll('.code').forEach(box=>{
  const btn=box.querySelector('.copy'); if(!btn) return;
  btn.addEventListener('click',async()=>{
    const txt=box.querySelector('pre').innerText;
    try{ await navigator.clipboard.writeText(txt); btn.textContent='已复制'; }
    catch(e){ btn.textContent='复制失败'; }
    setTimeout(()=>btn.textContent='复制',1400);
  });
});

// ── 本页目录：扫描正文 h2/h3 生成锚点与右侧悬浮导航 ──
(function(){
  const art = document.querySelector('.content article.chapter');
  if(!art) return;
  const heads = [...art.querySelectorAll('h2, h3')];
  if(heads.length < 2) return;                  // 只有一两个小节没必要挂导航
  const box = document.createElement('div');
  box.className = 'page-toc on';
  box.innerHTML = '<button class="page-toc-btn" type="button" aria-label="本页目录" title="本页目录">' +
                  '<span class="ic">☰</span><span class="lb">本页</span>' +
                  '<span class="n">' + heads.length + '</span></button>' +
                  '<div class="page-toc-panel"><div class="hd">本页目录 · ' + heads.length + ' 节</div></div>';
  const panel = box.querySelector('.page-toc-panel');
  const links = [];
  heads.forEach((h, i) => {
    if(!h.id) h.id = 'sec-' + (i + 1);
    const a = document.createElement('a');
    a.href = '#' + h.id;
    a.textContent = h.textContent.trim();
    if(h.tagName === 'H3') a.className = 'sub';
    a.addEventListener('click', () => {
      // 交给浏览器原生的锚点跳转（配合 CSS scroll-behavior:smooth 与 scroll-margin-top），
      // 比手写 scrollTo 更稳，键盘/中键/复制链接都照常工作
      box.classList.remove('open');
      links.forEach(x => x.classList.remove('on'));
      a.classList.add('on');
    });
    panel.appendChild(a);
    links.push(a);
  });
  document.body.appendChild(box);

  const btn = box.querySelector('.page-toc-btn');
  btn.addEventListener('click', e => {
    e.stopPropagation();
    const willOpen = !box.classList.contains('open');
    box.classList.toggle('open');
    if(willOpen){
      // 展开时把当前所在小节滚进面板可视区
      const cur = panel.querySelector('a.on');
      if(cur) panel.scrollTop = Math.max(0, cur.offsetTop - panel.clientHeight / 3);
    }
  });
  document.addEventListener('click', e => {
    if(!box.contains(e.target)) box.classList.remove('open');
  });
  document.addEventListener('keydown', e => {
    if(e.key === 'Escape') box.classList.remove('open');
  });

  // 滚动时高亮当前小节
  let cur = -1;
  function sync(){
    const top = window.scrollY + 96;
    let idx = 0;
    heads.forEach((h, i) => { if(h.getBoundingClientRect().top + window.scrollY <= top) idx = i; });
    if(idx === cur) return;
    cur = idx;
    links.forEach((a, i) => a.classList.toggle('on', i === idx));
  }
  let tick = false;
  window.addEventListener('scroll', () => {
    if(tick) return;
    tick = true;
    requestAnimationFrame(() => { sync(); tick = false; });
  }, {passive:true});
  sync();
})();
