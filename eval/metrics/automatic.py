"""自动指标。Phase 0 仅 BLEU / chrF / WER；COMET / BLEURT 在 Phase 1+ 引入。"""
from __future__ import annotations

import jiwer
import sacrebleu


def compute_bleu(hypotheses: list[str], references: list[str]) -> float:
    """SacreBLEU。references 是单参考翻译列表（同长度于 hypotheses）。

    use_effective_order=True 避免短句（<4 词）因没有 4-gram 而得 0.0；
    对于 4+ 词的句子（FLORES 等正常长度）和默认 4-gram BLEU 行为完全一致。
    """
    score = sacrebleu.corpus_bleu(hypotheses, [references], use_effective_order=True)
    return float(score.score)


def compute_chrf(hypotheses: list[str], references: list[str]) -> float:
    """chrF（字符 n-gram F-score）。"""
    score = sacrebleu.corpus_chrf(hypotheses, [references])
    return float(score.score)


def compute_wer(hypotheses: list[str], references: list[str]) -> float:
    """Word Error Rate。仅用于 s2t。返回 [0, 1]。"""
    return float(jiwer.wer(references, hypotheses))


def compute_cer(hypotheses: list[str], references: list[str]) -> float:
    """Character Error Rate。中日韩等无空格语言更合适。"""
    return float(jiwer.cer(references, hypotheses))
