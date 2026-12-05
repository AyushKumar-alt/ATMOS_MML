/** Formatting utilities for geospatial coordinates and temporal metadata. */

/**
 * Format latitude and longitude into scientific hemisphere notation.
 * Negative latitude = S, Positive latitude = N.
 * Negative longitude = W, Positive longitude = E.
 * Example: -8.600, -57.268 -> "8.600°S, 57.268°W"
 */
export function formatCoordinates(lat?: number | null, lon?: number | null): string {
  if (lat === null || lat === undefined || lon === null || lon === undefined) {
    return 'Coordinates N/A';
  }
  const latHemi = lat < 0 ? 'S' : 'N';
  const lonHemi = lon < 0 ? 'W' : 'E';
  return `${Math.abs(lat).toFixed(3)}°${latHemi}, ${Math.abs(lon).toFixed(3)}°${lonHemi}`;
}

/**
 * Format target-to-input acquisition gap in days, preserving signed direction.
 * Positive = target acquired after input cloudy pass.
 * Negative = target acquired before input cloudy pass.
 */
export function formatTargetGapDays(days?: number | null): string {
  if (days === null || days === undefined) {
    return 'N/A';
  }
  const sign = days > 0 ? '+' : days < 0 ? '-' : '';
  const absDays = Math.abs(days).toFixed(2);
  const order =
    days > 0
      ? 'target after input'
      : days < 0
      ? 'target before input'
      : 'same day';
  return `${sign}${absDays} days (${order})`;
}

/**
 * Format SAR-to-optical co-registration gap in hours, preserving signed offset.
 */
export function formatSarGapHours(hours?: number | null): string {
  if (hours === null || hours === undefined) {
    return 'N/A';
  }
  const sign = hours > 0 ? '+' : hours < 0 ? '-' : '';
  const absHours = Math.abs(hours).toFixed(2);
  return `${sign}${absHours} hours`;
}

