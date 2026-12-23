// Replay a camera-track/1 file on a Three.js camera, and build constant-speed spline paths.
// No imports: pass in Three.js objects, so this file works with any bundler or version.

export function verticalFov(focalMm, sensorWidthMm, aspect) {
  // the sensor width is fitted to the frame width, as in Blender with sensor_fit HORIZONTAL
  return (2 * Math.atan(sensorWidthMm / aspect / (2 * focalMm)) * 180) / Math.PI;
}

export function applyTrackFrame(camera, track, index) {
  if (track.format !== "camera-track/1") throw new Error("not a camera-track/1 file");
  const i = Math.min(track.frames.length - 1, Math.max(0, Math.round(index)));
  const frame = track.frames[i];
  const [width, height] = track.resolution;
  camera.position.set(...frame.position);
  camera.quaternion.set(...frame.quaternion);
  camera.aspect = width / height;
  camera.fov = verticalFov(frame.focal_mm, track.sensor_width_mm, camera.aspect);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  return frame;
}

// Frame index for a clock in seconds. Drive the camera from time, never from a per-call counter,
// so that a 60 Hz and a 144 Hz display show the same move.
export function frameAtTime(track, seconds) {
  return Math.min(track.frames.length - 1, Math.max(0, Math.floor(seconds * track.fps + 1e-6)));
}

// For a live THREE.CatmullRomCurve3: getPointAt() is only as even as its length table.
// The default of 200 divisions covers the whole curve, however many control points it has.
export function prepareConstantSpeed(curve, divisionsPerSegment = 500) {
  const segments = curve.closed ? curve.points.length : curve.points.length - 1;
  curve.arcLengthDivisions = Math.max(200, segments * divisionsPerSegment);
  curve.updateArcLengths();
  return curve;
}

// Largest relative deviation from the mean step length over `frames` equal steps of getPointAt.
export function speedVariation(curve, frames) {
  const steps = [];
  let previous = curve.getPointAt(0);
  for (let i = 1; i <= frames; i += 1) {
    const current = curve.getPointAt(i / frames);
    steps.push(current.distanceTo(previous));
    previous = current;
  }
  const mean = steps.reduce((a, b) => a + b, 0) / steps.length;
  return Math.max(...steps.map((s) => Math.abs(s - mean))) / mean;
}
