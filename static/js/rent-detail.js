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
      // 페이지를 다시 열지 않고 범죄 통계 부분만 바꿉니다.
      const page = await fetch(url);
      if (!page.ok) throw new Error('범죄 통계 조회 실패');
      const html = new DOMParser().parseFromString(await page.text(), 'text/html');
      document.querySelector('.rent-crime-grades').replaceWith(html.querySelector('.rent-crime-grades'));
      window.history.replaceState(null, '', url);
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
let showStops = () => {};
if (rentMap && window.L) {
  const home = [Number(rentMap.dataset.lat), Number(rentMap.dataset.lon)];
  const map = L.map(rentMap, { scrollWheelZoom: false, zoomSnap: 0.5 }).setView(home, 15.5);

  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
  }).addTo(map);

  function mapIcon(emoji, type, size) {
    return L.divIcon({
      html: `<span class="rent-map-icon is-${type}">${emoji}</span>`,
      className: 'rent-map-pin',
      iconSize: [size, size]
    });
  }

  L.marker(home, { icon: mapIcon('🏠', 'home', 32), zIndexOffset: 1000 })
    .addTo(map).bindTooltip('매물 위치', { offset: [20, 0] });

  // 검색한 주소가 있으면 매물과 함께 보이게, 없으면 매물을 가운데에 둡니다.
  let searchMarker = null;
  function centerMap(zoomLevel) {
    if (searchMarker) {
      map.fitBounds([home, searchMarker.getLatLng()], { paddingTopLeft: [85, 50], paddingBottomRight: [50, 50], maxZoom: zoomLevel, animate: false });
    } else {
      map.setView(home, zoomLevel, { animate: false });
    }
  }

  const addressSearch = document.getElementById('address-search');
  const addressButton = document.getElementById('address-search-button');
  const addressStatus = document.getElementById('address-search-status');

  function showSearchResult({ title, detail }, meters) {
    const addTo = (parent, tag, className, text = '') => {
      const element = document.createElement(tag);
      element.className = className;
      element.textContent = text;
      parent.append(element);
      return element;
    };
    addressStatus.textContent = '';
    const card = addTo(addressStatus, 'div', 'search-result');
    const place = addTo(card, 'div', 'search-result-place');
    addTo(place, 'strong', '', `📍 ${title}`);
    addTo(place, 'small', '', detail);
    const distanceBox = addTo(card, 'div', 'search-result-distance');
    addTo(distanceBox, 'small', '', '매물에서 직선거리');
    addTo(distanceBox, 'strong', '', meters < 1000 ? `${Math.round(meters)} m` : `${(meters / 1000).toFixed(1)} km`);
  }

  addressSearch.addEventListener('submit', async (event) => {
    event.preventDefault();
    const address = document.getElementById('address-query').value.trim();
    if (!address || addressButton.disabled) return;

    addressButton.disabled = true;
    addressStatus.textContent = '검색 중입니다…';
    try {
      const response = await fetch(`${addressSearch.dataset.url}?address=${encodeURIComponent(address)}`);
      const result = await response.json();
      if (!response.ok) {
        addressStatus.textContent = result.error;
        return;
      }

      const label = document.createElement('span');
      label.textContent = result.title;
      searchMarker?.remove();
      searchMarker = L.marker([result.latitude, result.longitude], {
        icon: mapIcon('📍', 'search', 32), zIndexOffset: 1000
      }).addTo(map).bindTooltip(label, { offset: [20, 0] });
      map.closePopup();
      centerMap(15.5);

      showSearchResult(result, distanceInMeters(...home, result.latitude, result.longitude));
    } catch (error) {
      console.error(error);
      addressStatus.textContent = '주소를 검색하지 못했습니다. 잠시 후 다시 시도해주세요.';
    } finally {
      addressButton.disabled = false;
    }
  });

  // "Line 1 (Yonge-University)" -> { number: '1', name: 'Yonge-University' }
  function subwayLine(route) {
    const [, number, name] = route.match(/^Line (\d+) \(?(.*?)\)?$/) || [];
    return number ? { number, name } : null;
  }

  // 아이콘을 누르면 이곳에 서는 지하철 · 버스와 평균 배차 간격을 보여줍니다.
  function frequencyBox(stop) {
    const addTo = (parent, tag, className, text = '') => {
      const element = document.createElement(tag);
      element.className = className;
      element.textContent = text;
      parent.append(element);
      return element;
    };
    const directions = { East: '동쪽 방면', West: '서쪽 방면', South: '남쪽 방면', North: '북쪽 방면' };
    const periods = { rush: '출근시간대', day: '낮', evening: '저녁', weekend: '주말' };

    const box = document.createElement('div');
    box.className = 'bus-popup';
    addTo(box, 'strong', 'bus-stop-name', stop.station ? `${stop.name}역` : stop.name);
    addTo(box, 'div', 'bus-walk', `🚶 걸어서 약 ${Math.max(1, Math.round(stop.distance / 67))}분 (${Math.round(stop.distance)}m)`);

    // 300번대는 심야 버스이므로 아래에 따로 모읍니다.
    const isNight = ({ route }) => /^3\d\d /.test(route);

    // 지하철은 양쪽 방향을 노선 하나로 합치고, 간격은 더 긴 쪽으로 보여줍니다.
    const lines = new Map();
    stop.routes.filter(({ route }) => subwayLine(route)).forEach((route) => {
      const merged = lines.get(route.route);
      if (!merged) {
        lines.set(route.route, { ...route });
        return;
      }
      merged.direction += ` ↔ ${route.direction}`;
      Object.keys(periods).forEach((key) => {
        merged[key] = Math.max(merged[key], route[key]) || '';
      });
    });
    const buses = stop.routes.filter((route) => !isNight(route) && !subwayLine(route.route));

    [...lines.values(), ...buses].forEach((route) => {
      const line = subwayLine(route.route);
      const [, number, name] = line
        ? [null, `${line.number}호선`, line.name]
        : route.route.match(/^(\d+) (.*)$/) || [null, route.route, ''];
      const usual = Number(route.day || route.rush || route.evening || route.weekend);
      const card = addTo(box, 'div', 'bus-route');

      const title = addTo(card, 'div', 'bus-title');
      addTo(title, 'span', `bus-number${line ? ` is-line-${line.number}` : ''}`, number);
      const names = addTo(title, 'span', 'bus-name', name);
      addTo(names, 'small', '', directions[route.direction] || route.direction);

      if (!usual) {
        addTo(card, 'div', 'bus-walk', '이른 아침 등 일부 시간에만 운행해요');
        return;
      }
      const [level, label] = usual <= 10 ? ['often', '자주 와요'] : usual <= 20 ? ['normal', '보통'] : ['rare', '가끔 와요'];
      addTo(title, 'span', `bus-level is-${level}`, label);

      const grid = addTo(card, 'div', 'bus-times');
      Object.entries(periods).forEach(([key, period]) => {
        const cell = addTo(grid, 'div', '');
        addTo(cell, 'small', '', period);
        addTo(cell, 'b', '', !route[key] ? '없음' : route[key] > 60 ? '1시간+' : `${route[key]}분마다`);
      });
    });

    const nights = [...new Set(stop.routes.filter(isNight).map(({ route }) => route))];
    if (nights.length) addTo(box, 'div', 'bus-night', `🌙 심야 버스 ${nights.join(', ')}`);
    addTo(box, 'small', 'bus-note', stop.routes.length ? '시간표 기준 평균이라 실제와 다를 수 있어요.' : '배차 정보가 없어요.');
    return box;
  }

  showStops = (stops, name, emoji, type) => {
    stops.forEach((stop) => {
      const label = document.createElement('span');
      const lines = [...new Set((stop.routes || []).map(({ route }) => subwayLine(route)?.number).filter(Boolean))];
      const title = `${stop.name || name}${type === 'station' ? '역' : ''}`;
      label.textContent = `${[title, ...lines.map((line) => `${line}호선`)].join(' · ')} · 도보 약 ${Math.round(stop.distance)}m`;
      const marker = L.marker([stop.latitude, stop.longitude], { icon: mapIcon(emoji, type, 24), riseOnHover: true })
        .addTo(map).bindTooltip(label, { offset: [14, 0] });
      if (stop.routes) {
        marker.bindPopup(frequencyBox({ ...stop, station: type === 'station' }), {
          maxHeight: 260,
          maxWidth: Math.min(330, rentMap.clientWidth - 110),
          autoPanPaddingTopLeft: [60, 10]
        });
        marker.on('click', () => marker.closeTooltip());
      }
    });
  };

  // 지도를 누르면 같은 지도를 큰 창으로 옮기고, 닫으면 제자리로 돌려놓습니다.
  const mapDialog = document.getElementById('map-dialog');

  function openMap() {
    if (mapDialog.open) return;
    mapDialog.append(rentMap);
    mapDialog.showModal();
    map.invalidateSize();
    centerMap(16);
    map.scrollWheelZoom.enable();
  }

  map.on('click', openMap);
  document.getElementById('open-map').addEventListener('click', openMap);
  document.getElementById('close-map').addEventListener('click', () => mapDialog.close());
  mapDialog.addEventListener('close', () => {
    document.getElementById('rent-map-box').append(rentMap);
    map.invalidateSize();
    centerMap(15.5);
    map.scrollWheelZoom.disable();
  });
}

// 주변 정보를 받아 개수를 채우고 지도에 아이콘을 추가합니다.
async function loadNearby(url, groups) {
  let data = {};
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error('주변 정보 조회 실패');
    data = await response.json();
  } catch (error) {
    console.error(error);
  }
  groups.forEach(([key, name, emoji, type]) => {
    const places = data[key];
    document.querySelector(`[data-count="${key}"]`).textContent = places ? `${places.length}개` : '정보 없음';
    if (places) showStops(places, name, emoji, type);
  });
}

if (rentMap) {
  // 두 요청이 같은 도보 지도를 쓰므로 차례대로 보냅니다.
  loadNearby(rentMap.dataset.ttcUrl, [
    ['street_stops', '버스 정류장', '🚌', 'street'],
    ['stations', '지하철 · LRT 역', '🚇', 'station']
  ]).then(() => loadNearby(rentMap.dataset.placesUrl, [
    ['markets', '마트 · 식료품점', '🛒', 'market'],
    ['schools', '학교', '🏫', 'school'],
    ['universities', '대학교 · 칼리지', '🎓', 'university']
  ]));
}
