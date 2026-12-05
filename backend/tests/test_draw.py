import pytest

from backend.app.services.draw import make_cycle


@pytest.mark.parametrize("size", [3, 4, 7, 50])
def test_cycle_is_a_single_loop(size: int) -> None:
    ids = list(range(size))
    for _ in range(20):
        pairs = make_cycle(ids)
        givers = [g for g, _ in pairs]
        receivers = [r for _, r in pairs]
        assert sorted(givers) == ids
        assert sorted(receivers) == ids
        assert all(g != r for g, r in pairs)

        # Following the chain from any start visits everyone exactly once.
        nxt = dict(pairs)
        seen, cur = set(), ids[0]
        while cur not in seen:
            seen.add(cur)
            cur = nxt[cur]
        assert len(seen) == size


def test_needs_three_people() -> None:
    with pytest.raises(ValueError):
        make_cycle(["a", "b"])


def test_rejects_duplicates() -> None:
    with pytest.raises(ValueError):
        make_cycle(["a", "a", "b"])
