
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

// ── 动图演示器：播放 / 暂停 / 逐帧 / 点选步骤 ──
document.querySelectorAll('figure.anim').forEach(fig=>{
  const img = fig.querySelector('.anim-frame');
  const dataEl = (fig.nextElementSibling &&
                  fig.nextElementSibling.classList.contains('anim-data'))
                 ? fig.nextElementSibling : null;
  let labels = [];
  try{ labels = JSON.parse(dataEl ? dataEl.textContent : '[]'); }catch(e){}
  const n = parseInt(fig.dataset.n,10) || labels.length || 1;
  const delay = parseInt(fig.dataset.delay,10) || 800;
  const key = fig.dataset.key;
  const playBtn = fig.querySelector('.anim-play');
  const bigBtn = fig.querySelector('.anim-big');
  const fill = fig.querySelector('.anim-fill');
  const count = fig.querySelector('.anim-count');
  const cap = fig.querySelector('.anim-caption');
  const stepBtns = [...fig.querySelectorAll('.anim-steps button')];
  let i = 0, timer = null;

  function src(k){ return '../assets/anim/' + key + '/f' + String(k).padStart(2,'0') + '.png'; }
  // 预加载全部帧，切帧不闪
  for(let k=0;k<n;k++){ const p=new Image(); p.src=src(k); }

  function show(k){
    i = ((k % n) + n) % n;
    img.src = src(i);
    img.alt = (labels[i] || ('第 '+(i+1)+' 帧'));
    fill.style.width = ((i+1)/n*100).toFixed(1) + '%';
    count.textContent = (i+1) + ' / ' + n;
    cap.innerHTML = '<b>第 '+(i+1)+' 步</b><span></span>';
    cap.querySelector('span').textContent = labels[i] || '';
    stepBtns.forEach((b,j)=>b.classList.toggle('on', j===i));
  }
  function play(){
    if(timer) return;
    fig.classList.add('playing');
    playBtn.textContent = '⏸ 暂停';
    timer = setInterval(()=>show(i+1), delay);
  }
  function pause(){
    if(!timer) return;
    clearInterval(timer); timer=null;
    fig.classList.remove('playing');
    playBtn.textContent = '▶ 播放';
  }
  playBtn.addEventListener('click',()=> timer ? pause() : play());
  bigBtn.addEventListener('click',e=>{ e.stopPropagation(); play(); });
  fig.querySelector('.anim-stage').addEventListener('click',()=> timer ? pause() : play());
  fig.querySelector('.anim-prev').addEventListener('click',()=>{ pause(); show(i-1); });
  fig.querySelector('.anim-next').addEventListener('click',()=>{ pause(); show(i+1); });
  stepBtns.forEach(b=>b.addEventListener('click',()=>{ pause(); show(parseInt(b.dataset.i,10)); }));
  // 离屏时自动暂停，省资源
  if('IntersectionObserver' in window){
    new IntersectionObserver(es=>{ if(es[0].isIntersecting===false) pause(); },
                             {threshold:0.05}).observe(fig);
  }
  show(0);
});
