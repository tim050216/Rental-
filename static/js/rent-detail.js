const mapLink = document.getElementById('map-return');
mapLink.addEventListener('click', (event) => {
  if (document.referrer === mapLink.href && window.history.length > 1
      && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    window.history.back();
  }
});

async function showRentArea(lat, lon) {
  const area = document.getElementById('rent-area');
  area.textContent = '지역 확인 중…';
  try {
    const response = await fetch(area.dataset.url);
    if (!response.ok) throw new Error('지역 조회 실패');
    const { features } = await response.json();
    const areaName = findRentAreaName(features, lat, lon);
    area.textContent = areaName || '일치하는 지역 없음';
    if (areaName) {
      const url = new URL(window.location.href);
      url.searchParams.set('area_name', areaName);
      window.location.replace(url);
    }
  } catch {
    area.textContent = '지역을 불러오지 못했습니다';
  }
}

const distance = document.getElementById('rent-distance');
if (distance) {
  const listingLat = Number(distance.dataset.lat);
  const listingLon = Number(distance.dataset.lon);
  if (hasRentLocation(listingLat, listingLon) && Math.abs(listingLat) <= 90 && Math.abs(listingLon) <= 180) {
    document.getElementById('rent-coordinates').textContent =
      `${listingLat.toFixed(6)}, ${listingLon.toFixed(6)}`;
    if (!new URLSearchParams(window.location.search).has('area_name')) {
      showRentArea(listingLat, listingLon);
    }
    getGPS((lat, lon) => {
      const meters = distanceInMeters(lat, lon, listingLat, listingLon);
      distance.textContent = `${(meters / 1000).toFixed(1)} km`;
    });
  }
}

const photoDialog = document.getElementById('photo-dialog');
const zoomImage = document.getElementById('zoom-image');
const zoomStage = document.getElementById('zoom-stage');
let zoom = 1;

function setZoom(level) {
  zoom = Math.min(8, Math.max(0.5, level));
  zoomImage.style.transform = `scale(${zoom})`;
}

document.querySelectorAll('.rent-photo').forEach((photo) => {
  photo.addEventListener('click', (event) => {
    event.preventDefault();
    zoomImage.src = photo.href;
    setZoom(1);
    photoDialog.showModal();
    zoomStage.scrollTo(0, 0);
  });
});

document.getElementById('zoom-in').addEventListener('click', () => setZoom(zoom + 0.4));
document.getElementById('zoom-out').addEventListener('click', () => setZoom(zoom - 0.4));
document.getElementById('zoom-reset').addEventListener('click', () => setZoom(1));
document.getElementById('close-photo').addEventListener('click', () => photoDialog.close());
zoomImage.addEventListener('click', () => setZoom(zoom + 0.5));
zoomStage.addEventListener('wheel', (event) => {
  event.preventDefault();
  setZoom(zoom + (event.deltaY < 0 ? 0.25 : -0.25));
}, { passive: false });
photoDialog.addEventListener('click', (event) => {
  if (event.target === photoDialog) photoDialog.close();
});

const reportDialog = document.getElementById('report-dialog');
const reportForm = document.getElementById('report_id');
const reportSubmit = document.getElementById('submit');
const reportError = document.getElementById('report-error');
const reportStatus = document.getElementById('report-status');

document.getElementById('open-report').addEventListener('click', () => {
  reportError.textContent = '';
  reportStatus.textContent = '';
  reportDialog.showModal();
});
document.getElementById('cancel-report').addEventListener('click', () => reportDialog.close());

reportForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  reportSubmit.disabled = true;
  reportError.textContent = '';
  try {
    const response = await fetch(reportForm.action, { method: 'POST', body: new FormData(reportForm) });
    if (!response.ok || (await response.json()).result !== 'success') {
      throw new Error('Report submission failed');
    }
    reportForm.reset();
    reportDialog.close();
    reportStatus.textContent = '신고가 접수되었습니다.';
  } catch {
    reportError.textContent = '신고를 접수하지 못했습니다. 다시 시도해 주세요.';
  } finally {
    reportSubmit.disabled = false;
  }
});

const rentMap = document.getElementById('rent-map');
if (rentMap && window.L) {
  const home = [Number(rentMap.dataset.lat), Number(rentMap.dataset.lon)];
  const map = L.map(rentMap, { scrollWheelZoom: false }).setView(home, 15);

  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
  }).addTo(map);

  L.marker(home, { alt: '매물 위치' }).addTo(map).bindPopup('매물 위치');

  function showStops(stops, name, color, radius) {
    stops.forEach((stop) => {
      const label = document.createElement('span');
      label.textContent = `${stop.name || name} · 도보 약 ${Math.round(stop.distance)}m`;
      L.circleMarker([stop.latitude, stop.longitude], {
        radius, color: 'white', weight: 2, fillColor: color, fillOpacity: 1
      }).addTo(map).bindTooltip(label);
    });
  }

  showStops(JSON.parse(rentMap.dataset.streetStops), '버스 정류장', '#2a78d6', 7);
  showStops(JSON.parse(rentMap.dataset.stations), '지하철 · LRT 역', '#eb6834', 10);
}
