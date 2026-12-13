'use strict';
(() => {
  const grid=document.getElementById('video-grid');
  const status=document.getElementById('collection-status');
  const search=document.getElementById('video-search');
  const previous=document.getElementById('previous-page');
  const next=document.getElementById('next-page');
  const label=document.getElementById('page-label');
  const buttons=[...document.querySelectorAll('[data-category]')];
  const state={items:[],texts:new Map(),category:'all',query:'',page:1};
  const pageSize=12;
  const objectURLs=new Set();
  const textSpec={
    captions_url:['.en.vtt','text/vtt;charset=utf-8'],
    caption_srt_url:['.en.srt','application/x-subrip;charset=utf-8'],
    transcript_url:['.transcript.txt','text/plain;charset=utf-8']
  };
  const validId=value=>typeof value==='string'&&/^[RBNFEG]\d{2}$/.test(value);
  const element=(tag,cls,text)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(text)e.textContent=text;return e;};
  const duration=s=>`${Math.floor(Math.round(s)/60)}:${String(Math.round(s)%60).padStart(2,'0')}`;
  const path=value=>typeof value==='string'&&/^media\/[A-Za-z0-9_./-]+$/.test(value)&&!value.includes('..')?value:null;
  const media=value=>{const p=path(value);return p?'https://tti-originals-reading-room.ceo-mr-reddi-8108.chatgpt.site/'+p:null;};
  function link(text,url,cls){const a=element('a',cls,text);a.href=url;return a;}
  function releaseTextURLs(){objectURLs.forEach(url=>URL.revokeObjectURL(url));objectURLs.clear();}
  function clearCards(){document.querySelectorAll('video').forEach(v=>v.pause());grid.replaceChildren();releaseTextURLs();}
  function textURL(name){
    const entry=state.texts.get(name);if(!entry)return null;
    const url=URL.createObjectURL(new Blob([entry.bytes],{type:entry.mime}));objectURLs.add(url);return url;
  }
  function decodeTexts(bundle,items){
    if(!bundle||bundle.schema_version!==1||bundle.format!=='tti-public-video-text'||!bundle.files||Array.isArray(bundle.files)||typeof bundle.files!=='object')throw new Error('Invalid text bundle');
    const expected=new Map();
    items.forEach(item=>Object.entries(textSpec).forEach(([key,[suffix,mime]])=>{
      const value=item[key];if(value===null||value===undefined)return;
      const name='media/video-collection/'+item.id+suffix;
      if(value!==name)throw new Error('Invalid text reference');expected.set(name,mime);
    }));
    if(Object.keys(bundle.files).length!==expected.size)throw new Error('Incomplete text bundle');
    const texts=new Map();let total=0;
    expected.forEach((mime,name)=>{
      const entry=bundle.files[name];
      if(!entry||entry.mime_type!==mime||!Number.isInteger(entry.bytes)||entry.bytes<1||entry.bytes>65536||typeof entry.sha256!=='string'||!/^[a-f0-9]{64}$/.test(entry.sha256)||typeof entry.data_base64!=='string'||entry.data_base64.length!==Math.ceil(entry.bytes/3)*4||!/^(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?$/.test(entry.data_base64))throw new Error('Invalid text entry');
      const bytes=Uint8Array.from(atob(entry.data_base64),c=>c.charCodeAt(0));
      if(bytes.byteLength!==entry.bytes)throw new Error('Invalid text length');total+=bytes.byteLength;
      if(total>1048576)throw new Error('Text bundle too large');texts.set(name,{bytes,mime});
    });
    return texts;
  }
  function card(item){
    const article=element('article','video-card');article.id=item.id;
    const video=document.createElement('video');video.controls=true;video.playsInline=true;video.preload='none';video.width=item.width;video.height=item.height;
    video.setAttribute('aria-label',item.title+(item.silent?', silent captioned video':''));
    const poster=media(item.poster_url);if(poster)video.poster=poster;
    const source=document.createElement('source');source.src=media(item.media_url);source.type='video/mp4';video.append(source);
    const captions=textURL(item.captions_url);
    if(captions){const track=document.createElement('track');track.kind='captions';track.src=captions;track.srclang='en';track.label='English';video.append(track);}
    video.addEventListener('play',()=>document.querySelectorAll('video').forEach(other=>{if(other!==video)other.pause();}));
    article.append(video);
    const content=element('div','video-card-content');
    content.append(element('p','card-meta',`${item.category_label} · ${duration(item.duration_seconds)}${item.silent?' · Silent':''}`));
    content.append(element('h3','',item.title));content.append(element('p','card-summary',item.summary));
    const download=link(`Open MP4 · ${(item.bytes/1e6).toFixed(2)} MB`,media(item.media_url),'card-download');download.target='_blank';download.rel='noopener';download.setAttribute('aria-label','Open '+item.title+' MP4 on the public media host (opens in a new tab)');content.append(download);
    const links=element('div','caption-links');
    if(item.youtube_status==='public'&&typeof item.youtube_video_id==='string'&&/^[A-Za-z0-9_-]{11}$/.test(item.youtube_video_id)){
      const a=link('Watch on YouTube','https://www.youtube.com/watch?v='+item.youtube_video_id);
      a.target='_blank';a.rel='noopener';a.setAttribute('aria-label','Watch '+item.title+' on YouTube (opens in a new tab)');links.append(a);
    }
    const transcript=textURL(item.transcript_url);
    if(transcript){const a=link('Read transcript',transcript);a.target='_blank';a.rel='noopener';a.setAttribute('aria-label','Read '+item.title+' transcript (opens in a new tab)');links.append(a);}
    const srt=textURL(item.caption_srt_url);
    if(srt){const a=link('Download captions',srt);a.download=item.id+'.en.srt';links.append(a);}
    links.append(link('Link to video','#'+item.id));content.append(links);
    const details=document.createElement('details');details.append(element('summary','','About this video'));details.append(element('p','card-description',item.description));content.append(details);
    article.append(content);return article;
  }
  function matches(){return state.items.filter(i=>(state.category==='all'||i.category===state.category)&&(!state.query||[i.title,i.summary,i.description].join(' ').toLowerCase().includes(state.query)));}
  function render(){
    const filtered=matches();const pages=Math.max(1,Math.ceil(filtered.length/pageSize));state.page=Math.max(1,Math.min(state.page,pages));
    const start=(state.page-1)*pageSize;clearCards();
    if(!filtered.length)grid.append(element('p','empty-state','No videos match this search. Try a different word or choose All 100.'));
    filtered.slice(start,start+pageSize).forEach(i=>grid.append(card(i)));
    status.textContent=filtered.length?`Showing ${start+1}–${Math.min(start+pageSize,filtered.length)} of ${filtered.length} ${filtered.length===1?'video':'videos'}.`:'No matching videos.';
    label.textContent=`Page ${state.page} of ${pages}`;previous.disabled=state.page===1;next.disabled=state.page===pages;
    buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.category===state.category)));
  }
  function openHash(){const id=location.hash.slice(1);const index=state.items.findIndex(i=>i.id===id);if(index<0)return;state.category='all';state.query='';search.value='';state.page=Math.floor(index/pageSize)+1;render();requestAnimationFrame(()=>document.getElementById(id)?.scrollIntoView({block:'start'}));}
  buttons.forEach(b=>b.addEventListener('click',()=>{state.category=b.dataset.category;state.page=1;render();}));
  search.addEventListener('input',()=>{state.query=search.value.trim().toLowerCase();state.page=1;render();});
  document.getElementById('clear-search').addEventListener('click',()=>{search.value='';state.query='';state.page=1;render();search.focus();});
  previous.addEventListener('click',()=>{state.page--;render();document.getElementById('browse-title').scrollIntoView({block:'start'});});
  next.addEventListener('click',()=>{state.page++;render();document.getElementById('browse-title').scrollIntoView({block:'start'});});
  addEventListener('hashchange',openHash);
  addEventListener('pagehide',event=>{if(!event.persisted)releaseTextURLs();});
  const json=url=>fetch(url).then(r=>{if(!r.ok)throw new Error('Collection unavailable');return r.json();});
  Promise.all([json('video-collection.json'),json('video-text.json')]).then(([data,bundle])=>{
    if(!Array.isArray(data.items)||data.items.length!==100||new Set(data.items.map(i=>i.id)).size!==100)throw new Error('Incomplete catalog');
    if(data.items.some(i=>!path(i.media_url)||!validId(i.id)))throw new Error('Invalid catalog');
    state.texts=decodeTexts(bundle,data.items);state.items=data.items;render();openHash();
  }).catch(()=>{status.textContent='The collection could not load. Please refresh this page, or use the Reading Room links above.';clearCards();previous.disabled=true;next.disabled=true;});
})();
