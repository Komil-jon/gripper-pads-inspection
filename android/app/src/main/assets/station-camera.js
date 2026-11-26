'use strict';
// Camera only: phone never receives conveyor control privileges.
// One request at a time: ask Studio for a challenge, then answer it with a frame
// presented after the challenge. Any failure clears the in-flight state and the
// loop retries, so the stream never sticks at "Connecting…".
window.stationStreaming = false;
let stationPending = false, stationTimeout = null, stationSent = 0, stationError = '';
// Header shows the installed version (from the APK), never a hand-typed number.
try { document.getElementById('appVersion').textContent = 'v' + window.AndroidCapture.appVersion(); } catch (error) { /* older shell */ }
// Torch (flash) for the live stream, applied to the preview track.
async function stationTorch(on) {
  // 1) torch on the WebView camera track, when the phone offers it;
  // 2) otherwise Android's own torch switch (same as the quick-settings tile).
  const video = document.getElementById('video');
  const track = video.srcObject && video.srcObject.getVideoTracks()[0];
  if (track) {
    try {
      await track.applyConstraints({advanced: [{torch: on}]});
      const settings = track.getSettings ? track.getSettings() : {};
      if (settings.torch === on) return true;
    } catch (error) { /* not offered on this phone: use the system torch */ }
  }
  if (typeof window.AndroidCapture.setTorch === 'function') {
    const problem = window.AndroidCapture.setTorch(on);
    if (!problem) return true;
    if (on) show('Flash: ' + problem + '. Use the torch in the Android quick settings.');
    return false;
  }
  if (on) show('Flash not available from the app. Use the torch in the Android quick settings.');
  return false;
}
const stationStatus = text => { document.getElementById('stationStreamStatus').textContent = text; };
function stationReset(message) {
  clearTimeout(stationTimeout);
  stationPending = false;
  if (message) { stationError = message; stationStatus(message + ' Retrying…'); }
}
function stationSend(endpoint, body) {
  stationPending = true;
  clearTimeout(stationTimeout);
  stationTimeout = setTimeout(() => stationReset('Studio did not answer within 7 s. Check the Wi-Fi and the Studio address/token in Setup.'), 7000);
  window.AndroidCapture.stationRequest(endpoint, JSON.stringify(body));
}
window.nativeStation = result => {
  clearTimeout(stationTimeout);
  if (!window.stationStreaming) { stationPending = false; return; }
  if (result.error) return stationReset(result.error);
  if (!result.challenge) {
    stationPending = false; stationSent += 1; stationError = '';
    stationStatus(`Streaming to Studio (${stationSent} frames). Keep this preview open and the phone fixed.`);
    return;
  }
  const video = document.getElementById('video');
  if (!video.srcObject || !video.requestVideoFrameCallback) return stationReset('Camera preview is not running.');
  const challenge = result.challenge;
  // Wait for a newly presented camera frame AFTER the server challenge.
  stationTimeout = setTimeout(() => stationReset('No fresh camera frame.'), 3000);
  video.requestVideoFrameCallback(() => {
    if (!window.stationStreaming) { stationPending = false; return; }
    try {
      const image = frame(1280), settings = video.srcObject.getVideoTracks()[0].getSettings();
      stationSend('frame', {challenge, image_base64: image.jpeg,
        camera_id: [settings.deviceId || 'rear', settings.width, settings.height, 'portrait-1280'].join(':')});
    } catch (error) { stationReset(error.message); }
  });
};
async function stationStart() {
  const video = document.getElementById('video');
  // Start the preview automatically: the stream needs live video frames.
  if (!video.srcObject) { stationStatus('Starting camera preview…'); await startCamera(); }
  if (!video.srcObject) { window.stationStreaming = false; return stationStatus('Camera did not start. Allow camera permission, then press the button again.'); }
  if (!video.requestVideoFrameCallback) { window.stationStreaming = false; return stationStatus('Update Android System WebView (Play Store): it needs video-frame callbacks.'); }
  stationSent = 0; stationError = '';
  if (document.getElementById('stationTorch').checked) await stationTorch(true);
  window.stationStreaming = true;
  stationReset();
  stationStatus('Connecting to Studio…');
}
document.getElementById('stationStreamToggle').onclick = () => {
  if (typeof window.AndroidCapture.stationRequest !== 'function') return show('Install the updated app for station streaming.');
  if (window.stationStreaming) { window.stationStreaming = false; stationReset(); stationTorch(false); return stationStatus('Stream stopped.'); }
  stationStart();
};
document.getElementById('stationTorch').onchange = event => { if (window.stationStreaming) stationTorch(event.target.checked); };
setInterval(() => { if (window.stationStreaming && !stationPending) stationSend('next', {}); }, 250);
document.addEventListener('visibilitychange', () => {
  if (document.hidden && window.stationStreaming) { window.stationStreaming = false; stationReset(); stationStatus('Stream stopped because the app was hidden. Press the button to restart.'); }
});
