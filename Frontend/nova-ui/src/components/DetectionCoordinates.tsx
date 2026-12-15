import type { TrackedDetection } from '@/api';

const finite = (value: unknown): value is number => typeof value === 'number' && Number.isFinite(value);
const pixel = (value: number) => Number.isInteger(value) ? String(value) : value.toFixed(1);

function hasPixelCoordinates(target: TrackedDetection) {
  return finite(target.center_x_px) && finite(target.center_y_px)
    && finite(target.bbox_x1_px) && finite(target.bbox_y1_px)
    && finite(target.bbox_x2_px) && finite(target.bbox_y2_px);
}

export default function DetectionCoordinates({ target }: { target: TrackedDetection }) {
  if (!hasPixelCoordinates(target)) {
    return <>
      <span>Centre coordinates: Unavailable</span>
      <span>Bounding-box coordinates: Unavailable</span>
      <span>Source frame: Unavailable</span>
    </>;
  }
  const frameAvailable = finite(target.frame_width_px) && finite(target.frame_height_px);
  return <>
    <span>Centre X: {pixel(target.center_x_px!)} px · Centre Y: {pixel(target.center_y_px!)} px</span>
    <span>X1: {pixel(target.bbox_x1_px!)} px · Y1: {pixel(target.bbox_y1_px!)} px · X2: {pixel(target.bbox_x2_px!)} px · Y2: {pixel(target.bbox_y2_px!)} px</span>
    <span>Source frame: {frameAvailable ? `${pixel(target.frame_width_px!)} × ${pixel(target.frame_height_px!)} px` : 'Unavailable'} · Origin: top-left</span>
  </>;
}
