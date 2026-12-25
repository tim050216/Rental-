const mapLink = document.getElementById('map-return');
mapLink.addEventListener('click', (event) => {
  if (document.referrer === mapLink.href && window.history.length > 1
      && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    window.history.back();
  }
});

const distance = document.getElementById('rent-distance');
if (distance) {
  const listingLat = Number(distance.dataset.lat);
  const listingLon = Number(distance.dataset.lon);
  if (hasRentLocation(listingLat, listingLon)) {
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
