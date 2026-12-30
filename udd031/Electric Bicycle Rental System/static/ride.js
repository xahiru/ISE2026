/* The meter on the ride page: it counts up while the ride is running.

   It only moves the numbers on the screen. What the rider really pays is worked
   out again by calculate_fee() in app.py when the ride ends, with the same rule:
   1.00 CNY for every started 30 minutes, at least 1.00 CNY. */

var clock     = document.getElementById("ride-clock");
var feeLine   = document.getElementById("ride-fee");
var endButton = document.getElementById("end-button");

/* the server writes the start time as "2026-12-19 16:12:43" */
var start = new Date(clock.dataset.start.replace(" ", "T"));

function pad(number) {
  return (number < 10 ? "0" : "") + number;
}

function tick() {
  var seconds = Math.max(0, Math.floor((Date.now() - start.getTime()) / 1000));
  var hours   = Math.floor(seconds / 3600);
  var minutes = Math.floor(seconds / 60) % 60;

  clock.textContent = hours
    ? hours + ":" + pad(minutes) + ":" + pad(seconds % 60)
    : pad(minutes) + ":" + pad(seconds % 60);

  /* the same arithmetic as calculate_fee() */
  var fee = Math.max(1, Math.ceil(seconds / 60 / 30)).toFixed(2);

  if (feeLine.textContent !== fee) {
    feeLine.textContent = fee;
    if (endButton) {
      endButton.textContent = "End ride and pay " + fee + " CNY";
    }
  }
}

tick();
setInterval(tick, 1000);
