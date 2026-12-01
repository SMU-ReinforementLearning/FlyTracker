"""Stable-Baselines3 로 조준기나 초파리를 학습하고, 일정 step 마다 평가 에피소드를 runs/ 에 저장한다.

예: python scripts/train.py --algo sac --steps 200000 --eval-every 20000
    python scripts/train.py --algo dqn --steps 200000
    python scripts/train.py --side fly --opponent runs/<조준기 실행 id> --algo sac

--side 는 학습할 쪽이고 기본은 조준기(aimer)다. --opponent 는 고정해 둘 상대다. 조준기 쪽 기본은 rule(규칙 초파리),
초파리 쪽 기본은 baseline(기준선)이다. 실행 폴더나 checkpoint 파일(.zip)을 주면 그 모델을 상대로 쓴다.
DQN 은 조준기 쪽에서만 쓰고 이산 행동 6개로 학습한다. 나머지는 연속 행동이다.
학습 곡선은 runs/<run_id>/tb 의 TensorBoard 기록으로 본다.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import shutil
from pathlib import Path
from typing import Callable

import gymnasium as gym
import torch
from _common import add_env_args, config_from_args, run_episode, summarize
from stable_baselines3.common.callbacks import BaseCallback
from stable_baselines3.common.monitor import Monitor

from flytracker import EpisodeRecorder, RunStore, load_opponent, make_env, make_fly_env
from flytracker.players import RULE_SPECS, SIDES, algo_classes
from flytracker.record import Run
from flytracker.wrappers import CONTROLS, FIRE_PRIORS, FIRES

ALGOS = algo_classes()


class RecordEvalCallback(BaseCallback):
    """학습 시작, eval_every step 마다, 학습 끝에 평가 에피소드를 저장하고 모델을 체크포인트로 남긴다.

    평가 에피소드는 매번 같은 seed 로 시작한다. 시선 연동 자극에서는 정책에 따라 비행 경로가 달라진다.
    """

    def __init__(self, run: Run, make_eval_env: Callable[[], gym.Env], meta: dict, every: int, episodes: int, seed: int):
        super().__init__()
        self.run, self.make_eval_env, self.meta = run, make_eval_env, meta
        self.every, self.episodes, self.seed = every, episodes, seed
        self._last = -1

    def _on_training_start(self) -> None:
        self._record()

    def _on_step(self) -> bool:
        if self.num_timesteps - self._last >= self.every:
            self._record()
        return True

    def _on_training_end(self) -> None:
        if self._last != self.num_timesteps:
            self._record()

    def _record(self) -> None:
        step = self.num_timesteps
        self._last = step
        tag = f"step_{step:07d}"
        env = EpisodeRecorder(self.make_eval_env(), meta={**self.meta, "step": step})
        episodes = [run_episode(env, self.model, seed=self.seed + i) for i in range(self.episodes)]
        for ep in episodes:
            self.run.save_episode(ep, tag)
        caught = sum(e["summary"]["captured"] for e in episodes)
        self.logger.record("eval/capture_rate", caught / len(episodes))
        self.logger.record("eval/mean_return", sum(e["summary"]["return"] for e in episodes) / len(episodes))
        (self.run.dir / "checkpoints").mkdir(parents=True, exist_ok=True)
        self.model.save(self.run.dir / "checkpoints" / tag)
        print(f"[{tag}] {summarize(episodes)}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_env_args(p)
    p.add_argument("--side", choices=SIDES, default="aimer", help="학습할 쪽")
    p.add_argument(
        "--opponent",
        default=None,
        help="고정해 둘 상대. 조준기 쪽 기본 rule, 초파리 쪽 기본 baseline. 실행 폴더나 checkpoint(.zip) 경로도 된다",
    )
    p.add_argument("--algo", choices=sorted(ALGOS), default="sac")
    p.add_argument("--steps", type=int, default=200_000, help="총 학습 step 수")
    p.add_argument("--eval-every", type=int, default=20_000)
    p.add_argument("--eval-episodes", type=int, default=3)
    p.add_argument("--frame-stack", type=int, default=1)
    p.add_argument(
        "--assist",
        type=float,
        default=0.0,
        help="0 보다 크면 조준기 정책의 행동에 기준선의 추적을 더한다. 보이는 동안 환경에 들어가는 행동은 "
        "추적 행동 + 이 값 × 정책 행동이다. 조준기 쪽 연속 행동에서만 쓴다",
    )
    p.add_argument(
        "--control",
        choices=CONTROLS,
        default="rate",
        help="조준기 정책의 돌리는 행동이 뜻하는 것. rate 는 각속도, accel 은 각가속도(행동 0 이면 지금 속도로 계속 돈다). "
        "조준기 쪽 연속 행동에서만 쓴다",
    )
    p.add_argument(
        "--fire",
        choices=FIRES,
        default="policy",
        help="쏠지를 누가 정하나. policy 는 정책, rule 은 기준선의 규칙(정책은 돌리는 두 값만 낸다). 조준기 쪽 연속 행동에서만 쓴다",
    )
    p.add_argument(
        "--aim",
        default=None,
        help="조준을 맡길 조준기 실행 폴더(쏘는 것을 규칙에 맡긴 모델). 주면 조준은 그 모델이 하고 정책은 쏠지만 학습한다. "
        "조준 모델은 새 실행 폴더의 aim/ 에 복사한다",
    )
    p.add_argument(
        "--fire-prior",
        choices=FIRE_PRIORS,
        default="none",
        help="--aim 과 함께 쓴다. rule 이면 정책의 값에 규칙의 판단을 ±0.5 로 더해서, 값이 0 일 때 규칙과 똑같이 쏜다",
    )
    p.add_argument(
        "--init-from",
        default=None,
        help="이어서 학습할 실행 폴더나 모델 파일(.zip). 주면 새 모델을 만들지 않고 그 모델의 network, optimizer, "
        "entropy 계수에서 시작한다. replay buffer 는 비어 있고 step 은 0 부터 센다. 관측과 행동의 모양이 같아야 한다",
    )
    p.add_argument(
        "--init-warmup",
        type=int,
        default=0,
        help="--init-from 과 함께 쓴다. 처음 이 step 동안은 불러온 정책의 행동으로 replay buffer 만 채우고 network 는 "
        "고치지 않는다. 0 이면 알고리즘의 기본대로 무작위 행동 100 step 뒤부터 고친다. off-policy 알고리즘(sac, td3, dqn)에서만 쓴다",
    )
    p.add_argument(
        "--init-critic-steps",
        type=int,
        default=0,
        help="--init-warmup 과 함께 sac 에서 쓴다. warm-up 이 끝난 뒤 이 step 동안은 critic 만 고치고 actor 와 entropy 계수는 "
        "그대로 둔다. 불러온 critic 은 다른 환경이나 다른 할인율의 값을 담고 있어서, 새 값에 맞춰진 뒤에 actor 를 고치게 한다",
    )
    p.add_argument("--gamma", type=float, default=None, help="할인율. 주지 않으면 알고리즘의 기본값(0.99)이나 불러온 모델의 값을 쓴다")
    p.add_argument(
        "--critic-target",
        choices=("min", "mean"),
        default="min",
        help="sac 에서 다음 상태의 값을 두 critic 에서 어떻게 잡나. min 은 작은 쪽(SAC 의 원래 방식), mean 은 두 값의 평균",
    )
    p.add_argument(
        "--critic-min-weight",
        type=float,
        default=None,
        help="sac 에서 다음 상태의 값을 두 critic 의 작은 쪽과 평균 사이에서 잡는다. 값은 0 에서 1 사이이고 작은 쪽에 주는 비중이다 "
        "(1 은 --critic-target min, 0 은 mean 과 같다). --critic-target mean 과 함께 쓰지 않는다",
    )
    p.add_argument(
        "--target-entropy",
        type=float,
        default=None,
        help="sac 의 entropy 목표. 주지 않으면 SB3 의 기본값(-행동 차원 수)이나 불러온 모델의 값을 쓴다. "
        "낮출수록 학습 중 행동에 섞이는 noise 가 작아진다",
    )
    p.add_argument(
        "--actor-lr",
        type=float,
        default=None,
        help="sac 에서 actor 만의 learning rate. 주지 않으면 critic 과 같은 값(SB3 의 기본값 3e-4 나 불러온 모델의 값)을 쓴다. "
        "낮출수록 actor 가 한 step 에 바뀌는 폭이 작아진다",
    )
    p.add_argument(
        "--critic-net",
        default=None,
        help="sac 에서 critic 의 hidden layer 크기. 쉼표로 나눠 적는다(예: 512,512,512). 주지 않으면 SB3 의 기본값(256,256)이나 "
        "불러온 모델의 critic 을 쓴다. --init-from 과 함께 주면 불러온 critic 을 버리고 이 크기의 critic 을 새로 만든다. "
        "actor 와 entropy 계수는 불러온 그대로다",
    )
    p.add_argument(
        "--actor-net",
        default=None,
        help="sac 에서 actor 의 hidden layer 크기. 쉼표로 나눠 적는다. 주지 않으면 SB3 의 기본값(256,256)을 쓴다. "
        "불러온 actor 의 크기는 바꿀 수 없어서 --init-from 과 함께 쓰지 않는다",
    )
    p.add_argument(
        "--n-critics",
        type=int,
        default=None,
        help="sac 에서 critic 의 개수. 주지 않으면 SB3 의 기본값(2)이나 불러온 모델의 critic 을 쓴다. 다음 상태의 값과 actor 가 "
        "보는 값은 모든 critic 중 가장 작은 값이다. --init-from 과 함께 주면 불러온 critic 을 버리고 새로 만든다",
    )
    p.add_argument(
        "--bc-weight",
        type=float,
        default=None,
        help="--init-from 과 함께 sac 에서 쓴다. actor 의 행동이 불러온 actor 의 행동에서 멀어진 만큼 벌점을 준다. "
        "벌점은 이 값에 두 행동 차이의 제곱 평균을 곱한 것이고 actor 의 loss 에 더한다",
    )
    p.add_argument(
        "--cql-weight",
        type=float,
        default=None,
        help="sac 에서 buffer 에 없는 행동의 값을 낮게 잡는다(CQL). 상태마다 무작위 행동 10 개와 actor 의 행동 10 개의 값에 "
        "logsumexp 를 취하고 buffer 에 있는 행동의 값을 뺀 것에 이 값을 곱해 critic 의 loss 에 더한다",
    )
    p.add_argument(
        "--shot-base",
        default=None,
        help="조준과 발사를 맡을 조준기 모델의 실행 폴더. 주면 정책은 쏘는 동안의 조준만 학습한다. 쏘는 동안에는 기준선의 "
        "추적 행동에 정책의 행동을 --shot-scale 만큼 더해 돌리고, 그 밖에는 이 모델의 행동을 그대로 쓴다. "
        "쏘는 것을 규칙에 맡긴 모델이어야 하고, 새 실행 폴더의 shot_base/ 에 복사한다",
    )
    p.add_argument("--shot-scale", type=float, default=0.0, help="--shot-base 와 함께 쓴다. 정책의 행동 1 이 더하는 각속도 행동의 크기")
    p.add_argument(
        "--shot-takeover",
        default=None,
        help="--shot-base 와 함께 쓴다. START,STEPS. 발사한 step 에서 START step 뒤부터 STEPS step 동안은 기준선의 추적을 섞지 않고 "
        "정책의 행동 그대로 돌린다. 예: 3,15 는 빔이 닿고 0.06 초 뒤 초파리가 달아나는 0.3 초다. 이때 --shot-scale 은 0 이어도 된다",
    )
    p.add_argument(
        "--shot-focus",
        action="store_true",
        help="--shot-takeover 와 함께 쓴다. 정책이 혼자 돌리는 step 만 학습 자료로 쓰고, 보상은 그 step 직후의 위치 오차"
        "(빔까지 거리의 log 눈금, 안 보이면 1)만 쓴다. 포획 보상은 쓰지 않는다. 평가는 보통 환경에서 한다",
    )
    p.add_argument("--net", default=None, help="새 모델의 actor 와 critic 의 은닉층 크기. 쉼표로 나눈다 (예: 512,512,512). 주지 않으면 알고리즘의 기본값(SAC 는 256,256). --init-from 과 함께 쓰지 않는다")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--eval-seed", type=int, default=10_000)
    p.add_argument("--device", default="cpu", help="작은 MLP 는 대개 CPU 가 빠르다")
    p.add_argument("--name", default=None, help="실행 이름. 없으면 조준기 쪽은 <algo>, 초파리 쪽은 fly-<algo>")
    p.add_argument("--notes", default="")
    p.add_argument("--runs-dir", default="runs")
    args = p.parse_args()
    if args.side == "fly" and args.algo == "dqn":
        p.error("DQN 은 이산 행동이라 초파리 쪽에서는 쓸 수 없다")

    cfg = config_from_args(args)
    action_mode = "discrete" if args.algo == "dqn" else "continuous"
    if args.assist > 0 and (args.side != "aimer" or action_mode != "continuous"):
        p.error("--assist 는 조준기 쪽 연속 행동에서만 쓴다")
    if (args.control != "rate" or args.fire != "policy") and (args.side != "aimer" or action_mode != "continuous"):
        p.error("--control accel 과 --fire rule 은 조준기 쪽 연속 행동에서만 쓴다")
    if args.aim and (args.side != "aimer" or action_mode != "continuous" or args.assist > 0 or args.control != "rate" or args.fire != "policy"):
        p.error("--aim 은 조준기 쪽 연속 행동에서, --assist, --control, --fire 없이 쓴다")
    if args.shot_base and (args.aim or args.side != "aimer" or action_mode != "continuous" or args.assist > 0
                           or args.control != "rate" or args.fire != "policy"
                           or (args.shot_scale <= 0 and not args.shot_takeover) or args.shot_scale < 0):
        p.error("--shot-base 는 조준기 쪽 연속 행동에서, --aim, --assist, --control, --fire 없이, 0 보다 큰 --shot-scale 이나 --shot-takeover 와 함께 쓴다")
    if (args.shot_scale != 0 or args.shot_takeover) and not args.shot_base:
        p.error("--shot-scale 과 --shot-takeover 는 --shot-base 와 함께 쓴다")
    takeover = None
    if args.shot_takeover:
        try:
            takeover = tuple(int(x) for x in args.shot_takeover.split(","))
            assert len(takeover) == 2 and takeover[0] >= 0 and takeover[1] >= 1
        except (ValueError, AssertionError):
            p.error("--shot-takeover 는 START,STEPS 다 (START 는 0 이상, STEPS 는 1 이상인 정수)")
    if args.shot_focus and (not takeover or args.frame_stack > 1):
        p.error("--shot-focus 는 --shot-takeover 와 함께, --frame-stack 없이 쓴다")
    if args.fire_prior != "none" and not args.aim:
        p.error("--fire-prior 는 --aim 과 함께 쓴다")
    # 학습 환경과 평가 환경이 조준 모델의 상태를 나누지 않게 따로 불러온다
    aims = [load_opponent(args.aim, "aimer", cfg) for _ in range(2)] if args.aim else [None, None]
    shot_bases = [load_opponent(args.shot_base, "aimer", cfg) for _ in range(2)] if args.shot_base else [None, None]
    if args.shot_base and shot_bases[0].fire != "rule":
        p.error("--shot-base 는 쏘는 것을 규칙에 맡긴 조준기 모델이어야 한다")
    if args.aim and aims[0].fire != "rule":
        p.error("--aim 은 쏘는 것을 규칙에 맡긴 조준기 모델이어야 한다")
    other = "fly" if args.side == "aimer" else "aimer"
    spec = args.opponent or RULE_SPECS[other]
    # 학습 환경과 평가 환경이 상대의 상태(frame stack, 기준선의 탐색 상태)를 나누지 않게 따로 불러온다
    train_opponent = load_opponent(spec, other, cfg)
    eval_opponent = load_opponent(spec, other, cfg)

    def build_env(opponent, aim=None, shot_base=None, focus=False) -> gym.Env:
        if args.side == "aimer":
            return make_env(cfg, action_mode, args.frame_stack, fly=opponent.player, assist=args.assist,
                            control=args.control, fire=args.fire, aim=aim.player if aim else None, fire_prior=args.fire_prior,
                            shot_base=shot_base.player if shot_base else None, shot_scale=args.shot_scale,
                            shot_takeover=takeover, shot_focus=focus)
        return make_fly_env(cfg, aimer=opponent.player, frame_stack=args.frame_stack)

    name = args.name or (args.algo if args.side == "aimer" else f"fly-{args.algo}")
    algo_cfg = {
        "name": args.algo,
        "steps": args.steps,
        "seed": args.seed,
        "frameStack": args.frame_stack,
        "assist": args.assist,
        "control": args.control,
        "fire": args.fire,
        "side": args.side,
        "opponent": train_opponent.label,
    }
    if args.aim:
        algo_cfg.update(aim=aims[0].label, firePrior=args.fire_prior)
    if args.shot_base:
        algo_cfg.update(shotBase=shot_bases[0].label, shotScale=args.shot_scale)
        if takeover:
            algo_cfg.update(shotTakeover=list(takeover))
        if args.shot_focus:
            algo_cfg.update(shotFocus=True)
    init_zip = None
    if args.init_from:
        src = Path(args.init_from)
        init_zip = src / "model.zip" if src.is_dir() else src
        if not init_zip.is_file():
            p.error(f"--init-from 에서 모델을 찾지 못했다: {init_zip}")
        # 경로는 적지 않는다. 실행 이름과 모델 파일의 sha256 만 남긴다
        init_name = src.name if src.is_dir() else f"{src.parent.parent.name}/{src.stem}"
        algo_cfg["initFrom"] = {"run": init_name, "modelSha256": hashlib.sha256(init_zip.read_bytes()).hexdigest()}
        if args.init_warmup:
            algo_cfg["initFrom"]["warmupSteps"] = args.init_warmup
        if args.init_critic_steps:
            algo_cfg["initFrom"]["criticOnlySteps"] = args.init_critic_steps
    if args.init_warmup and (not args.init_from or args.algo == "ppo"):
        p.error("--init-warmup 은 --init-from 과 함께, off-policy 알고리즘에서만 쓴다")
    if args.init_critic_steps and (not args.init_warmup or args.algo != "sac"):
        p.error("--init-critic-steps 는 --init-warmup 과 함께, sac 에서만 쓴다")
    if args.gamma is not None:
        algo_cfg["gamma"] = args.gamma
    net = None
    if args.net:
        if args.init_from:
            p.error("--net 은 --init-from 과 함께 쓰지 않는다")
        try:
            net = [int(x) for x in args.net.split(",")]
            assert net and all(n > 0 for n in net)
        except (ValueError, AssertionError):
            p.error("--net 은 쉼표로 나눈 양의 정수다")
        algo_cfg["net"] = net
    if args.critic_target != "min":
        if args.algo != "sac":
            p.error("--critic-target mean 은 sac 에서만 쓴다")
        algo_cfg["criticTarget"] = args.critic_target
    if args.critic_min_weight is not None:
        if args.algo != "sac" or args.critic_target != "min" or not 0.0 <= args.critic_min_weight <= 1.0:
            p.error("--critic-min-weight 는 sac 에서, --critic-target mean 없이, 0 에서 1 사이 값으로 쓴다")
        algo_cfg["criticMinWeight"] = args.critic_min_weight
    if args.target_entropy is not None:
        if args.algo != "sac":
            p.error("--target-entropy 는 sac 에서만 쓴다")
        algo_cfg["targetEntropy"] = args.target_entropy
    if args.actor_lr is not None:
        if args.algo != "sac":
            p.error("--actor-lr 는 sac 에서만 쓴다")
        algo_cfg["actorLr"] = args.actor_lr
    nets = {}
    for key, text in (("criticNet", args.critic_net), ("actorNet", args.actor_net)):
        if text is None:
            continue
        try:
            sizes = [int(x) for x in text.split(",")]
        except ValueError:
            sizes = []
        if args.algo != "sac" or not sizes or min(sizes) < 1:
            p.error("--critic-net 과 --actor-net 은 sac 에서, 쉼표로 나눈 양의 정수로 쓴다")
        nets[key] = sizes
        algo_cfg[key] = sizes
    if "actorNet" in nets and args.init_from:
        p.error("--actor-net 은 --init-from 과 함께 쓰지 않는다")
    if args.n_critics is not None:
        if args.algo != "sac" or args.n_critics < 1:
            p.error("--n-critics 는 sac 에서, 1 이상의 정수로 쓴다")
        algo_cfg["nCritics"] = args.n_critics
    if net and (nets or args.n_critics is not None):
        p.error("--net 은 --critic-net, --actor-net, --n-critics 와 함께 쓰지 않는다")
    if args.bc_weight is not None:
        if args.algo != "sac" or not args.init_from or args.bc_weight < 0:
            p.error("--bc-weight 는 sac 에서, --init-from 과 함께, 0 이상의 값으로 쓴다")
        algo_cfg["bcWeight"] = args.bc_weight
    if args.cql_weight is not None:
        if args.algo != "sac" or args.cql_weight < 0:
            p.error("--cql-weight 는 sac 에서, 0 이상의 값으로 쓴다")
        algo_cfg["cqlWeight"] = args.cql_weight
    run =RunStore(args.runs_dir).create_run(name, args.algo, action_mode, {"env": cfg.to_dict(), "algo": algo_cfg}, notes=args.notes)
    if args.aim:  # 실행 폴더만으로 모델을 다시 쓸 수 있게 조준 모델을 함께 둔다
        src = Path(args.aim)
        (run.dir / "aim").mkdir()
        for f in ("model.zip", "config.json"):
            shutil.copy2(src / f, run.dir / "aim" / f)

    if args.shot_base:  # 실행 폴더만으로 모델을 다시 쓸 수 있게 바탕 모델을 함께 둔다
        src = Path(args.shot_base)
        (run.dir / "shot_base").mkdir()
        for f in ("model.zip", "config.json"):
            shutil.copy2(src / f, run.dir / "shot_base" / f)

    env = Monitor(build_env(train_opponent, aims[0], shot_bases[0], focus=args.shot_focus))
    tb_dir = str(run.dir / "tb") if importlib.util.find_spec("tensorboard") else None
    algo_class = ALGOS[args.algo]
    bc_ref = []  # 불러온 actor 의 복사본. 모델을 불러온 뒤에 채운다. 모델의 속성으로 두면 저장 파일에 들어가므로 여기에 둔다
    if args.bc_weight is not None or args.cql_weight is not None:
        # SB3 의 SAC.train(2.9.2)을 그대로 옮기고 loss 두 곳에만 항을 더했다. 두 값이 모두 0 이면 SAC 와 똑같이 학습한다.
        import numpy as np
        import torch.nn.functional as F
        from stable_baselines3.common.utils import polyak_update

        bc_weight, cql_weight = args.bc_weight or 0.0, args.cql_weight or 0.0

        class ExtraLoss(algo_class):
            def train(self, gradient_steps, batch_size=64):
                self.policy.set_training_mode(True)
                optimizers = [self.actor.optimizer, self.critic.optimizer]
                if self.ent_coef_optimizer is not None:
                    optimizers += [self.ent_coef_optimizer]
                self._update_learning_rate(optimizers)
                ent_coef_losses, ent_coefs, actor_losses, critic_losses, bc_terms, cql_terms = [], [], [], [], [], []
                for gradient_step in range(gradient_steps):
                    data = self.replay_buffer.sample(batch_size, env=self._vec_normalize_env)
                    discounts = data.discounts if data.discounts is not None else self.gamma
                    if self.use_sde:
                        self.actor.reset_noise()
                    actions_pi, log_prob = self.actor.action_log_prob(data.observations)
                    log_prob = log_prob.reshape(-1, 1)
                    ent_coef_loss = None
                    if self.ent_coef_optimizer is not None and self.log_ent_coef is not None:
                        ent_coef = torch.exp(self.log_ent_coef.detach())
                        ent_coef_loss = -(self.log_ent_coef * (log_prob + self.target_entropy).detach()).mean()
                        ent_coef_losses.append(ent_coef_loss.item())
                    else:
                        ent_coef = self.ent_coef_tensor
                    ent_coefs.append(ent_coef.item())
                    if ent_coef_loss is not None and self.ent_coef_optimizer is not None:
                        self.ent_coef_optimizer.zero_grad()
                        ent_coef_loss.backward()
                        self.ent_coef_optimizer.step()
                    with torch.no_grad():
                        next_actions, next_log_prob = self.actor.action_log_prob(data.next_observations)
                        next_q = torch.cat(self.critic_target(data.next_observations, next_actions), dim=1)
                        next_q, _ = torch.min(next_q, dim=1, keepdim=True)
                        next_q = next_q - ent_coef * next_log_prob.reshape(-1, 1)
                        target_q = data.rewards + (1 - data.dones) * discounts * next_q
                    current_q = self.critic(data.observations, data.actions)
                    critic_loss = 0.5 * sum(F.mse_loss(q, target_q) for q in current_q)
                    if cql_weight > 0:
                        # 상태마다 무작위 행동 10 개와 actor 의 행동 10 개. 이 행동들의 값은 내리고 buffer 의 행동의 값은 올린다
                        n, k = data.observations.shape[0], 10
                        obs_rep = data.observations.repeat_interleave(2 * k, dim=0)
                        with torch.no_grad():
                            pi_act, _ = self.actor.action_log_prob(data.observations.repeat_interleave(k, dim=0))
                        rand_act = torch.rand(n, k, data.actions.shape[1], device=data.actions.device) * 2 - 1
                        acts = torch.cat([rand_act, pi_act.reshape(n, k, -1)], dim=1).reshape(n * 2 * k, -1)
                        gap = sum(
                            (torch.logsumexp(q_all.reshape(n, 2 * k), dim=1, keepdim=True) - q).mean()
                            for q_all, q in zip(self.critic(obs_rep, acts), current_q)
                        )
                        cql_terms.append(gap.item())
                        critic_loss = critic_loss + cql_weight * gap
                    critic_losses.append(critic_loss.item())
                    self.critic.optimizer.zero_grad()
                    critic_loss.backward()
                    self.critic.optimizer.step()
                    q_pi = torch.cat(self.critic(data.observations, actions_pi), dim=1)
                    min_q_pi, _ = torch.min(q_pi, dim=1, keepdim=True)
                    actor_loss = (ent_coef * log_prob - min_q_pi).mean()
                    if bc_weight > 0:
                        with torch.no_grad():
                            ref_act = bc_ref[0](data.observations, deterministic=True)
                        # noise 를 뺀 행동끼리 잰다. 뽑은 행동으로 재면 벌점이 noise 까지 줄여 entropy 목표와 맞선다
                        bc = ((self.actor(data.observations, deterministic=True) - ref_act) ** 2).mean()
                        bc_terms.append(bc.item())
                        actor_loss = actor_loss + bc_weight * bc
                    actor_losses.append(actor_loss.item())
                    self.actor.optimizer.zero_grad()
                    actor_loss.backward()
                    self.actor.optimizer.step()
                    if gradient_step % self.target_update_interval == 0:
                        polyak_update(self.critic.parameters(), self.critic_target.parameters(), self.tau)
                        polyak_update(self.batch_norm_stats, self.batch_norm_stats_target, 1.0)
                self._n_updates += gradient_steps
                self.logger.record("train/n_updates", self._n_updates, exclude="tensorboard")
                self.logger.record("train/ent_coef", np.mean(ent_coefs))
                self.logger.record("train/actor_loss", np.mean(actor_losses))
                self.logger.record("train/critic_loss", np.mean(critic_losses))
                if ent_coef_losses:
                    self.logger.record("train/ent_coef_loss", np.mean(ent_coef_losses))
                if bc_terms:
                    self.logger.record("train/bc_distance", np.mean(bc_terms))
                if cql_terms:
                    self.logger.record("train/cql_gap", np.mean(cql_terms))

        algo_class = ExtraLoss
    if args.critic_target == "mean" or args.critic_min_weight is not None:
        # SAC 는 다음 상태의 값을 두 critic 중 작은 쪽으로 잡는다. 환경 버전 7 에서는 이 때문에 포획하는 정책의 값이
        # 실제보다 낮게 내려간다(#103 diagnosis.md). 값을 잡는 동안에만 target critic 을 바꿔 끼운다.
        # min_weight 는 작은 쪽에 주는 비중이다. 0 이면 두 값의 평균(--critic-target mean)이다.
        min_weight = 0.0 if args.critic_target == "mean" else args.critic_min_weight

        class MeanOfCritics(torch.nn.Module):
            def __init__(self, inner):
                super().__init__()
                self.inner = inner

            def forward(self, obs, actions):
                qs = torch.cat(self.inner(obs, actions), dim=1)
                q = qs.mean(dim=1, keepdim=True)
                if min_weight > 0.0:
                    q = min_weight * qs.min(dim=1, keepdim=True).values + (1.0 - min_weight) * q
                return q, q

        class MeanTarget(algo_class):
            def train(self, gradient_steps, batch_size=64):
                real = self.critic_target
                self.critic_target = MeanOfCritics(real)
                try:
                    return super().train(gradient_steps, batch_size)
                finally:
                    self.critic_target = real

        algo_class = MeanTarget
    if args.actor_lr is not None:
        # SB3 는 학습할 때마다 모든 optimizer 의 learning rate 를 같은 값으로 다시 맞춘다. 그 뒤에 actor 것만 바꾼다.
        actor_lr = args.actor_lr

        class ActorLR(algo_class):
            def _update_learning_rate(self, optimizers):
                super()._update_learning_rate(optimizers)
                for group in self.actor.optimizer.param_groups:
                    group["lr"] = actor_lr

        algo_class = ActorLR
    if init_zip:  # 관측이나 행동의 모양이 다르면 load 가 ValueError 를 낸다
        if args.init_warmup:
            # SB3 는 learning_starts 전에는 무작위 행동을 쓰고 network 를 고치지 않는다. 고치지 않는 것은 그대로 두고,
            # 행동만 불러온 정책에서 뽑게 한다. 빈 buffer 로 바로 고치기 시작하면 불러온 정책이 곧 망가진다(#103).
            # 저장한 모델 파일에는 class 가 들어가지 않으므로 원래 class 로 다시 불러올 수 있다.
            critic_only_until = args.init_warmup + args.init_critic_steps

            class NoStep(torch.optim.SGD):
                """고치지 않는 optimizer. critic 만 고치는 동안 actor 와 entropy 계수의 optimizer 자리에 둔다."""

                def step(self, closure=None):
                    return None

            class WarmStart(algo_class):
                def _sample_action(self, learning_starts, action_noise=None, n_envs=1):
                    return super()._sample_action(0, action_noise, n_envs)

                def train(self, gradient_steps, batch_size=64):
                    if self.num_timesteps > critic_only_until:
                        return super().train(gradient_steps, batch_size)
                    # 저장할 때는 늘 원래 optimizer 가 들어 있도록, 고치는 동안에만 바꿔 끼운다
                    real = self.actor.optimizer, self.ent_coef_optimizer
                    self.actor.optimizer = NoStep(self.actor.parameters(), lr=1.0)
                    if real[1] is not None:
                        self.ent_coef_optimizer = NoStep([self.log_ent_coef], lr=1.0)
                    try:
                        return super().train(gradient_steps, batch_size)
                    finally:
                        self.actor.optimizer, self.ent_coef_optimizer = real

            algo_class = WarmStart
        model = algo_class.load(init_zip, env=env, device=args.device, tensorboard_log=tb_dir, verbose=0)
        model.set_random_seed(args.seed)
        if args.init_warmup:
            model.learning_starts = args.init_warmup
        if args.gamma is not None:
            model.gamma = args.gamma
        if args.target_entropy is not None:
            model.target_entropy = args.target_entropy
        if args.bc_weight is not None:
            import copy

            bc_ref.append(copy.deepcopy(model.actor).requires_grad_(False))
            bc_ref[0].set_training_mode(False)
        if "criticNet" in nets or args.n_critics is not None:
            # 불러온 critic 을 버리고 새 크기나 새 개수로 만든다. SB3 가 policy 를 처음 만들 때 하는 일과 같다.
            # policy_kwargs 를 함께 고쳐야 저장한 모델을 다시 불러올 때 같은 모양으로 만들어진다.
            pol = model.policy
            qf = nets.get("criticNet", list(pol.critic_kwargs["net_arch"]))
            arch = {"pi": list(pol.actor.net_arch), "qf": qf}
            pol.net_arch = arch
            pol.critic_kwargs["net_arch"] = qf
            model.policy_kwargs = {**model.policy_kwargs, "net_arch": arch}
            if args.n_critics is not None:
                pol.critic_kwargs["n_critics"] = args.n_critics
                model.policy_kwargs["n_critics"] = args.n_critics
            pol.critic = pol.make_critic(features_extractor=None)
            pol.critic_target = pol.make_critic(features_extractor=None)
            pol.critic_target.load_state_dict(pol.critic.state_dict())
            pol.critic.optimizer = pol.optimizer_class(pol.critic.parameters(), lr=model.lr_schedule(1), **pol.optimizer_kwargs)
            pol.critic_target.set_training_mode(False)
            model.critic, model.critic_target = pol.critic, pol.critic_target
    else:
        kwargs = {} if args.gamma is None else {"gamma": args.gamma}
        if net:
            kwargs["policy_kwargs"] = {"net_arch": net}
        if args.target_entropy is not None:
            kwargs["target_entropy"] = args.target_entropy
        if nets or args.n_critics is not None:
            kwargs["policy_kwargs"] = {"net_arch": {"pi": nets.get("actorNet", [256, 256]), "qf": nets.get("criticNet", [256, 256])}}
            if args.n_critics is not None:
                kwargs["policy_kwargs"]["n_critics"] = args.n_critics
        model = algo_class("MlpPolicy", env, seed=args.seed, device=args.device, tensorboard_log=tb_dir, verbose=0, **kwargs)
    meta = {"policy": args.algo, "side": args.side, "opponent": train_opponent.label}
    callback = RecordEvalCallback(
        run, lambda: build_env(eval_opponent, aims[1], shot_bases[1]), meta, args.eval_every, args.eval_episodes, args.eval_seed
    )
    model.learn(total_timesteps=args.steps, callback=callback, tb_log_name=args.algo)
    model.save(run.dir / "model")
    print(f"저장 위치: {run.dir}")


if __name__ == "__main__":
    main()
