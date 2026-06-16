"""Tests for the benchmark harness (pure logic only; no DQN training)."""

from __future__ import annotations

from app.rl.benchmark import (
    BenchmarkConfig,
    SeedResult,
    aggregate,
    random_baseline,
    render_report,
)


def test_aggregate_basic_stats():
    stats = aggregate([1.0, 2.0, 3.0])
    assert stats.mean == 2.0
    assert stats.minimum == 1.0
    assert stats.maximum == 3.0
    assert stats.std > 0.0


def test_aggregate_handles_single_and_empty():
    assert aggregate([5.0]).std == 0.0
    empty = aggregate([])
    assert empty.mean == 0.0 and empty.maximum == 0.0


def test_random_baseline_deterministic_and_nonnegative():
    a = random_baseline(board_size=6, episodes=3, seed=0)
    b = random_baseline(board_size=6, episodes=3, seed=0)
    assert a == b
    assert a >= 0.0


def test_render_report_contains_key_sections():
    cfg = BenchmarkConfig(board_size=8, episodes=10, seeds=(0, 1), eval_episodes=2)
    results = [
        SeedResult(seed=0, random_mean=0.4, dqn_eval_mean=3.0, dqn_eval_best=6.0),
        SeedResult(seed=1, random_mean=0.5, dqn_eval_mean=4.0, dqn_eval_best=7.0),
    ]
    md = render_report(
        cfg,
        results,
        generated_at="2026-01-01 00:00 UTC",
        torch_version="2.0.0+cpu",
        python_version="3.11.0",
    )
    assert md.startswith("# Snake DQN benchmark")
    for needle in (
        "## Methodology",
        "## Reproduce",
        "## Aggregate",
        "Random baseline",
        "Trained DQN",
    ):
        assert needle in md
    # Both seeds appear as rows.
    assert "| 0 |" in md
    assert "| 1 |" in md
