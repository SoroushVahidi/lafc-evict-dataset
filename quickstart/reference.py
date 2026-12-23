from __future__ import annotations
import collections
from dataclasses import dataclass
@dataclass
class Request:
    page_id: str

def _simulate_lru_misses(cache_pages: Sequence[PageId], future_reqs: Sequence[Request], capacity: int) -> int:
    order: collections.OrderedDict[PageId, None] = collections.OrderedDict((p, None) for p in cache_pages)
    misses = 0
    for req in future_reqs:
        pid = req.page_id
        if pid in order:
            order.move_to_end(pid)
            continue
        misses += 1
        if len(order) >= capacity:
            oldest = next(iter(order))
            order.pop(oldest)
        order[pid] = None
    return misses

reference_misses=_simulate_lru_misses
