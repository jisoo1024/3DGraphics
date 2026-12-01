"""Replaceable ranking reader. Only the real local best exists today."""
from dataclasses import dataclass
from .character import display_name


@dataclass(frozen=True)
class RankingEntry:
    rank: int
    nickname: str
    seconds: float
    current_player: bool = False


class LocalRanking:
    source = '이 기기의 개인 최고 기록 · 서버 랭킹 아님'

    def entries(self, profile):
        best = profile.get('best_time')
        return [] if best is None else [RankingEntry(1, display_name(profile), best, True)]
