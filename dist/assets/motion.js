/* Adapted from Matteo Vanzini (MIT), templates-bnb-website/src/components/tour/Tour.tsx,
   and 8B (MIT), architecture-website-template/nextjs/lib/motion/kit.js.
   Full licenses: ../THIRD_PARTY_NOTICES.txt */
(function(g){
  'use strict';
  function smootherstep(x){const t=Math.max(0,Math.min(x,1));return t*t*t*(t*(t*6-15)+10)}
  // Adapted from 8B kit.track: normalized progress between viewport-relative anchors.
  function scrollProgress(rect,vh,start=[0,.9],end=[1,.25]){
    const d0=rect.top+rect.height*start[0]-vh*start[1],d1=rect.top+rect.height*end[0]-vh*end[1];
    return d1===d0?(d0<=0?1:0):Math.min(1,Math.max(0,-d0/(d1-d0)));
  }
  function reveal(){
    if(!('IntersectionObserver' in g)||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
    const nodes=[...document.querySelectorAll('[data-reveal]')];
    const obs=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('is-visible');obs.unobserve(e.target)}}),{threshold:.06});
    nodes.forEach(n=>{if(n.getBoundingClientRect().top>innerHeight){n.classList.add('reveal-pending');obs.observe(n)}});
  }
  g.KhanMotion={smootherstep,scrollProgress,reveal};
})(window);
