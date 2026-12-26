/* تتبّع نقرات المكالمة على الرئيسية — مفيش أي بيانات شخصية في الحدث. */
(function(){
  function track(event,props){
    try{ if(window.posthog&&window.posthog.capture){window.posthog.capture(event,props||{});} }catch(e){}
  }
  document.addEventListener('click',function(e){
    var a=e.target.closest('#services [data-track]'); if(!a) return;
    track(a.getAttribute('data-track')==='call'?'call_tap':'whatsapp_tap',{from:a.getAttribute('data-from')||'services'});
  });
})();
