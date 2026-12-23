// Filter the already authorized future appointment slots in the browser.
document.addEventListener('DOMContentLoaded', function () {
  const picker = document.querySelector('[data-slot-picker]');
  const slots = document.getElementById('slot_id');
  if (!picker || !slots) return;
  const date = document.getElementById('slot_date');
  const doctor = document.getElementById('slot_doctor');
  const options = Array.from(slots.options).slice(1);
  const placeholder = slots.options[0];
  const count = picker.querySelector('[data-slot-count]');
  function filter() {
    const selected = slots.value;
    const matches = options.filter(function (option) {
      return (!date.value || option.dataset.date === date.value) &&
             (!doctor.value || option.dataset.doctor === doctor.value);
    });
    slots.replaceChildren(placeholder, ...matches);
    slots.value = matches.some(option => option.value === selected) ? selected : '';
    count.textContent = matches.length + ' available slots';
  }
  date.addEventListener('change', filter);
  doctor.addEventListener('change', filter);
  picker.querySelector('[data-slot-clear]').addEventListener('click', function () {
    date.value = '';
    doctor.value = '';
    filter();
  });
  picker.hidden = false;
  filter();
});
