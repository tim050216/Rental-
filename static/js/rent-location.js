function getGPS(onLocation) {
  navigator.geolocation?.getCurrentPosition(
    ({ coords }) => onLocation(coords.latitude, coords.longitude),
    undefined,
    { maximumAge: 60000 }
  );
}

function hasRentLocation(lat, lon) {
  // Listings whose address could not be geocoded are stored at (0, 0).
  return Number.isFinite(lat) && Number.isFinite(lon) && (lat !== 0 || lon !== 0);
}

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

function findRentAreaName(features, lat, lon) {
  const match = features.find(({ geometry }) => {
    if (geometry?.type === 'Polygon') return containsPoint(geometry.coordinates, lon, lat);
    return geometry?.type === 'MultiPolygon' &&
      geometry.coordinates.some(polygon => containsPoint(polygon, lon, lat));
  });
  return match?.properties?.AREA_NAME || '';
}

function distanceInMeters(fromLat, fromLon, toLat, toLon) {
  const radians = Math.PI / 180;
  const halfLat = (toLat - fromLat) * radians / 2;
  const halfLon = (toLon - fromLon) * radians / 2;
  const haversine = Math.sin(halfLat) ** 2
    + Math.cos(fromLat * radians) * Math.cos(toLat * radians) * Math.sin(halfLon) ** 2;
  const earthRadius = 6371000;
  return 2 * earthRadius * Math.asin(Math.sqrt(Math.min(1, haversine)));
}
