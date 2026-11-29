"""카메라가 MDP 03의 식대로 도는지, 각속도와 pitch의 한계를 지키는지 검사한다."""

import math

import numpy as np
from flytracker_mdp import Aimer, AimerLimits

DT = 0.01


def test_two_slices_match_mdp03_formula():
    """각속도가 한계에 닿지 않으면, 두 조각을 돈 값이 03의 한 간격 식 w' = w + aΔ, s' = s + wΔ + aΔ²/2와 같다."""
    lim = AimerLimits()
    aimer = Aimer(lim)
    aimer.reset([0.0, 0.1, 0.0], yaw=0.3, pitch=0.1)
    aimer.w_yaw, aimer.w_pitch = 0.5, -0.2
    action = np.array([0.3, -0.4])
    a = action * math.radians(lim.max_accel_deg)
    delta = 2 * DT
    for _ in range(2):
        aimer.step(action, DT)
    assert math.isclose(aimer.w_yaw, 0.5 + a[0] * delta, abs_tol=1e-12)
    assert math.isclose(aimer.yaw, 0.3 + 0.5 * delta + 0.5 * a[0] * delta**2, abs_tol=1e-12)
    assert math.isclose(aimer.w_pitch, -0.2 + a[1] * delta, abs_tol=1e-12)
    assert math.isclose(aimer.pitch, 0.1 - 0.2 * delta + 0.5 * a[1] * delta**2, abs_tol=1e-12)


def test_rate_stops_at_limit():
    lim = AimerLimits()
    aimer = Aimer(lim)
    aimer.reset([0.0, 0.1, 0.0], yaw=0.0, pitch=0.0)
    for _ in range(100):  # 1초 동안 최대 각가속도
        aimer.step([1.0, 1.0], DT)
    assert math.isclose(aimer.w_yaw, math.radians(lim.max_yaw_rate_deg))
    assert aimer.w_pitch <= math.radians(lim.max_pitch_rate_deg) + 1e-12


def test_pitch_stays_at_limit_with_zero_outward_rate():
    lim = AimerLimits()
    aimer = Aimer(lim)
    aimer.reset([0.0, 0.1, 0.0], yaw=0.0, pitch=math.radians(88.0))
    for _ in range(50):
        aimer.step([0.0, 1.0], DT)
    assert math.isclose(aimer.pitch, math.radians(lim.max_pitch_deg))
    assert aimer.w_pitch == 0.0
    for _ in range(5):  # 안쪽으로 밀면 다시 내려온다
        aimer.step([0.0, -1.0], DT)
    assert aimer.pitch < math.radians(lim.max_pitch_deg)


def test_reset_clips_pitch_and_zeroes_rates():
    aimer = Aimer(AimerLimits())
    aimer.w_yaw = aimer.w_pitch = 1.0
    aimer.reset([0.0, 0.1, 0.0], yaw=0.0, pitch=math.radians(90.0))
    assert math.isclose(aimer.pitch, math.radians(89.0))
    assert aimer.w_yaw == 0.0 and aimer.w_pitch == 0.0
