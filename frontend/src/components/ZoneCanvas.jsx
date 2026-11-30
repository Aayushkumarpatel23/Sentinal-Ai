import React, { useEffect, useRef } from 'react';

const POSE_EDGES = [
  [5, 6], [5, 7], [7, 9], [6, 8], [8, 10],
  [5, 11], [6, 12], [11, 12], [11, 13], [13, 15], [12, 14], [14, 16],
];

export default function ZoneCanvas({
  detections,
  zones = [],
  triggeredZones = [],
  isDrawingZone = false,
  draftPoints = [],
  onAddPoint,
  showObjects = true,
  showFaces = true,
  showWeapons = true,
  showPoses = true,
}) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;
    canvas.width = rect.width;
    canvas.height = rect.height;

    const ctx = canvas.getContext('2d');
    const W = canvas.width;
    const H = canvas.height;
    ctx.clearRect(0, 0, W, H);

    // 1. Restricted Zones
    for (const zone of zones) {
      const pts = zone.polygon_points || [];
      if (pts.length < 3) continue;
      const isTriggered = triggeredZones.includes(zone.id);
      ctx.save();
      ctx.beginPath();
      pts.forEach((p, idx) => {
        const px = p.x * W;
        const py = p.y * H;
        if (idx === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.closePath();

      if (!zone.is_active) {
        ctx.strokeStyle = 'rgba(148, 163, 184, 0.45)';
        ctx.setLineDash([5, 5]);
        ctx.lineWidth = 1.5;
        ctx.stroke();
      } else {
        ctx.fillStyle = isTriggered ? 'rgba(239, 68, 68, 0.28)' : 'rgba(239, 68, 68, 0.10)';
        ctx.fill();
        ctx.strokeStyle = isTriggered ? '#ff2a2a' : zone.color || '#ef4444';
        ctx.lineWidth = isTriggered ? 3 : 2;
        ctx.stroke();
      }

      const labelX = pts[0].x * W + 6;
      const labelY = Math.max(18, pts[0].y * H - 6);
      ctx.font = '600 11px "JetBrains Mono", monospace';
      ctx.fillStyle = zone.is_active ? '#fca5a5' : '#94a3b8';
      ctx.fillText(
        `${zone.name}${!zone.is_active ? ' [DISARMED]' : isTriggered ? ' [BREACH]' : ''}`,
        labelX,
        labelY
      );
      ctx.restore();
    }

    // 2. Draft Zone Polygon while drawing
    if (isDrawingZone && draftPoints.length > 0) {
      ctx.save();
      ctx.beginPath();
      draftPoints.forEach((p, idx) => {
        const px = p.x * W;
        const py = p.y * H;
        if (idx === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      });
      ctx.strokeStyle = '#22d3ee';
      ctx.lineWidth = 2;
      ctx.setLineDash([6, 4]);
      ctx.stroke();

      draftPoints.forEach((p, idx) => {
        ctx.beginPath();
        ctx.arc(p.x * W, p.y * H, idx === 0 ? 6 : 4, 0, Math.PI * 2);
        ctx.fillStyle = idx === 0 ? '#22d3ee' : '#38bdf8';
        ctx.fill();
      });
      ctx.restore();
    }

    // 3. Pose Skeletons
    if (showPoses && detections?.poses) {
      ctx.save();
      ctx.strokeStyle = 'rgba(56, 189, 248, 0.7)';
      ctx.lineWidth = 1.8;
      for (const pose of detections.poses) {
        const kpts = pose.keypoints_norm || [];
        for (const [a, b] of POSE_EDGES) {
          if (kpts[a] && kpts[b] && kpts[a][2] > 0.35 && kpts[b][2] > 0.35) {
            ctx.beginPath();
            ctx.moveTo(kpts[a][0] * W, kpts[a][1] * H);
            ctx.lineTo(kpts[b][0] * W, kpts[b][1] * H);
            ctx.stroke();
          }
        }
      }
      ctx.restore();
    }

    // 4. YOLOv8 Objects + ByteTrack IDs
    if (showObjects && detections?.objects) {
      for (const obj of detections.objects) {
        const [x1, y1, x2, y2] = obj.bbox_norm;
        const bx = x1 * W;
        const by = y1 * H;
        const bw = (x2 - x1) * W;
        const bh = (y2 - y1) * H;
        const isPerson = obj.label === 'person';
        const color = isPerson ? '#22d3ee' : '#38bdf8';

        ctx.save();
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.8;
        ctx.strokeRect(bx, by, bw, bh);

        const tag = `${obj.label.toUpperCase()}${obj.track_id != null ? ` #${obj.track_id}` : ''} ${(
          obj.confidence * 100
        ).toFixed(0)}%`;
        ctx.font = '600 11px "JetBrains Mono", monospace';
        const tw = ctx.measureText(tag).width + 10;
        ctx.fillStyle = 'rgba(7, 10, 15, 0.85)';
        ctx.fillRect(bx, Math.max(0, by - 19), tw, 18);
        ctx.fillStyle = color;
        ctx.fillText(tag, bx + 5, Math.max(13, by - 6));
        ctx.restore();
      }
    }

    // 5. Face Recognition Overlays
    if (showFaces && detections?.faces) {
      for (const face of detections.faces) {
        const [x1, y1, x2, y2] = face.bbox_norm;
        const bx = x1 * W;
        const by = y1 * H;
        const bw = (x2 - x1) * W;
        const bh = (y2 - y1) * H;
        const known = face.status === 'KNOWN';
        const color = known ? '#10b981' : '#f59e0b';

        ctx.save();
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.2;
        ctx.strokeRect(bx, by, bw, bh);

        const tag = known
          ? `KNOWN: ${face.name} ${(face.similarity * 100).toFixed(0)}%`
          : `UNKNOWN (${(face.det_score * 100).toFixed(0)}%)`;
        ctx.font = '600 11px "JetBrains Mono", monospace';
        const tw = ctx.measureText(tag).width + 10;
        ctx.fillStyle = 'rgba(7, 10, 15, 0.88)';
        ctx.fillRect(bx, Math.min(H - 18, by + bh + 2), tw, 18);
        ctx.fillStyle = color;
        ctx.fillText(tag, bx + 5, Math.min(H - 5, by + bh + 15));
        ctx.restore();
      }
    }

    // 6. Dedicated Weapon Detections
    if (showWeapons && detections?.weapons) {
      for (const wp of detections.weapons) {
        const [x1, y1, x2, y2] = wp.bbox_norm;
        const bx = x1 * W;
        const by = y1 * H;
        const bw = (x2 - x1) * W;
        const bh = (y2 - y1) * H;

        ctx.save();
        ctx.strokeStyle = '#ef4444';
        ctx.lineWidth = 3;
        ctx.strokeRect(bx, by, bw, bh);
        const tag = `WEAPON: ${wp.label.toUpperCase()} ${(wp.confidence * 100).toFixed(0)}%`;
        ctx.font = '700 12px "JetBrains Mono", monospace';
        const tw = ctx.measureText(tag).width + 12;
        ctx.fillStyle = 'rgba(185, 28, 28, 0.92)';
        ctx.fillRect(bx, Math.max(0, by - 22), tw, 21);
        ctx.fillStyle = '#ffffff';
        ctx.fillText(tag, bx + 6, Math.max(15, by - 7));
        ctx.restore();
      }
    }
  }, [detections, zones, triggeredZones, isDrawingZone, draftPoints, showObjects, showFaces, showWeapons, showPoses]);

  const handleClick = (e) => {
    if (!isDrawingZone || !onAddPoint) return;
    const rect = canvasRef.current.getBoundingClientRect();
    const x = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const y = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    onAddPoint({ x: Number(x.toFixed(4)), y: Number(y.toFixed(4)) });
  };

  return (
    <canvas
      ref={canvasRef}
      onClick={handleClick}
      className={`absolute inset-0 h-full w-full ${isDrawingZone ? 'cursor-crosshair' : 'pointer-events-none'}`}
    />
  );
}
