(() => {
  const boot = document.getElementById('boot-screen');
  const shell = document.getElementById('app-shell');
  const bootTitle = document.getElementById('boot-title');
  const bootMessage = document.getElementById('boot-message');
  const progress = document.getElementById('boot-progress');
  const percent = document.getElementById('boot-percent');
  const bootSteps = [
    { at: 0, title: 'THE WIRED', message: 'INITIALIZING NAVI NODE...' },
    { at: 30, title: 'MARAUDER ACTIVE', message: 'LOADING PASSIVE PROFILE...' },
    { at: 68, title: 'ACCESS GRANTED', message: 'LOCAL OPERATOR VERIFIED // MARAUDER SECURITY' },
  ];
  const start = performance.now();
  const duration = 7600;
  function animateBoot(now) {
    const ratio = Math.min(1, (now - start) / duration);
    const value = Math.round(ratio * 100);
    progress.style.width = `${value}%`;
    percent.textContent = `${String(value).padStart(2, '0')}%`;
    const current = bootSteps.filter(step => value >= step.at).at(-1);
    if (current) { bootTitle.textContent = current.title; bootMessage.textContent = current.message; }
    if (ratio < 1) requestAnimationFrame(animateBoot);
    else {
      bootTitle.textContent = 'MARAUDER ACTIVE';
      bootMessage.textContent = 'MARAUDER SECURITY // LOCAL SESSION READY';
      setTimeout(() => { boot.classList.add('done'); shell.classList.add('ready'); shell.setAttribute('aria-hidden', 'false'); }, 450);
    }
  }
  requestAnimationFrame(animateBoot);

  const clock = document.getElementById('clock');
  function updateClock() {
    clock.textContent = new Intl.DateTimeFormat('pt-BR', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false }).format(new Date());
  }
  updateClock(); setInterval(updateClock, 1000);

  const navItems = [...document.querySelectorAll('.nav-item')];
  const views = [...document.querySelectorAll('.view')];
  navItems.forEach(item => item.addEventListener('click', () => {
    const target = item.dataset.view;
    navItems.forEach(nav => nav.classList.toggle('active', nav === item));
    views.forEach(view => view.classList.toggle('active', view.id === `view-${target}`));
  }));

  const apData = [
    { ssid: 'NAVI_LAB_2G', bssid: '02:00:00:00:00:11', rssi: '-42 dBm', ch: '1', security: 'WPA2' },
    { ssid: 'WIRED_GUEST', bssid: '02:00:00:00:00:22', rssi: '-57 dBm', ch: '6', security: 'WPA2' },
    { ssid: 'CYBERDECK_TEST', bssid: '02:00:00:00:00:33', rssi: '-66 dBm', ch: '11', security: 'OPEN' },
    { ssid: 'ESP32_SANDBOX', bssid: '02:00:00:00:00:44', rssi: '-71 dBm', ch: '3', security: 'WPA2' },
  ];
  let demoConnected = false;
  let demoScanning = false;
  let demoNetworks = [];
  const $ = id => document.getElementById(id);
  const terminalOutput = $('terminal-output');
  const activityList = $('activity-list');

  function logTerminal(message, kind = 'ok') {
    const row = document.createElement('div');
    const tag = document.createElement('span');
    tag.className = kind === 'warn' ? 'cy-terminal__warn' : kind === 'error' ? 'cy-terminal__error' : 'cy-terminal__ok';
    tag.textContent = kind === 'warn' ? '[ DEMO ] ' : kind === 'error' ? '[ BLOCK ] ' : '[ OK ] ';
    row.append(tag, document.createTextNode(message));
    terminalOutput.appendChild(row);
    terminalOutput.scrollTop = terminalOutput.scrollHeight;
  }
  function logActivity(type, message, kind = 'ok') {
    const row = document.createElement('div'); row.className = 'activity-entry';
    const time = document.createElement('time'); time.textContent = new Date().toLocaleTimeString('pt-BR', { hour12: false });
    const label = document.createElement('span'); label.className = `activity-type ${kind}`; label.textContent = type;
    const text = document.createElement('p'); text.textContent = message;
    row.append(time, label, text); activityList.prepend(row);
    while (activityList.children.length > 12) activityList.lastElementChild.remove();
    $('event-count').textContent = `${String(activityList.children.length).padStart(2, '0')} EVENTS`;
  }
  function setStatusHtml(id, dot, text) {
    const el = $(id); el.replaceChildren();
    const span = document.createElement('span'); span.className = `mini-dot ${dot}`;
    el.append(span, document.createTextNode(` ${text}`));
  }
  function updateButtons() {
    $('demo-connect-btn').disabled = demoConnected;
    $('demo-disconnect-btn').disabled = !demoConnected;
    $('demo-scan-btn').disabled = !demoConnected || demoScanning;
    $('demo-stop-btn').disabled = !demoScanning;
    $('network-demo-scan').disabled = !demoConnected || demoScanning;
    $('network-demo-stop').disabled = !demoScanning;
  }
  function renderNetworks() {
    const targets = [ $('overview-network-rows'), $('network-page-rows') ];
    for (const body of targets) {
      body.replaceChildren();
      if (!demoNetworks.length) {
        const tr = document.createElement('tr'); tr.className = 'empty-row';
        const td = document.createElement('td'); td.colSpan = 5;
        const strong = document.createElement('strong'); strong.textContent = 'NO DEMO DATA';
        const small = document.createElement('small'); small.textContent = 'Run a demo scan. These records are synthetic.';
        const glyph = document.createElement('span'); glyph.className = 'empty-glyph'; glyph.textContent = '⌁';
        td.append(glyph, strong, small); tr.append(td); body.append(tr); continue;
      }
      demoNetworks.forEach(ap => {
        const tr = document.createElement('tr');
        [ap.ssid, ap.bssid, ap.rssi, ap.ch, ap.security].forEach(value => { const td = document.createElement('td'); td.textContent = value; tr.append(td); });
        body.append(tr);
      });
    }
    $('metric-ap-count').textContent = String(demoNetworks.length).padStart(2, '0');
    setStatusHtml('metric-ap-state', demoNetworks.length ? 'green' : 'muted-dot', demoNetworks.length ? 'SYNTHETIC DEMO DATA' : 'DEMO DATA NOT LOADED');
    $('network-record-count').textContent = `${demoNetworks.length} DEMO RECORDS`;
    $('data-source').textContent = demoNetworks.length ? 'DATA SOURCE: LOCAL SIMULATION' : 'DATA SOURCE: NONE';
  }
  function connectDemo() {
    if (liveConnected) { logTerminal('Disconnect the live serial link before starting DEMO mode.', 'warn'); return; }
    if (demoConnected) return;
    demoConnected = true;
    $('top-device-indicator').innerHTML = '<i class="dot dot-green"></i> DEMO LINK ACTIVE';
    document.querySelector('#view-overview .heading-status .status-pill').innerHTML = '<i></i> SIMULATED DEVICE LINK';
    document.querySelector('#view-overview .heading-status .status-pill').className = 'status-pill status-ok';
    document.querySelector('#view-device .page-heading .status-pill').innerHTML = '<i></i> DEMO LINK ACTIVE';
    document.querySelector('#view-device .page-heading .status-pill').className = 'status-pill status-ok';
    setStatusHtml('metric-device-state', 'green', 'SIMULATED LINK');
    setStatusHtml('metric-serial-state', 'green', 'DEMO PORT / NO USB');
    $('listen-mode').textContent = 'LISTEN MODE: DEMO READY';
    logTerminal('Demo device connected. No serial port was opened.', 'warn');
    logActivity('DEMO', 'Simulated ESP32 link enabled; hardware untouched.', 'ok');
    updateButtons();
  }
  function startDemoScan() {
    if (!demoConnected) { logTerminal('Run CONNECT DEMO before starting the demo scan.', 'warn'); return; }
    if (demoScanning) return;
    demoScanning = true;
    demoNetworks = apData.map(row => ({...row}));
    $('listen-mode').textContent = 'LISTEN MODE: SIMULATED';
    renderNetworks(); updateButtons();
    logTerminal('Demo scan complete: 4 fictional access points loaded.', 'warn');
    logActivity('DEMO', 'Loaded four synthetic network records. No Wi-Fi scan performed.', 'ok');
  }
  function stopDemoScan() {
    if (!demoScanning) return;
    demoScanning = false;
    $('listen-mode').textContent = 'LISTEN MODE: STOPPED';
    updateButtons();
    logTerminal('Demo scan stopped. Synthetic rows remain visible for review.');
    logActivity('DEMO', 'Demo scan stopped; local sample rows retained.', 'warn');
  }
  function disconnectDemo() {
    if (!demoConnected) return;
    demoConnected = false; demoScanning = false; demoNetworks = [];
    $('top-device-indicator').innerHTML = '<i class="dot dot-amber"></i> DEMO DISCONNECTED';
    document.querySelector('#view-overview .heading-status .status-pill').innerHTML = '<i></i> DEVICE NOT CONNECTED';
    document.querySelector('#view-overview .heading-status .status-pill').className = 'status-pill status-warn';
    document.querySelector('#view-device .page-heading .status-pill').innerHTML = '<i></i> NOT CONNECTED';
    document.querySelector('#view-device .page-heading .status-pill').className = 'status-pill status-warn';
    setStatusHtml('metric-device-state', 'amber', 'NOT CONNECTED');
    setStatusHtml('metric-serial-state', 'amber', 'NOT VERIFIED');
    $('listen-mode').textContent = 'LISTEN MODE: INACTIVE';
    renderNetworks(); updateButtons();
    logTerminal('Demo link disconnected. No hardware action occurred.', 'warn');
    logActivity('DEMO', 'Simulated link disconnected.', 'warn');
  }
  $('demo-connect-btn').addEventListener('click', connectDemo);
  $('demo-scan-btn').addEventListener('click', startDemoScan);
  $('demo-stop-btn').addEventListener('click', stopDemoScan);
  $('demo-disconnect-btn').addEventListener('click', disconnectDemo);
  $('network-demo-scan').addEventListener('click', startDemoScan);
  $('network-demo-stop').addEventListener('click', stopDemoScan);

  const terminalForm = $('terminal-form');
  const terminalInput = $('terminal-input');
  const localCommands = {
    help: 'Commands: help, clear, about, status, whoami, date, demo-connect, demo-scan, demo-stop, demo-disconnect, list -a. Demo-only local commands. Live serial is receive-only.',
    about: 'MARAUDER Terminal Control Center v0.1.7 — live serial receive-only; DEMO networks are synthetic.',
    whoami: 'operator: local | node: marauder | access: local-demo',
    date: new Date().toString(),
  };
  terminalForm.addEventListener('submit', event => {
    event.preventDefault();
    const command = terminalInput.value.trim().toLowerCase();
    if (!command) return;
    logTerminal(`$ ${command}`);
    terminalInput.value = '';
    if (command === 'clear') { terminalOutput.replaceChildren(); return; }
    if (command === 'status') {
      logTerminal(`UI: READY | DEMO LINK: ${demoConnected ? 'CONNECTED' : 'DISCONNECTED'} | DEMO SCAN: ${demoScanning ? 'RUNNING' : 'STOPPED'} | SYNTHETIC APs: ${demoNetworks.length}`);
    } else if (command === 'demo-connect') connectDemo();
    else if (command === 'demo-scan' || command === 'list -a') startDemoScan();
    else if (command === 'demo-stop') stopDemoScan();
    else if (command === 'demo-disconnect') disconnectDemo();
    else if (Object.hasOwn(localCommands, command)) logTerminal(localCommands[command]);
    else logTerminal('Command not available. Type help. No command was sent to hardware.', 'warn');
  });
  // Live ESP32 serial bridge: RECEIVE ONLY. There is deliberately no serial-write API.
  let liveConnected = false;
  let lastSerialSeq = 0;
  let pollTimer = null;
  const serialConnectBtn = $('serial-connect-btn');
  const serialDisconnectBtn = $('serial-disconnect-btn');
  const serialPortInput = $('serial-port-input');
  const serialLiveState = $('serial-live-state');

  function setLiveUi(connected, port = 'NOT SELECTED') {
    liveConnected = connected;
    serialConnectBtn.disabled = connected;
    serialDisconnectBtn.disabled = !connected;
    serialPortInput.disabled = connected;
    serialLiveState.textContent = connected ? `● LIVE RX ACTIVE / ${port} / 115200` : '● OFFLINE / NO PORT OPEN';
    serialLiveState.classList.toggle('connected', connected);
    if (connected) {
      const overviewPill = document.querySelector('#view-overview .heading-status .status-pill');
      if (overviewPill) {
        overviewPill.className = 'status-pill status-ok';
        overviewPill.innerHTML = '<i></i> ESP32 LINK ACTIVE';
      }

      const serialMetricValue = document.querySelector('#metric-serial-state')
        ?.closest('.metric-card')?.querySelector('.metric-value');
      if (serialMetricValue) serialMetricValue.textContent = port;

      const overviewText = document.querySelector('#view-overview .page-heading p');
      if (overviewText) overviewText.textContent = 'ESP32 serial receive-only link active.';

      $('top-device-indicator').innerHTML = '<i class="dot dot-green"></i> LIVE SERIAL RX';
      setStatusHtml('metric-device-state', 'green', 'SERIAL LINK OPEN');
      setStatusHtml('metric-serial-state', 'green', port);
      $('listen-mode').textContent = 'LISTEN MODE: SERIAL RX ONLY';
      $('data-source').textContent = 'DATA SOURCE: ESP32 SERIAL LOG';
      $('terminal-mode-label').textContent = 'LIVE SERIAL RX / NO TX';
      $('device-live-pill').className = 'status-pill status-ok';
      $('device-live-pill').innerHTML = '<i></i> SERIAL RX ACTIVE';
    } else {
      if (!demoConnected) {
        const overviewPill = document.querySelector('#view-overview .heading-status .status-pill');
        if (overviewPill) {
          overviewPill.className = 'status-pill status-warn';
          overviewPill.innerHTML = '<i></i> DEVICE NOT CONNECTED';
        }

        const serialMetricValue = document.querySelector('#metric-serial-state')
          ?.closest('.metric-card')?.querySelector('.metric-value');
        if (serialMetricValue) serialMetricValue.textContent = 'NOT SELECTED';

        const overviewText = document.querySelector('#view-overview .page-heading p');
        if (overviewText) overviewText.textContent = 'Local terminal session initialized. Awaiting validated ESP32 link.';

        $('top-device-indicator').innerHTML = '<i class="dot dot-amber"></i> DEMO DISCONNECTED';
        setStatusHtml('metric-device-state', 'amber', 'NOT CONNECTED');
        setStatusHtml('metric-serial-state', 'amber', 'NOT VERIFIED');
        $('listen-mode').textContent = 'LISTEN MODE: INACTIVE';
        $('data-source').textContent = 'DATA SOURCE: NONE';
      }
      $('terminal-mode-label').textContent = 'DEMO COMMANDS / LIVE RX AVAILABLE';
      $('device-live-pill').className = 'status-pill status-warn';
      $('device-live-pill').innerHTML = '<i></i> SERIAL OFFLINE';
    }
  }

  function appendSerialLines(lines) {
    for (const item of lines) {
      if (!item || item.seq <= lastSerialSeq) continue;
      lastSerialSeq = item.seq;
      const row = document.createElement('div');
      const tag = document.createElement('span');
      tag.className = 'cy-terminal__warn';
      tag.textContent = `[ ESP32 ${item.time || '--:--:--'} ] `;
      row.append(tag, document.createTextNode(item.text || ''));
      terminalOutput.appendChild(row);
      terminalOutput.scrollTop = terminalOutput.scrollHeight;
      logActivity('ESP32 RX', item.text || 'Serial data received.', 'ok');
    }
    while (terminalOutput.children.length > 300) terminalOutput.firstElementChild.remove();
  }

  async function pollSerial() {
    try {
      const response = await fetch('/api/serial/status', { cache: 'no-store' });
      if (!response.ok) return;
      const state = await response.json();

      // Restore the actual serial connection after browser load or refresh.
      if (state.connected) {
        const livePort = state.port || serialPortInput.value.trim();
        if (!liveConnected || serialPortInput.value.trim() !== livePort) {
          serialPortInput.value = livePort;
          setLiveUi(true, livePort);
        }
      } else if (liveConnected) {
        setLiveUi(false);
      }

      appendSerialLines(state.lines || []);
      if (state.error) {
        logTerminal(`Serial bridge: ${state.error}`, 'error');
      }
    } catch (_) { /* Server is unavailable; the normal UI remains usable. */ }
  }

  serialConnectBtn.addEventListener('click', async () => {
    if (demoConnected) disconnectDemo();
    const port = serialPortInput.value.trim();
    serialConnectBtn.disabled = true;
    try {
      const response = await fetch('/api/serial/connect', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ port })
      });
      const result = await response.json();
      if (!response.ok || !result.ok) throw new Error(result.message || 'Serial connection failed.');
      lastSerialSeq = 0;
      setLiveUi(true, result.port || port);
      logTerminal(result.message, 'warn');
      logActivity('ESP32 RX', `Receive-only serial link opened on ${port}.`, 'ok');
      appendSerialLines(result.lines || []);
      if (!pollTimer) pollTimer = setInterval(pollSerial, 700);
      await pollSerial();
    } catch (error) {
      serialConnectBtn.disabled = false;
      logTerminal(error.message, 'error');
      logActivity('SERIAL', error.message, 'warn');
    }
  });

  serialDisconnectBtn.addEventListener('click', async () => {
    try {
      const response = await fetch('/api/serial/disconnect', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}'
      });
      const result = await response.json();
      setLiveUi(false);
      logTerminal(result.message || 'Serial link disconnected.', 'warn');
      logActivity('SERIAL', 'Receive-only serial link closed.', 'warn');
    } catch (error) {
      logTerminal(`Disconnect error: ${error.message}`, 'error');
    }
  });

  // Start disconnected; poll once to make the status endpoint visible to the UI.
  setLiveUi(false);
  pollSerial();
  renderNetworks(); updateButtons();
})();
