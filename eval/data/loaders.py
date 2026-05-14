"""评测数据集加载器。Phase 0 仅 FLORES-200。"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from datasets import load_dataset


# FLORES 用 BCP-47 + 字符集后缀
FLORES_LANG = {
    "zh": "zho_Hans",
    "en": "eng_Latn",
    "ja": "jpn_Jpan",
    "ko": "kor_Hang",
    "de": "deu_Latn",
    "fr": "fra_Latn",
    "es": "spa_Latn",
    "ar": "arb_Arab",
    "vi": "vie_Latn",
    "th": "tha_Thai",
    "id": "ind_Latn",
}


@dataclass
class EvalSample:
    id: str
    scenario: str
    modality: str
    source_lang: str
    target_lang: str
    source_text: str | None = None
    reference_text: str | None = None
    source_audio: Path | None = None
    reference_audio: Path | None = None
    metadata: dict = field(default_factory=dict)


def load_flores_devtest(src: str, tgt: str, n: int | None = None) -> list[EvalSample]:
    """从 FLORES-200 devtest split 加载样本。"""
    src_code = FLORES_LANG[src]
    tgt_code = FLORES_LANG[tgt]

    # facebook/flores 的字段名形如 sentence_zho_Hans / sentence_eng_Latn
    # 使用 facebook/flores 这个 alias dataset（含全部 200 语言）
    ds = load_dataset("facebook/flores", "all", split="devtest")
    src_field = f"sentence_{src_code}"
    tgt_field = f"sentence_{tgt_code}"

    samples: list[EvalSample] = []
    for i, row in enumerate(ds):
        if n is not None and i >= n:
            break
        samples.append(EvalSample(
            id=f"flores-{src}-{tgt}-{i:04d}",
            scenario="general",
            modality="t2t",
            source_lang=src,
            target_lang=tgt,
            source_text=row[src_field],
            reference_text=row[tgt_field],
            metadata={"dataset": "FLORES-200", "split": "devtest", "row": i},
        ))
    return samples
