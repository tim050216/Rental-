const mapLink = document.getElementById('map-return');
mapLink.addEventListener('click', (event) => {
  if (document.referrer === mapLink.href && window.history.length > 1
      && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    window.history.back();
  }
});

// GeoJSON 좌표 순서는 [경도, 위도]. 경계선 위의 점도 해당 지역에 포함합니다.
function containsPoint(rings, lon, lat) {
  let inside = false;
  for (const ring of rings) {
    // 내부 구멍도 교차 횟수에 포함합니다.
    for (let i = 1; i < ring.length; i++) {
      const [x1, y1] = ring[i - 1];
      const [x2, y2] = ring[i];
      if (lat < Math.min(y1, y2) || lat > Math.max(y1, y2)) continue;
      if (y1 === y2) {
        if (lon >= Math.min(x1, x2) && lon <= Math.max(x1, x2)) return true;
        continue;
      }
      const x = x1 + (lat - y1) * (x2 - x1) / (y2 - y1);
      if (Math.abs(x - lon) < 1e-10) return true;
      if ((y1 > lat) !== (y2 > lat) && x > lon) inside = !inside;
    }
  }
  return inside;
}

async function showRentArea(lat, lon) {
  const area = document.getElementById('rent-area');
  area.textContent = '지역 확인 중…';
  try {
    const response = await fetch(area.dataset.url);
    if (!response.ok) throw new Error('지역 조회 실패');
    const { features } = await response.json();
    const match = features.find(({ geometry }) => {
      if (geometry?.type === 'Polygon') return containsPoint(geometry.coordinates, lon, lat);
      return geometry?.type === 'MultiPolygon' &&
        geometry.coordinates.some(polygon => containsPoint(polygon, lon, lat));
    });
    area.textContent = match?.properties?.AREA_NAME || '일치하는 지역 없음';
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
    showRentArea(listingLat, listingLon);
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
