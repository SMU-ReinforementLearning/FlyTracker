"""Soft Actor-Critic으로, 카메라가 초파리를 화면 안에 붙잡도록 학습한다.

구조는 Downloads/DQN_Cartpole.py의 여섯 절을 같은 차례로 따르고, 알고리즘은 MDP 04의 SAC다.
    1. 신경망: Actor 하나와 Critic 둘
    2. ReplayBuffer: 겪은 일의 모음
    3. SACAgent: action 뽑기와 update
    4. evaluate_agent: 탐색 없이 평가 판을 돌려 runs/에 저장한다. viewer가 이 파일을 재생한다
    5. train_sac: 학습 루프
    6. main

실행은 저장소 맨 위에서 한다.
    uv run --project Project python Project/rl/train.py

나눠서 이어 학습할 수 있다. 평가할 때마다 학습 상태 전부(신경망, α, optimizer, 겪은 일의 모음,
지금까지의 step 수)를 run 폴더의 state.pt에 저장한다. 이어 하려면 RESUME_FROM에 그 run 폴더를 적고,
MAX_STEPS를 늘려 다시 실행한다. 평가 판은 같은 run 폴더에 이어서 쌓인다.
"""

import json
import math
import random
from collections import deque
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.optim as optim

from flytracker_mdp import EnvConfig, EpisodeRecorder, FlyTrackerEnv, Run, RunStore

# =========================
# 바꿀 값은 여기에만 둔다
# =========================
REWARD_SIGMA = 0.05  # m. reward의 눈금 σ
REWARD_SCALE = 50.0  # reward에 곱하는 상수 c
GAMMA = 0.99  # discount γ
BATCH_SIZE = 256
BUFFER_SIZE = 100_000
HIDDEN = 256  # 신경망 한 층의 칸 수
LEARNING_RATE = 3e-4
TAU = 0.005  # 사본이 critic 쪽으로 옮겨 가는 비율
TARGET_ENTROPY = -2.0  # 기준 entropy. action 성분의 개수의 음수
MAX_STEPS = 100_000  # 학습 step의 상한. 이어 할 때는 처음부터 센 총 step 수다
MAX_EPISODES = 100_000  # 판 수의 상한. 보통은 MAX_STEPS에서 먼저 멈춘다
RESUME_FROM = None  # 이어 할 run 폴더. 예: "runs/2026-11-29_130000_sac". None이면 새로 시작한다
EVAL_EVERY = 20  # 몇 판마다 평가할지
EVAL_SEEDS = [10_000, 10_001, 10_002]
SEED = 0
ROOT = Path(__file__).resolve().parents[2]  # 저장소 맨 위
RUNS_DIR = ROOT / "runs"  # 원래 viewer가 읽는 runs 폴더


# =========================
# 1. 신경망
# =========================
class Actor(nn.Module):
    """state를 받아 정규분포의 평균과 표준편차를 내고, 뽑은 값을 tanh로 −1~1에 누른다."""

    def __init__(self, state_dim, action_dim):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Linear(state_dim, HIDDEN),
            nn.ReLU(),
            nn.Linear(HIDDEN, HIDDEN),
            nn.ReLU(),
        )
        self.mean = nn.Linear(HIDDEN, action_dim)
        self.log_std = nn.Linear(HIDDEN, action_dim)

    def forward(self, state):
        h = self.layers(state)
        mean = self.mean(h)
        log_std = torch.clamp(self.log_std(h), -20.0, 2.0)
        return mean, log_std

    def sample(self, state):
        """action과 그 log 밀도를 낸다. 잡음을 뽑아 함수에 넣으므로 기울기가 actor까지 흐른다 (04의 5절)."""
        mean, log_std = self.forward(state)
        std = torch.exp(log_std)
        noise = torch.randn_like(mean)
        action = torch.tanh(mean + std * noise)
        # 정규분포의 log 밀도에서, tanh로 누르며 바뀐 밀도의 몫을 뺀다
        log_prob = (-0.5 * noise**2 - log_std - 0.5 * math.log(2 * math.pi)).sum(dim=1)
        log_prob = log_prob - torch.log(1 - action**2 + 1e-6).sum(dim=1)
        return action, log_prob


class Critic(nn.Module):
    """state와 action을 받아 action-value q 하나를 낸다."""

    def __init__(self, state_dim, action_dim):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Linear(state_dim + action_dim, HIDDEN),
            nn.ReLU(),
            nn.Linear(HIDDEN, HIDDEN),
            nn.ReLU(),
            nn.Linear(HIDDEN, 1),
        )

    def forward(self, state, action):
        return self.layers(torch.cat([state, action], dim=1)).squeeze(1)


# =========================
# 2. Replay Buffer
# =========================
class ReplayBuffer:
    def __init__(self, capacity):
        self.buffer = deque(maxlen=capacity)

    def push(self, state, action, reward, next_state, end):
        self.buffer.append((state, action, reward, next_state, end))

    def sample(self, batch_size):
        batch = random.sample(self.buffer, batch_size)
        states, actions, rewards, next_states, ends = map(np.array, zip(*batch))
        return (
            torch.FloatTensor(states),
            torch.FloatTensor(actions),
            torch.FloatTensor(rewards),
            torch.FloatTensor(next_states),
            torch.FloatTensor(ends),
        )

    def __len__(self):
        return len(self.buffer)

    def state_dict(self):
        """저장할 수 있게 항목마다 한 배열로 모은다. 비어 있으면 None이다."""
        if len(self.buffer) == 0:
            return None
        states, actions, rewards, next_states, ends = map(np.array, zip(*self.buffer))
        return {
            "states": torch.FloatTensor(states),
            "actions": torch.FloatTensor(actions),
            "rewards": torch.FloatTensor(rewards),
            "next_states": torch.FloatTensor(next_states),
            "ends": torch.FloatTensor(ends),
        }

    def load_state_dict(self, saved):
        self.buffer.clear()
        if saved is None:
            return
        for i in range(len(saved["rewards"])):
            self.buffer.append(
                (
                    saved["states"][i].numpy(),
                    saved["actions"][i].numpy(),
                    float(saved["rewards"][i]),
                    saved["next_states"][i].numpy(),
                    float(saved["ends"][i]),
                )
            )


# =========================
# 3. SAC Agent
# =========================
def soft_update(copy, net):
    """사본을 critic 쪽으로 TAU만큼 옮긴다."""
    for c, p in zip(copy.parameters(), net.parameters()):
        c.data.copy_(TAU * p.data + (1 - TAU) * c.data)


class SACAgent:
    def __init__(self, state_dim, action_dim):
        self.actor = Actor(state_dim, action_dim)
        self.critic1 = Critic(state_dim, action_dim)
        self.critic2 = Critic(state_dim, action_dim)
        self.copy1 = Critic(state_dim, action_dim)  # 표본값을 만드는 사본 (04의 6절)
        self.copy2 = Critic(state_dim, action_dim)
        self.copy1.load_state_dict(self.critic1.state_dict())
        self.copy2.load_state_dict(self.critic2.state_dict())
        self.log_alpha = torch.zeros(1, requires_grad=True)  # α = e^log_alpha. entropy의 무게
        self.actor_opt = optim.Adam(self.actor.parameters(), lr=LEARNING_RATE)
        self.critic_opt = optim.Adam(list(self.critic1.parameters()) + list(self.critic2.parameters()), lr=LEARNING_RATE)
        self.alpha_opt = optim.Adam([self.log_alpha], lr=LEARNING_RATE)

    def select_action(self, state):
        """학습할 때. actor의 분포에서 action을 뽑는다. 이 뽑기가 탐색이다."""
        with torch.no_grad():
            action, _ = self.actor.sample(torch.FloatTensor(state).unsqueeze(0))
        return action[0].numpy()

    def act_greedy(self, state):
        """평가할 때. 분포의 평균을 tanh로 누른 action을 쓴다. 탐색이 없다."""
        with torch.no_grad():
            mean, _ = self.actor(torch.FloatTensor(state).unsqueeze(0))
        return torch.tanh(mean)[0].numpy()

    def update(self, buffer, batch_size):
        """04 Definition 3의 둘째부터 다섯째 일. critic, actor, α, 사본의 차례로 고친다."""
        if len(buffer) < batch_size:
            return
        s, a, r, s2, end = buffer.sample(batch_size)
        alpha = torch.exp(self.log_alpha).detach()

        # 2. 두 사본 가운데 작은 값으로 표본값을 만들고, 두 critic을 그쪽으로 고친다
        with torch.no_grad():
            a2, logp2 = self.actor.sample(s2)
            q2 = torch.min(self.copy1(s2, a2), self.copy2(s2, a2))
            target = r + GAMMA * (1 - end) * (q2 - alpha * logp2)
        critic_loss = nn.functional.mse_loss(self.critic1(s, a), target) + nn.functional.mse_loss(self.critic2(s, a), target)
        self.critic_opt.zero_grad()
        critic_loss.backward()
        self.critic_opt.step()

        # 3. 두 critic 가운데 작은 값을 q로 두고, 분포의 값을 키우도록 actor를 고친다
        a_new, logp = self.actor.sample(s)
        q_new = torch.min(self.critic1(s, a_new), self.critic2(s, a_new))
        actor_loss = (alpha * logp - q_new).mean()
        self.actor_opt.zero_grad()
        actor_loss.backward()
        self.actor_opt.step()

        # 4. 지금 policy의 entropy를 기준 entropy와 견주어 α를 고친다
        alpha_loss = -(self.log_alpha * (logp.detach() + TARGET_ENTROPY)).mean()
        self.alpha_opt.zero_grad()
        alpha_loss.backward()
        self.alpha_opt.step()

        # 5. 두 사본을 각자의 critic 쪽으로 조금 옮긴다
        soft_update(self.copy1, self.critic1)
        soft_update(self.copy2, self.critic2)


# =========================
# 4. Evaluation Function
# =========================
def evaluate_agent(agent, config, run, total_steps):
    """탐색 없이 EVAL_SEEDS의 판을 돌려 runs/에 저장하고, 평균 return과 평균 시간을 돌려준다."""
    tag = f"step_{total_steps:07d}"  # viewer가 학습 step으로 읽는 이름
    env = EpisodeRecorder(FlyTrackerEnv(config), meta={"policy": "sac", "step": total_steps})
    returns, durations = [], []
    for seed in EVAL_SEEDS:
        state, _ = env.reset(seed=seed)
        terminated, truncated = False, False
        while not (terminated or truncated):
            action = agent.act_greedy(state)
            state, reward, terminated, truncated, _ = env.step(action)
        episode = env.last_episode
        run.save_episode(episode, tag)
        returns.append(episode["summary"]["return"])
        durations.append(episode["summary"]["duration"])
    checkpoints = run.dir / "checkpoints"
    checkpoints.mkdir(parents=True, exist_ok=True)
    torch.save(agent.actor.state_dict(), checkpoints / f"{tag}.pt")
    return float(np.mean(returns)), float(np.mean(durations))


# =========================
# 5. Training Loop
# =========================
def save_state(agent, buffer, run, total_steps, episode):
    """이어 학습에 필요한 것을 모두 run 폴더의 state.pt에 저장한다. episode는 다음에 돌 판의 번호다."""
    torch.save(
        {
            "actor": agent.actor.state_dict(),
            "critic1": agent.critic1.state_dict(),
            "critic2": agent.critic2.state_dict(),
            "copy1": agent.copy1.state_dict(),
            "copy2": agent.copy2.state_dict(),
            "log_alpha": agent.log_alpha.detach().clone(),
            "actor_opt": agent.actor_opt.state_dict(),
            "critic_opt": agent.critic_opt.state_dict(),
            "alpha_opt": agent.alpha_opt.state_dict(),
            "buffer": buffer.state_dict(),
            "total_steps": total_steps,
            "episode": episode,
        },
        run.dir / "state.pt",
    )


def load_state(agent, buffer, run):
    """state.pt를 읽어 agent와 buffer에 넣고, 지금까지의 step 수와 다음 판의 번호를 돌려준다."""
    saved = torch.load(run.dir / "state.pt")
    agent.actor.load_state_dict(saved["actor"])
    agent.critic1.load_state_dict(saved["critic1"])
    agent.critic2.load_state_dict(saved["critic2"])
    agent.copy1.load_state_dict(saved["copy1"])
    agent.copy2.load_state_dict(saved["copy2"])
    agent.log_alpha.data.copy_(saved["log_alpha"])
    agent.actor_opt.load_state_dict(saved["actor_opt"])
    agent.critic_opt.load_state_dict(saved["critic_opt"])
    agent.alpha_opt.load_state_dict(saved["alpha_opt"])
    buffer.load_state_dict(saved["buffer"])
    return saved["total_steps"], saved["episode"]


def open_run(config, settings, runs_dir):
    """새 run 폴더를 만들거나, RESUME_FROM의 run 폴더를 연다."""
    if RESUME_FROM is None:
        return RunStore(runs_dir).create_run("sac", "sac", "continuous", {"env": config.to_dict(), "algo": settings})
    folder = Path(RESUME_FROM)
    if not folder.is_absolute():
        folder = ROOT / folder
    run = Run(RunStore(folder.parent), folder.name)
    saved = json.loads((run.dir / "config.json").read_text(encoding="utf-8"))
    # 설정이 다르면 앞뒤가 다른 학습이 한 run에 섞인다. MAX_STEPS처럼 길이만 정하는 값은 바꿔도 된다
    if saved["env"] != json.loads(json.dumps(config.to_dict())):
        raise ValueError("RESUME_FROM의 환경 설정이 지금 설정과 다르다")
    for key in ("gamma", "batchSize", "bufferSize", "hidden", "learningRate", "tau", "targetEntropy"):
        if saved["algo"][key] != settings[key]:
            raise ValueError(f"RESUME_FROM의 {key}가 지금 설정과 다르다")
    return run


def train_sac(runs_dir=RUNS_DIR):
    config = EnvConfig(reward_sigma=REWARD_SIGMA, reward_scale=REWARD_SCALE)
    env = FlyTrackerEnv(config)
    state_dim = env.observation_space.shape[0]
    action_dim = env.action_space.shape[0]
    settings = {
        "name": "sac",
        "gamma": GAMMA,
        "batchSize": BATCH_SIZE,
        "bufferSize": BUFFER_SIZE,
        "hidden": HIDDEN,
        "learningRate": LEARNING_RATE,
        "tau": TAU,
        "targetEntropy": TARGET_ENTROPY,
        "seed": SEED,
    }
    run = open_run(config, settings, runs_dir)
    print(f"저장 위치: {run.dir}")

    agent = SACAgent(state_dim, action_dim)
    buffer = ReplayBuffer(BUFFER_SIZE)
    total_steps, episode = 0, 0
    if RESUME_FROM is not None:
        total_steps, episode = load_state(agent, buffer, run)
        print(f"이어 학습: {total_steps} step, 판 {episode}부터")
        if total_steps >= MAX_STEPS:
            print("이미 MAX_STEPS에 닿았다. 이어 하려면 MAX_STEPS를 늘린다")
            return agent
    # 이어 할 때도 난수가 정해지도록, 시작하는 판의 번호를 seed에 더한다
    random.seed(SEED + episode)
    np.random.seed(SEED + episode)
    torch.manual_seed(SEED + episode)
    state, _ = env.reset(seed=SEED + episode)
    first = True  # 이어 할 때 첫 판의 평가는 저장하기 전에 이미 했다

    while total_steps < MAX_STEPS and episode < MAX_EPISODES:
        if episode % EVAL_EVERY == 0 and not (first and RESUME_FROM is not None):
            mean_return, mean_duration = evaluate_agent(agent, config, run, total_steps)
            print(f"[판 {episode:4d}, {total_steps:7d} step] 평균 return {mean_return:.4f}, 붙잡은 시간 {mean_duration:.2f}초")
            save_state(agent, buffer, run, total_steps, episode)

        if not first:
            state, _ = env.reset()
        first = False
        terminated, truncated = False, False
        while not (terminated or truncated):
            action = agent.select_action(state)
            next_state, reward, terminated, truncated, _ = env.step(action)
            # 10초에 끊긴 판은 끝이 아니다. 03의 MDP에서 끝은 화면 밖(s_end)뿐이라 terminated만 넣는다
            buffer.push(state, action, reward, next_state, float(terminated))
            agent.update(buffer, BATCH_SIZE)
            state = next_state
            total_steps += 1
        episode += 1

    mean_return, mean_duration = evaluate_agent(agent, config, run, total_steps)
    print(f"[끝, {total_steps:7d} step] 평균 return {mean_return:.4f}, 붙잡은 시간 {mean_duration:.2f}초")
    save_state(agent, buffer, run, total_steps, episode)
    torch.save(agent.actor.state_dict(), run.dir / "actor.pt")
    return agent


# =========================
# 6. Main
# =========================
if __name__ == "__main__":
    train_sac()
