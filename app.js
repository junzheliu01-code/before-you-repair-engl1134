const devices = JSON.parse(document.querySelector("#repair-data").textContent);

const tabList = document.querySelector(".device-tabs");
const tabs = Array.from(document.querySelectorAll(".device-tab"));
const issueList = document.querySelector("#issue-list");
const selectedDevice = document.querySelector("#selected-device");
const deviceKicker = document.querySelector("#device-kicker");
const issueCount = document.querySelector("#issue-count");

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, function (character) {
    const entities = {
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;"
    };
    return entities[character];
  });
}

function renderIssue(issue, index, deviceKey, keepOpen) {
  const issueId = deviceKey + (keepOpen ? "-all" : "") + "-" + (index + 1);
  const isOpen = Boolean(keepOpen) || index === 0;
  const causes = issue.causes.map(function (cause) {
    return "<li>" + escapeHtml(cause) + "</li>";
  }).join("");

  return [
    '<article class="issue-row">',
    '<button class="issue-trigger" type="button" aria-expanded="' + isOpen + '" aria-controls="panel-' + issueId + '" id="trigger-' + issueId + '">',
    '<span class="issue-number">0' + (index + 1) + '</span>',
    '<span><span class="issue-title">' + escapeHtml(issue.title) + '</span><span class="issue-symptom">' + escapeHtml(issue.symptom) + '</span></span>',
    '<span class="toggle-mark" aria-hidden="true"></span>',
    '</button>',
    '<div class="issue-panel" id="panel-' + issueId + '" role="region" aria-labelledby="trigger-' + issueId + '"' + (isOpen ? "" : " hidden") + '>',
    '<div class="issue-detail-grid">',
    '<div><p class="detail-label">Possible causes</p><ul class="cause-list">' + causes + '</ul></div>',
    '<div><p class="detail-label">Cost reference <span>·</span> USD</p>',
    '<div class="price-grid">',
    '<div class="price-item"><span class="price-label">Part price</span><strong class="price-value">' + escapeHtml(issue.part) + '</strong><span class="price-note">' + escapeHtml(issue.partNote) + '</span></div>',
    '<div class="price-item"><span class="price-label">Repair cost</span><strong class="price-value">' + escapeHtml(issue.repair) + '</strong><span class="price-note">' + escapeHtml(issue.repairNote) + '</span></div>',
    '<div class="price-item"><span class="price-label">New-device reference</span><strong class="price-value">' + escapeHtml(issue.replacement) + '</strong><span class="price-note">' + escapeHtml(issue.replacementNote) + '</span></div>',
    '</div></div>',
    '</div>',
    '<div class="quick-advice"><p class="detail-label">Quick advice</p><p>' + escapeHtml(issue.advice) + '</p></div>',
    '</div>',
    '</article>'
  ].join("");
}

function selectDevice(deviceKey) {
  const deviceIndex = devices.findIndex(function (device) {
    return device.key === deviceKey;
  });
  const device = devices[deviceIndex];
  if (!device) return;

  tabs.forEach(function (tab) {
    const active = tab.dataset.device === deviceKey;
    const tabDevice = devices.find(function (item) {
      return item.key === tab.dataset.device;
    });
    tab.querySelector("small").textContent = String(tabDevice ? tabDevice.issues.length : 0).padStart(2, "0");
    tab.classList.toggle("is-active", active);
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
  });

  selectedDevice.textContent = device.name;
  deviceKicker.innerHTML = String(deviceIndex + 1).padStart(2, "0") + ' <span>·</span> ' + escapeHtml(device.name.toUpperCase());
  issueCount.textContent = device.issues.length + " common problems";
  issueList.setAttribute("aria-labelledby", "tab-" + deviceKey);
  issueList.innerHTML = device.issues.map(function (issue, index) {
    return renderIssue(issue, index, deviceKey);
  }).join("");
}

function renderAllCases() {
  const allCasesContent = document.querySelector("#all-cases-content");
  const totalCases = devices.reduce(function (count, device) {
    return count + device.issues.length;
  }, 0);
  document.querySelector("#all-cases-title").textContent = "All " + totalCases + " cases";
  allCasesContent.innerHTML = devices.map(function (device, deviceIndex) {
    const issues = device.issues.map(function (issue, index) {
      return renderIssue(issue, index, device.key, true);
    }).join("");

    return [
      '<section class="all-device" aria-labelledby="all-device-' + escapeHtml(device.key) + '">',
      '<div class="all-device-heading"><span class="eyebrow">' + String(deviceIndex + 1).padStart(2, "0") + ' · ' + escapeHtml(device.name.toUpperCase()) + '</span><h4 id="all-device-' + escapeHtml(device.key) + '">' + escapeHtml(device.name) + '</h4></div>',
      '<div class="issue-list all-issue-list">' + issues + '</div>',
      '</section>'
    ].join("");
  }).join("");
}

tabList.addEventListener("click", function (event) {
  const tab = event.target.closest(".device-tab");
  if (tab) selectDevice(tab.dataset.device);
});

tabList.addEventListener("keydown", function (event) {
  const currentIndex = tabs.indexOf(event.target);
  if (currentIndex < 0) return;

  let nextIndex = currentIndex;
  if (event.key === "ArrowRight") nextIndex = (currentIndex + 1) % tabs.length;
  else if (event.key === "ArrowLeft") nextIndex = (currentIndex - 1 + tabs.length) % tabs.length;
  else if (event.key === "Home") nextIndex = 0;
  else if (event.key === "End") nextIndex = tabs.length - 1;
  else return;

  event.preventDefault();
  tabs[nextIndex].focus();
  selectDevice(tabs[nextIndex].dataset.device);
});

issueList.addEventListener("click", function (event) {
  const trigger = event.target.closest(".issue-trigger");
  if (!trigger) return;

  const wasOpen = trigger.getAttribute("aria-expanded") === "true";
  const panel = document.getElementById(trigger.getAttribute("aria-controls"));
  trigger.setAttribute("aria-expanded", String(!wasOpen));
  panel.hidden = wasOpen;
});

const viewAllButton = document.querySelector("#view-all-button");
const allCases = document.querySelector("#all-cases");
viewAllButton.addEventListener("click", function () {
  const isOpen = viewAllButton.getAttribute("aria-expanded") === "true";
  viewAllButton.setAttribute("aria-expanded", String(!isOpen));
  allCases.hidden = isOpen;
  viewAllButton.innerHTML = isOpen ? 'View all cases <span aria-hidden="true">↓</span>' : 'Hide all cases <span aria-hidden="true">↑</span>';
  if (!isOpen) allCases.scrollIntoView({ behavior: "smooth", block: "start" });
});

document.querySelector("#print-button").addEventListener("click", function () {
  window.print();
});

selectDevice("phone");
renderAllCases();
