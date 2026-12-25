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

function distanceInMeters(fromLat, fromLon, toLat, toLon) {
  const radians = Math.PI / 180;
  const halfLat = (toLat - fromLat) * radians / 2;
  const halfLon = (toLon - fromLon) * radians / 2;
  const haversine = Math.sin(halfLat) ** 2
    + Math.cos(fromLat * radians) * Math.cos(toLat * radians) * Math.sin(halfLon) ** 2;
  const earthRadius = 6371000;
  return 2 * earthRadius * Math.asin(Math.sqrt(Math.min(1, haversine)));
}
