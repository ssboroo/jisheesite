/* Original progressive renderer for the KHAN architectural image sequences. */
(function(){
  'use strict';
  const groups={tower:36,garden:24,'home-1':12,'home-2':12,'home-3':12,walk:14};
  const base=window.KhanAsset?window.KhanAsset('assets/renders/'):new URL('assets/renders/',document.baseURI).href;
  const manifest=Promise.resolve(window.KhanRenderManifest).then(m=>!!m&&m.cameraPositions===110&&m.frames===220&&Object.keys(groups).every(k=>m.groups[k]===groups[k])).catch(()=>false);
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  const path=(g,l,i)=>base+g+'-'+l+'-'+String(i).padStart(2,'0')+'.jpg';
  function load(src){return new Promise((resolve,reject)=>{const img=new Image();img.onload=()=>resolve(src);img.onerror=reject;img.src=src})}
  function init(root){
    let group=root.dataset.sequence, count=groups[group], index=0, light=0, ready=false, generation=0, active=false, down=null;
    const stage=root.querySelector('.frame-stage'),gold=root.querySelector('.frame-gold'),night=root.querySelector('.frame-night'),angle=root.querySelector('.frame-angle'),lighting=root.querySelector('.frame-light'),label=root.querySelector('.frame-number'),state=root.querySelector('.frame-status'),prev=root.querySelector('.frame-prev'),next=root.querySelector('.frame-next'),selector=root.querySelector('.frame-group'),fallback=root.dataset.fallback;
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
    const lightButtons=document.createElement('div');lightButtons.className='frame-light-presets';for(const [label,value] of [['Орой',0],['Шөнө',100]]){const b=document.createElement('button');b.type='button';b.textContent=label;b.dataset.lightPreset=String(value);b.onclick=()=>setLight(value);lightButtons.append(b)}lighting.parentElement.append(lightButtons);const presets=[...lightButtons.querySelectorAll('button')];const controls=[angle,lighting,prev,next,...presets];
    controls.forEach(b=>b.disabled=true);stage.setAttribute('aria-busy','true');
    function status(message){state.textContent=message}
    function setLight(value){light=clamp(Number(value)||0,0,100);lighting.value=String(light);night.style.setProperty('opacity',String(light/100),'important');lighting.setAttribute('aria-valuetext',light===0?'Орой':light===100?'Шөнө':light+'%');presets.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.lightPreset)===light)));}function updateLabel(){angle.max=String(count-1);angle.value=String(index);label.textContent=(index+1)+' / '+count;setLight(light)}
    function preload(){for(const d of [-1,1]){const i=(index+d+count)%count;for(const l of ['gold','night']){const img=new Image();img.src=path(group,l,i)}}}
    async function display(){
      updateLabel();if(!ready||!active)return;
      const token=++generation;
      try{const [g,n]=await Promise.all([load(path(group,'gold',index)),load(path(group,'night',index))]);if(token!==generation)return;gold.src=g;night.src=n;gold.hidden=night.hidden=false;root.classList.add('has-frames');setLight(light);status('');stage.setAttribute('aria-busy','false');preload()}
      catch{if(token===generation){status('Дүрслэл ачаалсангүй. Шууд 3D горим ашиглана уу.');stage.setAttribute('aria-busy','false')}}
    }
    function change(delta){index=group==='walk'||group==='garden'?clamp(index+delta,0,count-1):(index+delta+count)%count;display()}
    function activate(){if(active)return;active=true;manifest.then(ok=>{ready=ok;stage.setAttribute('aria-busy','false');if(!ok){status('Олон өнцгийн зураг нийтлэгдээгүй. Бодит хугацааны 3D горим боломжтой.');return}controls.forEach(b=>b.disabled=false);display()})}
    if(fallback)load(base+fallback+'.jpg').then(src=>{if(!root.classList.contains('has-frames')){gold.src=src;gold.hidden=false}}).catch(()=>{});
    if(selector)selector.onchange=e=>{if(!groups[e.target.value])return;group=e.target.value;count=groups[group];index=0;generation++;root.classList.remove('has-frames');gold.hidden=night.hidden=true;display();if(!ready)load(base+'plan-'+group.slice(-1)+'.jpg').then(src=>{if(group===e.target.value){gold.src=src;gold.hidden=false}}).catch(()=>{})};
    prev.onclick=()=>change(-1);next.onclick=()=>change(1);
    angle.oninput=()=>{index=Number(angle.value);display()};
    lighting.addEventListener('input',()=>setLight(lighting.value));lighting.addEventListener('change',()=>setLight(lighting.value));
    stage.addEventListener('keydown',e=>{if(!ready)return;if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();change(e.key==='ArrowLeft'?-1:1)}});
    stage.addEventListener('pointerdown',e=>{if(!ready)return;down={x:e.clientX,i:index};stage.setPointerCapture(e.pointerId)});
    stage.addEventListener('pointermove',e=>{if(!down||!ready)return;const steps=Math.round((down.x-e.clientX)/22);const i=group==='walk'||group==='garden'?clamp(down.i+steps,0,count-1):((down.i+steps)%count+count)%count;if(i!==index){index=i;display()}});
    ['pointerup','pointercancel','lostpointercapture'].forEach(k=>stage.addEventListener(k,()=>down=null));
    updateLabel();if(reduced)night.style.transition='none';
    if('IntersectionObserver'in window){const io=new IntersectionObserver(entries=>{if(entries[0].isIntersecting){io.disconnect();activate()}},{rootMargin:'240px'});io.observe(root)}else activate();
  }
  document.querySelectorAll('[data-sequence]').forEach(init);
})();