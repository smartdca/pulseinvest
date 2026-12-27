/* js/tutorial-bean.js — 教學咖啡豆
 *
 * 用法：在頁面放  <button class="tbean" data-topic="score"></button>
 * 點下去會從豆子的位置展開成全螢幕，播放該主題的 YouTube 教學短影音。
 * 新增主題：在下面 TOPICS 加一個項目，每個語言放一串 YouTube 影片 ID。
 *   - 該語言清單是空的，就自動用 en 的清單。
 *   - 清單有多支：每一輪隨機排序、每支都播到，新一輪第一支不跟上一支重複。
 */
(function(){
  var TOPICS = {
    score: {
      en: ['iDKgZO1jVBw', 'vr8MzUd0DU0', 'ygBD7CCmtM0', 'qlNzSkeGNrk'],
      zh: []
    }
  };

  var lang = (window.DCA_LANG || document.documentElement.lang || 'en').toLowerCase().indexOf('zh') === 0 ? 'zh' : 'en';
  var LABEL = { zh: '看教學影片', en: 'Watch the tutorial' };
  var SOUND = { zh: '點這裡開聲音', en: 'Tap for sound' };

  var css = '.tbean{--s:56px;display:inline-block;width:var(--s);height:var(--s);background:url(/img/bean-hint.webp) 0 0/calc(var(--s)*23) var(--s) no-repeat;border:0;padding:0;margin:0;cursor:pointer;flex:none;-webkit-tap-highlight-color:transparent;appearance:none;-webkit-appearance:none}'
  + '.tbean.hop{animation:tbean-hop .958s steps(23) 1}'
  + '@keyframes tbean-hop{to{background-position:calc(var(--s)*-23) 0}}'
  + '.tbean-row{position:relative;display:block;width:fit-content;margin:0 auto}'
  + '.tbean-row .tbean{position:absolute;left:100%;top:50%;margin-top:calc(var(--s)*-.62)}'
  + '.tb-ov{position:fixed;inset:0;z-index:100000;background:rgba(10,8,7,.96);display:flex;align-items:center;justify-content:center;clip-path:circle(0 at var(--x,50%) var(--y,50%));transition:clip-path .55s cubic-bezier(.5,0,.2,1);visibility:hidden}'
  + '.tb-ov.open{clip-path:circle(150% at var(--x,50%) var(--y,50%));visibility:visible}'
  + '.tb-ov.closing{visibility:visible}'
  + '.tb-stage{position:relative;height:100%;height:100dvh;aspect-ratio:9/16;max-width:100vw;background:#000}'
  + '.tb-stage iframe,.tb-stage #tb-yt{position:absolute;inset:0;width:100%;height:100%;border:0}'
  + '@media (min-width:700px){.tb-stage{height:88vh;border-radius:20px;overflow:hidden}}'
  + '.tb-ctl{position:absolute;z-index:3;height:44px;min-width:44px;border-radius:22px;border:0;background:rgba(0,0,0,.45);color:#fff;font:inherit;font-size:16px;display:flex;align-items:center;justify-content:center;-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);cursor:pointer}'
  + '.tb-x{top:calc(12px + env(safe-area-inset-top));right:12px;font-size:20px}'
  + '.tb-snd{top:calc(12px + env(safe-area-inset-top));left:12px;padding:0 14px;font-size:14px;display:none}'
  + '.tb-snd.show{display:flex}'
  + 'body.tb-lock{overflow:hidden}'
  + '@media (prefers-reduced-motion:reduce){.tbean.hop{animation:none}.tb-ov{transition:none}}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

  var bag = [], last = null, curTopic = null;
  function ids(topic){ var t = TOPICS[topic] || {}; return (t[lang] && t[lang].length) ? t[lang] : (t.en || []); }
  function nextId(){
    if(!bag.length){
      bag = ids(curTopic).slice();
      for(var i=bag.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=bag[i];bag[i]=bag[j];bag[j]=t;}
      if(bag.length>1 && bag[0]===last){bag.push(bag.shift());}
    }
    last = bag.shift(); return last;
  }

  // ── 豆子：出現在畫面裡才跳，每次隨機連跳 1~3 下，跳完休息 3 秒 ──
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var timers = new Map(), io = null;
  function hop(b){
    var n = 1 + Math.floor(Math.random()*3);
    b.classList.remove('hop'); void b.offsetWidth;
    b.style.animationIterationCount = n; b.classList.add('hop'); return n;
  }
  if(!reduce && 'IntersectionObserver' in window){
    io = new IntersectionObserver(function(es){
      es.forEach(function(e){
        var b = e.target;
        if(e.isIntersecting){
          if(!timers.has(b)){
            var loop = function(){ var n = hop(b); timers.set(b, setTimeout(loop, n*958 + 3000)); };
            timers.set(b, setTimeout(loop, 300));
          }
        }else{ clearTimeout(timers.get(b)); timers.delete(b); }
      });
    }, {threshold:0.8});
  }

  // ── 全螢幕播放層 ──
  var ov, snd, player = null, apiLoading = false, wantPlay = false, soundCheck = null;
  function build(){
    if(ov) return;
    ov = document.createElement('div'); ov.className = 'tb-ov'; ov.setAttribute('aria-hidden','true');
    ov.innerHTML = '<div class="tb-stage"><div id="tb-yt"></div>'
      + '<button class="tb-ctl tb-snd" type="button">🔇 ' + SOUND[lang] + '</button>'
      + '<button class="tb-ctl tb-x" type="button" aria-label="Close">✕</button></div>';
    document.body.appendChild(ov);
    snd = ov.querySelector('.tb-snd');
    snd.addEventListener('click', function(){ if(player){ player.unMute(); player.playVideo(); } snd.classList.remove('show'); });
    ov.querySelector('.tb-x').addEventListener('click', close);
    ov.addEventListener('click', function(e){ if(e.target === ov) close(); });
    document.addEventListener('keydown', function(e){ if(e.key === 'Escape' && ov.classList.contains('open')) close(); });
  }
  function loadApi(){
    if(apiLoading) return; apiLoading = true;
    var prev = window.onYouTubeIframeAPIReady;
    window.onYouTubeIframeAPIReady = function(){ if(prev) try{prev()}catch(e){} makePlayer(); };
    var s = document.createElement('script'); s.src = 'https://www.youtube.com/iframe_api'; document.head.appendChild(s);
  }
  function makePlayer(){
    player = new YT.Player('tb-yt', {
      videoId: nextId(),
      playerVars: {playsinline:1, autoplay:1, controls:0, rel:0, modestbranding:1, iv_load_policy:3, fs:0, disablekb:1},
      events: {
        onReady: function(){ if(wantPlay) startPlay(); },
        onStateChange: function(e){
          if(e.data === YT.PlayerState.ENDED){ player.loadVideoById(nextId()); }
          if(e.data === YT.PlayerState.PLAYING){ snd.classList.toggle('show', player.isMuted()); }
        }
      }
    });
  }
  function startPlay(){
    player.unMute(); player.playVideo();
    clearTimeout(soundCheck);
    soundCheck = setTimeout(function(){
      if(!player || !ov.classList.contains('open')) return;
      if(player.getPlayerState() !== YT.PlayerState.PLAYING){ player.mute(); player.playVideo(); snd.classList.add('show'); }
    }, 1200);
  }
  function open(el){
    var topic = el.getAttribute('data-topic');
    if(!ids(topic).length) return;
    build();
    if(topic !== curTopic){ curTopic = topic; bag = []; last = null; }
    var r = el.getBoundingClientRect();
    ov.style.setProperty('--x', (r.left + r.width/2) + 'px');
    ov.style.setProperty('--y', (r.top + r.height/2) + 'px');
    ov.classList.add('open'); ov.setAttribute('aria-hidden','false');
    document.body.classList.add('tb-lock');
    wantPlay = true;
    if(player && player.loadVideoById){ player.loadVideoById(nextId()); startPlay(); }
    else loadApi();
  }
  function close(){
    wantPlay = false; clearTimeout(soundCheck);
    if(player && player.pauseVideo) player.pauseVideo();
    ov.classList.add('closing'); ov.classList.remove('open'); ov.setAttribute('aria-hidden','true');
    document.body.classList.remove('tb-lock');
    setTimeout(function(){ ov.classList.remove('closing'); }, 560);
    snd.classList.remove('show');
  }

  function init(){
    [].slice.call(document.querySelectorAll('.tbean')).forEach(function(b){
      if(b.__tb) return; b.__tb = 1;
      b.setAttribute('type','button'); b.setAttribute('aria-label', LABEL[lang]);
      b.addEventListener('click', function(){ open(b); });
      b.addEventListener('animationend', function(){ b.classList.remove('hop'); });
      if(io) io.observe(b);
    });
  }
  if(document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
