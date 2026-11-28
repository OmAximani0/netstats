/**
 * NetStats Dashboard Application
 * Pure vanilla JavaScript with HTML5 Canvas charts. Zero external dependencies.
 */

(function () {
  'use strict';

  // State
  let isPolling = true;
  let pollIntervalMs = 1000;
  let pollTimer = null;
  const MAX_HISTORY = 60;
  let historyData = [];

  // DOM Elements
  const alertBanner = document.getElementById('alert-banner');
  const alertMessage = document.getElementById('alert-message');
  const statusIndicator = document.getElementById('status-indicator');
  const statusText = document.getElementById('status-text');

  const intervalSelect = document.getElementById('interval-select');
  const pollToggleBtn = document.getElementById('poll-toggle-btn');
  const resetBtn = document.getElementById('reset-btn');

  // KPI elements
  const kpiRxThroughput = document.getElementById('kpi-rx-throughput');
  const kpiTxThroughput = document.getElementById('kpi-tx-throughput');
  const kpiRxPps = document.getElementById('kpi-rx-pps');
  const kpiTxPps = document.getElementById('kpi-tx-pps');
  const kpiRxPackets = document.getElementById('kpi-rx-packets');
  const kpiTxPackets = document.getElementById('kpi-tx-packets');
  const kpiRxBytes = document.getElementById('kpi-rx-bytes');
  const kpiTxBytes = document.getElementById('kpi-tx-bytes');

  // Protocol table elements
  const protoTcpPkts = document.getElementById('proto-tcp-pkts');
  const protoTcpBytes = document.getElementById('proto-tcp-bytes');
  const protoTcpShare = document.getElementById('proto-tcp-share');

  const protoUdpPkts = document.getElementById('proto-udp-pkts');
  const protoUdpBytes = document.getElementById('proto-udp-bytes');
  const protoUdpShare = document.getElementById('proto-udp-share');

  const protoIcmpPkts = document.getElementById('proto-icmp-pkts');
  const protoIcmpBytes = document.getElementById('proto-icmp-bytes');
  const protoIcmpShare = document.getElementById('proto-icmp-share');

  const protoOtherPkts = document.getElementById('proto-other-pkts');
  const protoOtherBytes = document.getElementById('proto-other-bytes');
  const protoOtherShare = document.getElementById('proto-other-share');

  // Info elements
  const infoDriverVer = document.getElementById('info-driver-version');
  const infoAbiVer = document.getElementById('info-abi-version');
  const infoSampleSeq = document.getElementById('info-sample-seq');
  const infoLastUpdated = document.getElementById('info-last-updated');

  const toastEl = document.getElementById('toast');

  // Canvases
  const canvasThroughput = document.getElementById('chart-throughput');
  const canvasPackets = document.getElementById('chart-packets');
  const canvasProtocols = document.getElementById('chart-protocols');

  // Helper: Format bytes
  function formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  }

  // Helper: Format number with commas
  function formatNumber(num) {
    return (num || 0).toLocaleString();
  }

  // Toast Notification
  function showToast(message, duration = 3000) {
    toastEl.textContent = message;
    toastEl.classList.remove('hidden');
    setTimeout(() => {
      toastEl.classList.add('hidden');
    }, duration);
  }

  // Setup HiDPI Canvas
  function setupCanvas(canvas) {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    const ctx = canvas.getContext('2d');
    ctx.scale(dpr, dpr);
    return { ctx, width: rect.width, height: rect.height };
  }

  // Draw Line Chart (Throughput or Packets)
  function drawLineChart(canvas, dataPoints, keyRx, keyTx, labelY) {
    const { ctx, width, height } = setupCanvas(canvas);
    ctx.clearRect(0, 0, width, height);

    if (dataPoints.length === 0) {
      ctx.fillStyle = '#64748b';
      ctx.font = '12px system-ui';
      ctx.textAlign = 'center';
      ctx.fillText('Waiting for kernel samples...', width / 2, height / 2);
      return;
    }

    const padLeft = 45;
    const padRight = 15;
    const padTop = 15;
    const padBottom = 25;
    const chartW = width - padLeft - padRight;
    const chartH = height - padTop - padBottom;

    // Find Max Value
    let maxVal = 1;
    dataPoints.forEach((d) => {
      const rxVal = (d.rates && d.rates[keyRx]) || 0;
      const txVal = (d.rates && d.rates[keyTx]) || 0;
      if (rxVal > maxVal) maxVal = rxVal;
      if (txVal > maxVal) maxVal = txVal;
    });
    maxVal = maxVal * 1.15; // 15% headroom

    // Draw Grid Lines & Y-Axis Labels
    ctx.strokeStyle = '#1e293b';
    ctx.lineWidth = 1;
    ctx.fillStyle = '#64748b';
    ctx.font = '10px system-ui';
    ctx.textAlign = 'right';

    const gridSteps = 4;
    for (let i = 0; i <= gridSteps; i++) {
      const yVal = (maxVal / gridSteps) * (gridSteps - i);
      const yPos = padTop + (chartH / gridSteps) * i;

      ctx.beginPath();
      ctx.moveTo(padLeft, yPos);
      ctx.lineTo(width - padRight, yPos);
      ctx.stroke();

      let text = yVal >= 1000 ? (yVal / 1000).toFixed(1) + 'k' : yVal.toFixed(1);
      if (labelY === 'pps') text = Math.round(yVal);
      ctx.fillText(text, padLeft - 6, yPos + 3);
    }

    // Function to draw line series
    function renderSeries(colorKey, strokeColor, fillColor) {
      if (dataPoints.length < 2) return;

      const stepX = chartW / Math.max(MAX_HISTORY - 1, dataPoints.length - 1);
      const startX = width - padRight - (dataPoints.length - 1) * stepX;

      ctx.beginPath();
      dataPoints.forEach((d, idx) => {
        const val = (d.rates && d.rates[colorKey]) || 0;
        const x = startX + idx * stepX;
        const y = padTop + chartH - (val / maxVal) * chartH;
        if (idx === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      });

      // Stroke Line
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = 2;
      ctx.stroke();

      // Fill Area Under Line
      ctx.lineTo(startX + (dataPoints.length - 1) * stepX, padTop + chartH);
      ctx.lineTo(startX, padTop + chartH);
      ctx.closePath();
      ctx.fillStyle = fillColor;
      ctx.fill();
    }

    // Render RX (Cyan) and TX (Purple)
    renderSeries(keyRx, '#38bdf8', 'rgba(56, 189, 248, 0.08)');
    renderSeries(keyTx, '#a855f7', 'rgba(168, 85, 247, 0.08)');
  }

  // Draw Protocol Donut Chart
  function drawDonutChart(canvas, stats) {
    const { ctx, width, height } = setupCanvas(canvas);
    ctx.clearRect(0, 0, width, height);

    const proto = stats.cumulative || {};
    const tcp = (proto.tcp && proto.tcp.packets) || 0;
    const udp = (proto.udp && proto.udp.packets) || 0;
    const icmp = (proto.icmp && proto.icmp.packets) || 0;
    const other = (proto.other && proto.other.packets) || 0;
    const total = tcp + udp + icmp + other;

    const centerX = width / 2;
    const centerY = height / 2;
    const radius = Math.min(centerX, centerY) - 8;
    const innerRadius = radius * 0.65;

    if (total === 0) {
      ctx.beginPath();
      ctx.arc(centerX, centerY, radius, 0, 2 * Math.PI);
      ctx.arc(centerX, centerY, innerRadius, 2 * Math.PI, 0, true);
      ctx.fillStyle = '#232f48';
      ctx.fill();

      ctx.fillStyle = '#64748b';
      ctx.font = '11px system-ui';
      ctx.textAlign = 'center';
      ctx.fillText('No Packets', centerX, centerY + 4);
      return;
    }

    const slices = [
      { label: 'TCP', count: tcp, color: '#38bdf8' },
      { label: 'UDP', count: udp, color: '#f59e0b' },
      { label: 'ICMP', count: icmp, color: '#10b981' },
      { label: 'Other', count: other, color: '#64748b' }
    ];

    let startAngle = -Math.PI / 2;
    slices.forEach((slice) => {
      const sliceAngle = (slice.count / total) * 2 * Math.PI;
      if (sliceAngle > 0) {
        ctx.beginPath();
        ctx.arc(centerX, centerY, radius, startAngle, startAngle + sliceAngle);
        ctx.arc(centerX, centerY, innerRadius, startAngle + sliceAngle, startAngle, true);
        ctx.closePath();
        ctx.fillStyle = slice.color;
        ctx.fill();
        startAngle += sliceAngle;
      }
    });

    // Center summary
    ctx.fillStyle = '#f1f5f9';
    ctx.font = 'bold 12px system-ui';
    ctx.textAlign = 'center';
    ctx.fillText(total > 9999 ? (total / 1000).toFixed(1) + 'k' : total, centerX, centerY - 2);
    ctx.fillStyle = '#94a3b8';
    ctx.font = '9px system-ui';
    ctx.fillText('Total IPv4', centerX, centerY + 12);
  }

  // Update DOM KPI elements with latest stats
  function updateDashboardDOM(stats) {
    const cum = stats.cumulative || {};
    const rates = stats.rates || {};

    // KPIs
    kpiRxThroughput.innerHTML = `${(rates.rx_mbps || 0).toFixed(2)} <span class="kpi-unit">Mbps</span>`;
    kpiTxThroughput.innerHTML = `${(rates.tx_mbps || 0).toFixed(2)} <span class="kpi-unit">Mbps</span>`;
    kpiRxPps.textContent = formatNumber(rates.rx_pps || 0);
    kpiTxPps.textContent = formatNumber(rates.tx_pps || 0);

    kpiRxPackets.textContent = formatNumber(cum.rx_packets || 0);
    kpiTxPackets.textContent = formatNumber(cum.tx_packets || 0);
    kpiRxBytes.textContent = formatBytes(cum.rx_bytes || 0);
    kpiTxBytes.textContent = formatBytes(cum.tx_bytes || 0);

    // Protocol Breakdown Table
    const tcpPkts = (cum.tcp && cum.tcp.packets) || 0;
    const tcpBytes = (cum.tcp && cum.tcp.bytes) || 0;
    const udpPkts = (cum.udp && cum.udp.packets) || 0;
    const udpBytes = (cum.udp && cum.udp.bytes) || 0;
    const icmpPkts = (cum.icmp && cum.icmp.packets) || 0;
    const icmpBytes = (cum.icmp && cum.icmp.bytes) || 0;
    const otherPkts = (cum.other && cum.other.packets) || 0;
    const otherBytes = (cum.other && cum.other.bytes) || 0;

    const totalPkts = tcpPkts + udpPkts + icmpPkts + otherPkts;

    protoTcpPkts.textContent = formatNumber(tcpPkts);
    protoTcpBytes.textContent = formatBytes(tcpBytes);
    protoTcpShare.textContent = totalPkts > 0 ? ((tcpPkts / totalPkts) * 100).toFixed(1) + '%' : '0%';

    protoUdpPkts.textContent = formatNumber(udpPkts);
    protoUdpBytes.textContent = formatBytes(udpBytes);
    protoUdpShare.textContent = totalPkts > 0 ? ((udpPkts / totalPkts) * 100).toFixed(1) + '%' : '0%';

    protoIcmpPkts.textContent = formatNumber(icmpPkts);
    protoIcmpBytes.textContent = formatBytes(icmpBytes);
    protoIcmpShare.textContent = totalPkts > 0 ? ((icmpPkts / totalPkts) * 100).toFixed(1) + '%' : '0%';

    protoOtherPkts.textContent = formatNumber(otherPkts);
    protoOtherBytes.textContent = formatBytes(otherBytes);
    protoOtherShare.textContent = totalPkts > 0 ? ((otherPkts / totalPkts) * 100).toFixed(1) + '%' : '0%';

    // Meta details
    infoSampleSeq.textContent = stats.sample_seq || 0;
    infoLastUpdated.textContent = new Date().toLocaleTimeString();
    if (stats.abi_version) infoAbiVer.textContent = stats.abi_version;

    // Redraw charts
    drawLineChart(canvasThroughput, historyData, 'rx_mbps', 'tx_mbps', 'mbps');
    drawLineChart(canvasPackets, historyData, 'rx_pps', 'tx_pps', 'pps');
    drawDonutChart(canvasProtocols, stats);
  }

  // Set visual status
  function setStatus(state, message) {
    statusIndicator.className = 'status-indicator ' + state;
    statusText.textContent = message;

    if (state === 'offline' || state === 'degraded') {
      alertBanner.classList.remove('hidden');
      alertMessage.textContent = message;
    } else {
      alertBanner.classList.add('hidden');
    }
  }

  // Fetch Health & Driver Info
  async function fetchHealth() {
    try {
      const res = await fetch('/api/health');
      const data = await res.json();
      if (res.ok && data.status === 'healthy') {
        setStatus('online', 'Driver Online (/dev/netstats)');
        if (data.driver_info) {
          infoDriverVer.textContent = data.driver_info.driver_version || '-';
          infoAbiVer.textContent = data.driver_info.abi_version || '-';
          if (data.driver_info.cur_interval_ms) {
            intervalSelect.value = String(data.driver_info.cur_interval_ms);
          }
        }
      } else {
        setStatus('offline', data.error || 'NetStats kernel driver is offline or unavailable');
      }
    } catch (e) {
      setStatus('offline', 'Cannot connect to NetStats backend server');
    }
  }

  // Fetch History on Boot
  async function fetchHistory() {
    try {
      const res = await fetch('/api/history');
      if (res.ok) {
        const list = await res.json();
        if (Array.isArray(list)) {
          historyData = list;
          if (historyData.length > 0) {
            updateDashboardDOM(historyData[historyData.length - 1]);
          }
        }
      }
    } catch (e) {
      console.warn('Initial history fetch failed:', e);
    }
  }

  // Periodic Poll
  async function pollStats() {
    if (!isPolling) return;

    try {
      const res = await fetch('/api/stats');
      if (res.ok) {
        const stats = await res.json();
        setStatus('online', 'Driver Online (/dev/netstats)');

        // Append to history
        if (!historyData.length || historyData[historyData.length - 1].sample_seq !== stats.sample_seq) {
          historyData.push(stats);
          if (historyData.length > MAX_HISTORY) historyData.shift();
        }

        updateDashboardDOM(stats);
      } else {
        const err = await res.json().catch(() => ({}));
        setStatus('offline', err.error || `HTTP ${res.status}: Kernel statistics unavailable`);
      }
    } catch (e) {
      setStatus('offline', 'Lost connection to NetStats backend server');
    }
  }

  function startPolling() {
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(pollStats, pollIntervalMs);
  }

  // Event Listeners
  pollToggleBtn.addEventListener('click', () => {
    isPolling = !isPolling;
    pollToggleBtn.textContent = isPolling ? 'Pause' : 'Resume';
    pollToggleBtn.classList.toggle('btn-secondary', isPolling);
    showToast(isPolling ? 'Live polling resumed' : 'Live polling paused');
    if (isPolling) pollStats();
  });

  resetBtn.addEventListener('click', async () => {
    if (!confirm('Are you sure you want to reset all kernel packet and byte counters?')) {
      return;
    }

    try {
      const res = await fetch('/api/reset', { method: 'POST' });
      if (res.ok) {
        historyData = [];
        showToast('Kernel statistics reset successfully');
        pollStats();
      } else {
        const data = await res.json();
        alert('Failed to reset: ' + (data.error || res.statusText));
      }
    } catch (e) {
      alert('Reset request failed: ' + e.message);
    }
  });

  intervalSelect.addEventListener('change', async () => {
    const newInterval = parseInt(intervalSelect.value, 10);
    try {
      const res = await fetch('/api/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ interval_ms: newInterval })
      });
      if (res.ok) {
        showToast(`Sampling interval updated to ${newInterval} ms`);
        pollIntervalMs = Math.max(newInterval, 500);
        startPolling();
      } else {
        const err = await res.json();
        alert('Failed to update interval: ' + (err.error || res.statusText));
      }
    } catch (e) {
      alert('Configuration request failed: ' + e.message);
    }
  });

  window.addEventListener('resize', () => {
    if (historyData.length > 0) {
      updateDashboardDOM(historyData[historyData.length - 1]);
    }
  });

  // Initialization
  async function init() {
    await fetchHealth();
    await fetchHistory();
    startPolling();
  }

  init();
})();
