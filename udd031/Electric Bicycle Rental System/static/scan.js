/* Opens the camera on the stations page and looks for a QR label.

   When it reads a bicycle code it writes the code into the input the rider
   would have typed into and submits the same form, so the renting rules stay
   where they belong, in app.py. jsQR (loaded before this file) reads one
   picture and returns the text inside the QR square, or null. */

var openButton  = document.getElementById("scan-open");
var panel       = document.getElementById("scan-live");
var video       = document.getElementById("scan-video");
var note        = document.getElementById("scan-note");
var closeButton = document.getElementById("scan-close");
var form        = document.getElementById("unlock-form");
var codeInput   = document.getElementById("code");

var canvas  = document.createElement("canvas");
var context = canvas.getContext("2d", { willReadFrequently: true });
var stream  = null;
var timer   = null;

/* A label may hold "EB-1001", "1001" or a link with one of them. */
function bikeCode(text) {
  var found = text.match(/EB-?\d{3,5}/i);
  if (found) {
    return found[0].toUpperCase();
  }
  found = text.match(/\b\d{4}\b/);
  return found ? "EB-" + found[0] : null;
}

function stop() {
  clearInterval(timer);
  timer = null;
  if (stream) {
    stream.getTracks().forEach(function (track) { track.stop(); });
    stream = null;
  }
  video.srcObject = null;
  panel.hidden = true;
  openButton.classList.remove("is-on");
}

function look() {
  if (!video.videoWidth) {
    return;                            // the camera is still warming up
  }
  canvas.width = video.videoWidth;
  canvas.height = video.videoHeight;
  context.drawImage(video, 0, 0);

  var picture = context.getImageData(0, 0, canvas.width, canvas.height);
  var result = jsQR(picture.data, canvas.width, canvas.height);
  if (!result) {
    return;                            // no square in this frame
  }

  var code = bikeCode(result.data);
  if (!code) {
    return;                            // a QR code, but not one of ours
  }

  stop();
  codeInput.value = code;
  form.submit();
}

function start() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    note.textContent = "This browser cannot open the camera here. Type the code instead.";
    panel.hidden = false;
    return;
  }

  panel.hidden = false;
  openButton.classList.add("is-on");
  note.textContent = "Starting the camera...";

  navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } })
    .then(function (opened) {
      stream = opened;
      video.srcObject = stream;
      return video.play();
    })
    .then(function () {
      note.textContent = "Hold the QR label in front of the camera.";
      timer = setInterval(look, 200);         // five looks per second
    })
    .catch(function () {
      note.textContent = "The camera stayed closed. Allow it in the browser, or type the code.";
    });
}

openButton.addEventListener("click", start);
closeButton.addEventListener("click", stop);
