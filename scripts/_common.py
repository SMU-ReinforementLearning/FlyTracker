"""스크립트들이 같이 쓰는 명령줄 옵션과 에피소드 실행 함수."""

from __future__ import annotations

import argparse
import sys
from dataclasses import fields, replace

from flytracker import EnvConfig, EpisodeRecorder
from flytracker.env import RewardWeights
from flytracker.fly import FlyParams
from flytracker.camera import CameraIntrinsics
from flytracker.neural_fly import NeuralConfig
from flytracker.flight_profiles import PROFILE_ID, ORIGINAL_PROFILE_ID
from flytracker.stimulus import StimulusConfig

# Windows 콘솔이 cp949 여도 한국어 출력이 깨지지 않게 한다. argparse 오류는 stderr 로 나간다
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")


def add_env_args(p: argparse.ArgumentParser) -> None:
    g = p.add_argument_group("환경")
    g.add_argument("--fly-model", choices=("rule", "neural"), default="rule")
    g.add_argument("--neural-source", default=None, help="선택적 외부 flysim 경로. 지정한 Python 코드를 실행합니다. 없으면 환경 변수 또는 패키지 동봉 자료를 사용합니다.")
    g.add_argument("--neural-profile", choices=(PROFILE_ID, ORIGINAL_PROFILE_ID), default=PROFILE_ID, help="신경 비행 계수. 기본은 실험용 공개 실측 보정 후보이며 original은 이전 계수입니다.")
    g.add_argument("--neural-data", default=None, help="neurons.csv와 edges.csv가 있는 로컬 폴더")
    g.add_argument("--no-stimulus", action="store_true", help="신경 비행의 가상 자극 끄기")
    for name in ("align_deg", "charge_ms", "discharge_ms", "pulse_ms", "cooldown_ms", "max_events",
                 "min_radius_m", "max_radius_m", "contrast"):
        default = getattr(StimulusConfig(), name)
        g.add_argument("--stimulus-" + name.replace("_", "-"), type=type(default), default=default)
    g.add_argument(
        "--turret-pos",
        type=float,
        nargs=3,
        metavar=("X", "Y", "Z"),
        default=EnvConfig.turret_pos,
        help="조준기 자리 (m). 기본은 바닥 정가운데, 회전축 높이 0.1",
    )
    g.add_argument("--fov", type=float, default=CameraIntrinsics.fov_v_deg, help="세로 시야각 (도)")
    g.add_argument(
        "--capture-range",
        type=float,
        default=None,
        help="포획 거리 (m). 없으면 거리 조건 없음",
    )
    g.add_argument("--max-seconds", type=float, default=EnvConfig.max_seconds)
    g.add_argument("--no-beam-reaction", action="store_true",
                   help="규칙 초파리가 쏘는 빔에 놀라지 않게 한다 (환경 버전 6 의 초파리). 기본은 놀란다")
    g.add_argument(
        "--reward",
        nargs="+",
        default=[],
        metavar="항목=값",
        help="조준기 보상 가중치를 바꾼다. 예: --reward beam=0 angle=0.05 (환경 버전 4 까지의 보상). "
        f"항목: {', '.join(f.name for f in fields(RewardWeights))}",
    )
    g.add_argument("--start-facing-fly", action="store_true", help="시작할 때 파리를 바라보게 한다. 없으면 방 가운데를 본다")


def reward_from_args(items: list[str]) -> RewardWeights:
    names = {f.name for f in fields(RewardWeights)}
    values = {}
    for item in items:
        key, sep, value = item.partition("=")
        if not sep or key not in names:
            raise SystemExit(f"--reward {item}: 항목=값 꼴이어야 하고, 항목은 {', '.join(sorted(names))} 가운데 하나다")
        values[key] = float(value)
    return replace(RewardWeights(), **values)


def config_from_args(args: argparse.Namespace) -> EnvConfig:
    return replace(
        EnvConfig(),
        reward=reward_from_args(args.reward),
        turret_pos=tuple(args.turret_pos),
        capture_range=args.capture_range,
        camera=CameraIntrinsics(fov_v_deg=args.fov),
        max_seconds=args.max_seconds,
        fly=replace(FlyParams(), evade_laser=not getattr(args, "no_beam_reaction", False)),
        start_facing_fly=args.start_facing_fly,
        fly_model=args.fly_model,
        neural=NeuralConfig(source_root=args.neural_source, data_dir=args.neural_data, profile_id=getattr(args,"neural_profile",PROFILE_ID)),
        stimulus=StimulusConfig(enabled=not args.no_stimulus, **{
            name: getattr(args, "stimulus_" + name) for name in (
                "align_deg", "charge_ms", "discharge_ms", "pulse_ms", "cooldown_ms", "max_events",
                "min_radius_m", "max_radius_m", "contrast")}),
    )


def run_episode(env: EpisodeRecorder, policy, seed: int) -> dict:
    """policy 는 predict(obs, deterministic=True) 를 가진 객체 (SB3 모델 또는 RuleAimer)."""
    if hasattr(policy, "reset"):  # RuleAimer 는 탐색 상태를 에피소드마다 지운다
        policy.reset()
    obs, _ = env.reset(seed=seed)
    done = False
    while not done:
        action, _ = policy.predict(obs, deterministic=True)
        obs, _, terminated, truncated, _ = env.step(action)
        done = terminated or truncated
    return env.last_episode


def summarize(episodes: list[dict]) -> str:
    n = len(episodes)
    caught = [e for e in episodes if e["summary"]["captured"]]
    mean_ret = sum(e["summary"]["return"] for e in episodes) / n
    mean_vis = sum(e["summary"]["visibleRatio"] for e in episodes) / n
    text = f"포획 {len(caught)}/{n}, 평균 보상 {mean_ret:.2f}, 보인 비율 {mean_vis:.0%}"
    if caught:
        text += f", 포획까지 평균 {sum(e['summary']['duration'] for e in caught) / len(caught):.2f}초"
    return text
