"""自动指标测试。"""
from eval.metrics.automatic import compute_bleu, compute_chrf, compute_wer


def test_bleu_perfect():
    score = compute_bleu(["the cat sat"], ["the cat sat"])
    assert score > 99


def test_bleu_zero_when_no_match():
    score = compute_bleu(["foo bar baz qux"], ["the cat sat on mat"])
    assert score < 5


def test_chrf_perfect():
    score = compute_chrf(["the cat sat"], ["the cat sat"])
    assert score > 99


def test_wer_perfect():
    score = compute_wer(["the cat sat"], ["the cat sat"])
    assert score == 0.0


def test_wer_one_substitution():
    # 3 words, 1 substitution = WER 1/3
    score = compute_wer(["the dog sat"], ["the cat sat"])
    assert abs(score - 1 / 3) < 1e-6
