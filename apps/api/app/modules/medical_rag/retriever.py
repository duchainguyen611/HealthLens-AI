"""Truy xuất kiến thức cho MVP.

Hiện dùng so khớp từ khóa trên kho kiến thức JSON nhỏ (đã gắn nguồn). Giao diện
`retrieve()` được giữ ổn định để thay bằng embedding + pgvector ở phase sau.
Nguyên tắc: chỉ trả về nội dung có nguồn; không có entry phù hợp -> không có lời khuyên.
"""

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app.core.text import normalize_vi

_KB_PATH = Path(__file__).with_name("knowledge.json")


@dataclass(frozen=True)
class Entry:
    id: str
    regions: tuple[str, ...]
    triggers: tuple[str, ...]
    levels: tuple[str, ...]
    care: dict[str, list[str]]
    sources: tuple[str, ...]
    medication_information: tuple[dict, ...] = ()
    watch_for: tuple[str, ...] = ()
    require_flags: tuple[str, ...] = ()


@dataclass
class KnowledgeBase:
    version: str
    sources: dict[str, dict]
    entries: list[Entry] = field(default_factory=list)


@lru_cache
def load_kb() -> KnowledgeBase:
    raw = json.loads(_KB_PATH.read_text(encoding="utf-8"))
    sources = {s["id"]: s for s in raw["sources"]}
    entries = []
    for e in raw["entries"]:
        missing = [s for s in e["sources"] if s not in sources]
        if missing or not e["sources"]:
            raise ValueError(f"Entry {e['id']} thiếu nguồn hợp lệ: {missing}")
        entries.append(Entry(
            id=e["id"],
            regions=tuple(e["regions"]),
            triggers=tuple(normalize_vi(t) for t in e.get("triggers", [])),
            levels=tuple(e["levels"]),
            care=e.get("care", {}),
            sources=tuple(e["sources"]),
            medication_information=tuple(e.get("medication_information", [])),
            watch_for=tuple(e.get("watch_for", [])),
            require_flags=tuple(e.get("require_flags", [])),
        ))
    return KnowledgeBase(version=raw["version"], sources=sources, entries=entries)


def retrieve(region: str, level: str, context: str, flag_codes: set[str]) -> list[Entry]:
    kb = load_kb()
    ctx = normalize_vi(context)
    picked: list[Entry] = []
    for e in kb.entries:
        if region not in e.regions or level not in e.levels:
            continue
        if e.require_flags and not flag_codes.intersection(e.require_flags):
            continue
        if e.triggers and not any(t in ctx for t in e.triggers):
            continue
        picked.append(e)
    # Ở mức cấp cứu chỉ giữ 1 nhóm hướng dẫn cụ thể nhất nếu có.
    if level == "5":
        specific = [e for e in picked if e.require_flags]
        picked = specific or picked
    return picked
