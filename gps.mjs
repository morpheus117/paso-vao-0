function valid({ latitude: x, longitude: y }) {
  return (
    Number.isFinite(x) &&
    Number.isFinite(y) &&
    Math.abs(x) <= 90 &&
    Math.abs(y) <= 180
  );
}
function distance(a, b) {
  const rad = Math.PI / 180;
  const h =
    Math.sin(((a.latitude - b.latitude) * rad) / 2) ** 2 +
    Math.cos(a.latitude * rad) *
      Math.cos(b.latitude * rad) *
      Math.sin(((a.longitude - b.longitude) * rad) / 2) ** 2;
  return 12742000 * Math.asin(Math.sqrt(Math.min(h, 1)));
}
export function nearby(position, inventory, route) {
  const { accuracy } = position;
  if (
    !valid(position) ||
    !Number.isFinite(accuracy) ||
    accuracy <= 0 ||
    accuracy > 30 ||
    inventory.some(
      (a) =>
        a.validated !== true || a.coordinatesVerified !== true || !valid(a),
    )
  )
    return null;
  const candidates = inventory.filter(
    (a) => distance(a, position) <= 100 + accuracy,
  );
  const [one] = candidates;
  return candidates.length === 1 &&
    one.route === route &&
    distance(one, position) + accuracy <= 100
    ? one
    : null;
}
