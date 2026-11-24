'use strict';
// Camera only: phone never receives conveyor control privileges.
window.stationStreaming = false;
let stationPending = false, stationTimeout = null;
function stationSend(endpoint, body) {
  stationPending = true;
  clearTimeout(stationTimeout);
  stationTimeout = setTimeout(() => { window.stationStreaming = false; stationPending = false; document.getElementById('stationStreamStatus').textContent = 'Connection timed out. Stop and reconnect in Studio before restarting.'; }, 7000);
  window.AndroidCapture.stationRequest(endpoint, JSON.stringify(body));
}
window.nativeStation = async result => {
  clearTimeout(stationTimeout); stationPending = false;
  const status = document.getElementById('stationStreamStatus');
  if (!window.stationStreaming) return;
  if (result.error) { window.stationStreaming = false; status.textContent = result.error; return; }
  if (result.challenge) {
    stationPending = true;
    const video = document.getElementById('video');
    if (!video.srcObject || !video.requestVideoFrameCallback) { window.stationStreaming=false; status.textContent='Start camera preview first. This mode needs a WebView with fresh video-frame callbacks.'; return; }
    const challenge = result.challenge;
    // Wait for a newly presented camera frame AFTER the server challenge.
    video.requestVideoFrameCallback(() => {
      if (!window.stationStreaming) return;
      try {
        const image = frame(1280), settings = video.srcObject.getVideoTracks()[0].getSettings();
        stationSend('frame', {challenge, image_base64:image.jpeg,
          camera_id:[settings.deviceId||'rear',settings.width,settings.height,'portrait-1280'].join(':')});
      } catch(error) { window.stationStreaming=false; status.textContent=error.message; }
    });
    stationTimeout=setTimeout(()=>{window.stationStreaming=false;status.textContent='No fresh camera frame. Restart preview and reconnect.';},3000);
  } else {
    status.textContent='Streaming to Studio. Keep this preview open and the phone fixed.';
  }
};
document.getElementById('stationStreamToggle').onclick = () => {
  if (typeof window.AndroidCapture.stationRequest !== 'function') return show('Install the updated app for station streaming.');
  window.stationStreaming=!window.stationStreaming;
  document.getElementById('stationStreamStatus').textContent=window.stationStreaming?'Connecting…':'Stream stopped. Studio will reject stale frames.';
};
setInterval(()=>{if(window.stationStreaming&&!stationPending)stationSend('next',{});},250);
document.addEventListener('visibilitychange',()=>{if(document.hidden){window.stationStreaming=false;clearTimeout(stationTimeout);}});
