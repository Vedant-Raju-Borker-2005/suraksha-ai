"""Unit tests for the Kalman + IoU two-stage ByteTrack-style tracker."""

from backend.app.ai.detector import Detection
from backend.app.ai.tracker import KalmanByteTracker


def test_persistent_track_ids_across_frames():
    tracker = KalmanByteTracker()
    for step in range(8):
        dx = step * 14.0
        dets = [
            Detection(bbox=(100 + dx, 200, 170 + dx, 260), confidence=0.88, class_id=3, label="motorcycle"),
            Detection(bbox=(420, 340 - step * 5.0, 452, 410 - step * 5.0), confidence=0.82, class_id=0, label="person"),
        ]
        tracks = tracker.update(dets, dt=1.0 / 15.0)
        assert len(tracks) == 2

    ids = sorted(t.track_id for t in tracks)
    assert ids == [1, 2]
    moto_track = [t for t in tracks if t.label == "motorcycle"][0]
    assert moto_track.kf.velocity[0] > 50.0
    assert len(moto_track.history) == 8


def test_low_confidence_second_stage_recovers_existing_track():
    tracker = KalmanByteTracker(high_thresh=0.45, low_thresh=0.20)
    # Frame 1: high confidence establishes track
    t1 = tracker.update(
        [Detection(bbox=(100, 100, 160, 160), confidence=0.85, class_id=3, label="motorcycle")],
        dt=0.1,
    )
    assert len(t1) == 1
    tid = t1[0].track_id

    # Frame 2: confidence dips to 0.28 -> second stage should still match and preserve ID
    t2 = tracker.update(
        [Detection(bbox=(112, 100, 172, 160), confidence=0.28, class_id=3, label="motorcycle")],
        dt=0.1,
    )
    assert len(t2) == 1
    assert t2[0].track_id == tid

