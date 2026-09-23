function renderFlightMap(elementId, points) {
  const el = document.getElementById(elementId);
  if (!el) return;

  const fallback = [-16.767, -47.613];
  const latLngs = points.map((point) => [point.lat, point.lon]);
  const map = L.map(elementId, { scrollWheelZoom: false }).setView(latLngs[0] || fallback, latLngs.length ? 15 : 11);

  const streetTiles = L.tileLayer("https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png", {
    subdomains: "abcd",
    maxZoom: 20,
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
  }).addTo(map);

  let fallbackEnabled = false;
  streetTiles.on("tileerror", () => {
    if (fallbackEnabled) return;
    fallbackEnabled = true;
    map.removeLayer(streetTiles);
    L.tileLayer(
      "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
      {
        maxZoom: 19,
        attribution: "Tiles &copy; Esri and imagery providers",
      },
    ).addTo(map);
  });

  if (!latLngs.length) {
    L.marker(fallback).addTo(map).bindPopup("Sem pontos de telemetria.");
    return;
  }

  const line = L.polyline(latLngs, { color: "#047857", weight: 4, opacity: 0.9 }).addTo(map);
  L.marker(latLngs[0]).addTo(map).bindPopup(`Inicio<br>${points[0].timestamp}`);
  L.marker(latLngs[latLngs.length - 1]).addTo(map).bindPopup(`Fim<br>${points[points.length - 1].timestamp}`);

  const bounds = line.getBounds();
  L.rectangle(bounds, { color: "#0f172a", weight: 1, dashArray: "4", fillOpacity: 0.03 }).addTo(map);
  map.fitBounds(bounds, { padding: [28, 28] });
}
