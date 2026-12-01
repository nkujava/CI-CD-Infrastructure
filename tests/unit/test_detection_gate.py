"""Unit checks for the mock-perception detection rules in wauto_sim_geo.

`detection_gate` decides whether the ego vehicle "sees" an object and where it
is in the vehicle frame (x forward, y left). These cases use a vehicle at the
origin facing north (yaw +90 deg in east/north/up axes), like the fixtures.
Needs: `wauto_sim_geo` importable (see tests/README.md). No ROS or Chrono.
Pass: every case returns the expected detected/not-detected result and position.
"""

import math

import pytest

geo = pytest.importorskip("wauto_sim_geo", reason="wauto_sim_geo is not on PYTHONPATH")

NORTH = math.pi / 2


def gate(obj_x, obj_y, **kwargs):
    kwargs.setdefault("trigger_radius_m", 50.0)
    return geo.detection_gate(0.0, 0.0, NORTH, obj_x, obj_y, **kwargs)


def test_object_straight_ahead_is_detected_in_vehicle_frame():
    detected, fwd, left, rng = gate(0.0, 20.0)
    assert detected
    assert fwd == pytest.approx(20.0)
    assert left == pytest.approx(0.0, abs=1e-9)
    assert rng == pytest.approx(20.0)


def test_object_to_the_west_appears_on_the_left():
    # Facing north, west is to the left: ahead 10 m, 5 m left.
    detected, fwd, left, _ = gate(-5.0, 10.0)
    assert detected
    assert fwd == pytest.approx(10.0)
    assert left == pytest.approx(5.0)


def test_object_behind_is_not_detected():
    detected, fwd, _, _ = gate(0.0, -20.0)
    assert not detected
    assert fwd == pytest.approx(-20.0)


def test_object_beyond_trigger_radius_is_not_detected():
    assert not gate(0.0, 60.0)[0]
    assert gate(0.0, 49.0)[0]


def test_object_closer_than_minimum_radius_is_not_detected():
    assert not gate(0.0, 3.0, min_trigger_radius_m=5.0)[0]
    assert gate(0.0, 6.0, min_trigger_radius_m=5.0)[0]


def test_global_field_of_view_limits_detection():
    # 45 deg off the nose: outside a 60 deg cone, inside a 120 deg cone.
    assert not gate(10.0, 10.0, global_fov_deg=60.0)[0]
    assert gate(10.0, 10.0, global_fov_deg=120.0)[0]


def test_one_sided_object_is_seen_only_when_facing_the_vehicle():
    # A sign that faces south is readable by a north-bound vehicle; one that faces
    # north is not. facing_deg is the compass direction the object faces.
    assert gate(0.0, 20.0, facing_deg=180.0, facing_fov_deg=90.0)[0]
    assert not gate(0.0, 20.0, facing_deg=0.0, facing_fov_deg=90.0)[0]
    # No facing direction means the object is visible from every side.
    assert gate(0.0, 20.0, facing_deg=None)[0]


def test_heading_rotation_is_consistent():
    # The same relative geometry, rotated to an east-facing vehicle.
    detected, fwd, left, _ = geo.detection_gate(0.0, 0.0, 0.0, 20.0, 0.0,
                                                trigger_radius_m=50.0)
    assert detected
    assert fwd == pytest.approx(20.0)
    assert left == pytest.approx(0.0, abs=1e-9)
