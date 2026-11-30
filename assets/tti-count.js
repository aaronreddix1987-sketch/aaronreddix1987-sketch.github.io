/* TTI visit counter. Privacy-friendly: no cookies, no IP or personal data stored by TTI,
   only anonymous totals per page, per utm_source and per post id. Counts live at
   abacus.jasoncameron.dev (free, no account). Own tests: open any page once with ?tti_nocount=1. */
(function(){
  try{
    var NS='tti-site-aaronreddix', API='https://abacus.jasoncameron.dev/hit/'+NS+'/';
    var q=new URLSearchParams(location.search);
    if(q.get('tti_nocount')==='1'){localStorage.setItem('tti_nocount','1');return;}
    if(q.get('tti_nocount')==='0'){localStorage.removeItem('tti_nocount');}
    if(localStorage.getItem('tti_nocount')==='1'||navigator.webdriver)return;
    var clean=function(s,n){return String(s||'').toLowerCase().replace(/[^a-z0-9-]/g,'').slice(0,n||24);};
    var page=clean(location.pathname.replace(/^\/+|\.html$/g,'').replace(/\/index$/,'').replace(/\//g,'-'),40)||'index';
    var SRC=['facebook','instagram','linkedin','tiktok','youtube','press','email','threads','x','google','nextdoor','reddit','podcast','qr'];
    var src=clean(q.get('utm_source')), content=clean(q.get('utm_content'),8);
    var campaign=q.get('utm_campaign');
    var CAMPAIGNS=['tti_missed_call_review','tti_digital_catalog'];
    var referenceKey='ttic_checkout_campaign';
    if(q.has('utm_source')){
      if(SRC.indexOf(src)!==-1&&CAMPAIGNS.indexOf(campaign)!==-1){
        sessionStorage.setItem(referenceKey,campaign+'-'+src);
      }else{sessionStorage.removeItem(referenceKey);}
    }
    var reference=sessionStorage.getItem(referenceKey);
    // Send only an allowlisted campaign and source, never a visitor or customer identifier.
    var isKnownReference=reference&&CAMPAIGNS.some(function(c){
      return SRC.some(function(s){return reference===c+'-'+s;});
    });
    if(isKnownReference){
      document.querySelectorAll('a[href^="https://buy.stripe.com/"]').forEach(function(a){
        var u=new URL(a.href);
        var trackerDefault=u.pathname==='/8x2bJ17JPeGZbyTdAYgEg2Q'&&
          a.hasAttribute('data-tti-tracker-campaign')&&
          u.searchParams.get('client_reference_id')==='tti_ebooks_first_sale';
        if(u.hostname==='buy.stripe.com'&&(!u.searchParams.has('client_reference_id')||trackerDefault)){
          u.searchParams.set('client_reference_id',reference);
          a.href=u.href;
        }
      });
    }
    if(src&&SRC.indexOf(src)<0)src='other';
    // Exact, known links for the Start Here funnel. Other links stay in the legacy total.
    var checkoutType={
      '/8x2bJ17JPeGZbyTdAYgEg2Q':'core-tracker',
      '/9B63cv7JPbuN6ez7cAgEg0a':'core-pilot',
      '/dRmeVdc057exbyTaoMgEg2r':'free-checklist'
    };
    var hit=function(k){try{fetch(API+k,{mode:'cors',keepalive:true}).catch(function(){});}catch(e){}};
    var once=function(k){var s='ttic_'+k;if(sessionStorage.getItem(s))return;sessionStorage.setItem(s,'1');hit(k);};
    var funnelSteps={
      index:['start'],
      app:['start'],
      'start-here':['estimate','example','review','review-email','tracker']
    };
    var fromCaseStudy=page==='ebooks'&&q.get('tti_from')==='case-study'&&location.hash==='#lead-leak-calculator';
    once('all');
    once('p-'+page);
    if(fromCaseStudy)once('case-study-tracker-visit');
    if(src){
      sessionStorage.setItem('ttic_src',src);
      once('s-'+src);
      once('sp-'+src+'-'+page);
      if(/^[a-z]{0,3}[0-9]{1,3}$/.test(content))once('sc-'+src+'-'+content);
    }
    document.addEventListener('click',function(e){
      var a=e.target&&e.target.closest?e.target.closest('a[href]'):null;
      if(!a)return;var h=a.getAttribute('href')||'';
      var step=a.getAttribute('data-tti-step');
      if(funnelSteps[page]&&funnelSteps[page].includes(step))once('flow-'+page+'-'+step);
      if(/^https:\/\/buy\.stripe\.com\//i.test(h)){
        var checkout=new URL(h);
        var type=checkoutType[checkout.pathname.replace(/\/$/,'')];
        once('b-'+page);
        if(type)once('b-'+type);
        if(fromCaseStudy&&a.hasAttribute('data-tti-tracker-campaign'))once('case-study-tracker-checkout-click');
        var s=sessionStorage.getItem('ttic_src');if(s)once('bs-'+s);
      }else if(h.indexOf('tel:')===0){once('t-'+page);}
      else if(h==='https://docs.google.com/forms/d/e/1FAIpQLSfFcQeT9CO8z6lH7MKFq6SOrwuEC948DP7dHGDuYSdMc6XMVQ/viewform'){
        once('lead-click');
        var leadSource=sessionStorage.getItem('ttic_src');if(leadSource)once('ls-'+leadSource);
      }
    },true);
  }catch(e){}
})();
