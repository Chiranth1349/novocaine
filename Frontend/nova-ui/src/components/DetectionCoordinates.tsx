import type { TrackedDetection } from '@/api';

const number = (value: unknown): number | null => typeof value === 'number' && Number.isFinite(value) ? value : null;
const format = (value: number) => Number.isInteger(value) ? String(value) : value.toFixed(1);

export default function DetectionCoordinates({ target }: { target: TrackedDetection }) {
  const x1 = number(target.x1_px ?? target.bbox_x1_px);
  const y1 = number(target.y1_px ?? target.bbox_y1_px);
  const x2 = number(target.x2_px ?? target.bbox_x2_px);
  const y2 = number(target.y2_px ?? target.bbox_y2_px);
  const cx = number(target.center_x_px);
  const cy = number(target.center_y_px);
  const width = number(target.frame_width_px);
  const height = number(target.frame_height_px);
  return <>
    <span>Centre X: {cx === null ? 'Unavailable' : `${format(cx)} px`} · Centre Y: {cy === null ? 'Unavailable' : `${format(cy)} px`}</span>
    <span>X1: {x1 === null ? 'Unavailable' : `${format(x1)} px`} · Y1: {y1 === null ? 'Unavailable' : `${format(y1)} px`} · X2: {x2 === null ? 'Unavailable' : `${format(x2)} px`} · Y2: {y2 === null ? 'Unavailable' : `${format(y2)} px`}</span>
    <span>Source frame: {width === null || height === null ? 'Unavailable' : `${format(width)} × ${format(height)} px`} · Origin: top-left</span>
  </>;
}
