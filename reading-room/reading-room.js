'use strict';
document.querySelectorAll('[data-player]').forEach(button=>{
  const video=document.getElementById(button.dataset.player);
  const original=button.textContent;
  button.addEventListener('click',async()=>{
    if(!video.paused){video.pause();return;}
    document.querySelectorAll('video').forEach(other=>{if(other!==video)other.pause();});
    try{await video.play();document.getElementById('player-status').textContent=`Playing ${video.getAttribute('aria-label')}.`;}
    catch(_){document.getElementById('player-status').textContent='Playback could not start. Use the video controls to try again.';}
  });
  video.addEventListener('play',()=>button.textContent='Pause video');
  video.addEventListener('pause',()=>button.textContent=original);
  video.addEventListener('ended',()=>button.textContent=original);
});
