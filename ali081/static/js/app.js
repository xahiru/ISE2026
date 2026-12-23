/* MediFlow UI behaviour: theme toggle, sidebar, availability and form controls. */
(function () {
  "use strict";
  var body = document.body;
  var root = document.documentElement;
  var mobile = window.matchMedia("(max-width: 991.98px)");

  function store(key, value) { try { localStorage.setItem(key, value); } catch (e) { } }
  function read(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }

  // Theme
  document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      store("mediflow-theme", next);
      btn.setAttribute("aria-pressed", next === "dark" ? "true" : "false");
    });
  });

  // Sidebar
  if (read("mediflow-sidebar") === "collapsed" && !mobile.matches) { body.classList.add("sidebar-collapsed"); }
  function closeDrawer() { body.classList.remove("sidebar-open"); }
  document.querySelectorAll("[data-sidebar-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      if (mobile.matches) {
        var open = body.classList.toggle("sidebar-open");
        btn.setAttribute("aria-expanded", open ? "true" : "false");
      } else {
        var collapsed = body.classList.toggle("sidebar-collapsed");
        store("mediflow-sidebar", collapsed ? "collapsed" : "expanded");
        btn.setAttribute("aria-expanded", collapsed ? "false" : "true");
      }
    });
  });
  document.querySelectorAll("[data-sidebar-overlay]").forEach(function (el) { el.addEventListener("click", closeDrawer); });
  mobile.addEventListener("change", closeDrawer);

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      closeDrawer();
    }
  });
})();

// Form controls and record filters; server validation remains authoritative.
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('[data-range-picker]').forEach(function (picker) {
    const form = picker.closest('form'), date = picker.querySelector('#work_date'), start = picker.querySelector('#start_clock'), end = picker.querySelector('#end_clock'), submit = form.querySelector('[data-range-submit]'), preview = form.querySelector('[data-range-preview]');
    function update() {
      const mins = t => Number(t.slice(0, 2)) * 60 + Number(t.slice(3));
      const count = (mins(end.value) - mins(start.value)) / 30;
      const valid = !!date.value && !!start.value && !!end.value && count > 0;
      submit.disabled = !valid;
      preview.textContent = valid ? count + ' appointment slots will be created.' : 'Choose a date and an end time after the start time.';
      picker.querySelector('#starts_at').value = valid ? date.value + 'T' + start.value : '';
      let endDate = date.value, endTime = end.value;
      if (valid && endTime === '24:00') { const d = new Date(date.value + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + 1); endDate = d.toISOString().slice(0, 10); endTime = '00:00'; }
      picker.querySelector('#ends_at').value = valid ? endDate + 'T' + endTime : '';
    }
    picker.addEventListener('change', update); form.addEventListener('submit', update); update();
  });
  const rows = Array.from(document.querySelectorAll('[data-prescription-row]')), add = document.querySelector('[data-add-med]');
  if (add && rows.length) {
    function sync() { add.hidden = rows.every(r => !r.hidden); }
    rows.forEach(function (row) {
      const inputs = Array.from(row.querySelectorAll('input')), remove = row.querySelector('[data-remove-med]'); row.hidden = !inputs.some(i => i.value); remove.hidden = false;
      function validate() { const any = inputs.some(i => i.value.trim()); inputs.forEach(i => { i.required = any; }); }
      inputs.forEach(i => i.addEventListener('input', validate)); validate();
      remove.addEventListener('click', function () { inputs.forEach(i => { i.value = ''; i.required = false; }); row.hidden = true; sync(); add.focus(); });
    });
    add.addEventListener('click', function () { const row = rows.find(r => r.hidden); if (row) { row.hidden = false; row.querySelector('input').focus(); } sync(); }); sync();
  }
  document.querySelectorAll('[data-record-tools]').forEach(function (tools) { const table = tools.parentElement.querySelector('table'); if (!table) return; const search = tools.querySelector('[data-record-search]'), status = tools.querySelector('[data-status-filter]'), count = tools.querySelector('[data-filter-count]'), rows = Array.from(table.querySelectorAll('tbody tr')).filter(r => r.cells.length > 1); function filter() { let visible = 0; rows.forEach(r => { const ok = r.textContent.toLowerCase().includes(search.value.toLowerCase().trim()) && (!status || !status.value || r.cells[Number(tools.dataset.statusColumn)].textContent.trim() === status.value); r.hidden = !ok; if (ok) visible++; }); count.textContent = visible + ' of ' + rows.length + ' records'; } search.addEventListener('input', filter); if (status) status.addEventListener('change', filter); filter(); });
});

// Password visibility is local to the browser; no password is stored.
document.querySelectorAll('[data-password-toggle]').forEach(function (button) {
  const input = document.getElementById(button.dataset.passwordToggle);
  if (!input) return;
  button.hidden = false;
  button.addEventListener('click', function () {
    const show = input.type === 'password';
    input.type = show ? 'text' : 'password';
    button.textContent = show ? 'Hide' : 'Show';
    button.setAttribute('aria-pressed', String(show));
  });
});
// Staff management: show doctor-specific fields only when needed.
document.addEventListener('DOMContentLoaded', function () {
  const role = document.getElementById('role');
  const departmentField = document.getElementById(
    'doctor-department-field'
  );
  const specialtyField = document.getElementById(
    'doctor-specialty-field'
  );
  const department = document.getElementById('department_id');
  const specialty = document.getElementById('specialty');

  if (!role || !departmentField || !specialtyField) {
    return;
  }

  function updateDoctorFields() {
    const isDoctor = role.value === 'doctor';

    departmentField.hidden = !isDoctor;
    specialtyField.hidden = !isDoctor;

    department.required = isDoctor;
    specialty.required = isDoctor;
  }

  role.addEventListener('change', updateDoctorFields);
  updateDoctorFields();
});

// Confirm account deactivation without inline JavaScript (CSP-safe).
document.querySelectorAll('[data-confirm]').forEach(function (button) {
  button.addEventListener('click', function (event) {
    if (!window.confirm(button.dataset.confirm)) event.preventDefault();
  });
});
