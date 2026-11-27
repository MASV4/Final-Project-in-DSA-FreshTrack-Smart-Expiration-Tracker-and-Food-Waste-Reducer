import math
import random

import pytest

from conftest import make_item
from services import benchmark_service, undo_service
from services import consumption_service as svc
from services.dsa import AVLTree, LinkedStack, MinHeap
from services.dsa.searching import binary_search, linear_search
from services.dsa.sorting import heap_sort, insertion_sort, merge_sort
from services.fefo_algorithm import top_k
from services.inventory_index import build_name_index, sorted_by_name


# ------------------------------------------------------------------ MinHeap
def test_heap_pops_in_order_with_duplicates():
    h = MinHeap()
    for x in [5, 3, 8, 3, 1, 9, 1]:
        h.push(x)
    assert h.peek() == 1 and len(h) == 7
    assert [h.pop() for _ in range(7)] == [1, 1, 3, 3, 5, 8, 9]
    assert h.is_empty()


def test_heap_boundaries_and_invalid():
    h = MinHeap()
    with pytest.raises(IndexError):
        h.pop()
    with pytest.raises(IndexError):
        h.peek()
    h.push(42)
    assert h.pop() == 42 and h.smallest(3) == []
    assert MinHeap.heapify([]).drain() == []


def test_heap_heapify_and_smallest_do_not_mutate():
    data = random.Random(1).sample(range(1000), 200)
    h = MinHeap.heapify(data)
    assert h.smallest(5) == sorted(data)[:5] and len(h) == 200
    assert h.drain() == sorted(data)


def test_heap_with_key():
    h = MinHeap(key=lambda t: t[1])
    for t in [("a", 3), ("b", 1), ("c", 2)]:
        h.push(t)
    assert [h.pop()[0] for _ in range(3)] == ["b", "c", "a"]


# ------------------------------------------------------------------ AVL tree
def test_avl_insert_search_duplicates():
    t = AVLTree()
    for k, v in [("milk", 1), ("eggs", 2), ("milk", 3), ("rice", 4)]:
        t.insert(k, v)
    assert t.search("milk") == [1, 3] and t.search("nope") == [] and "eggs" in t
    assert len(t) == 4
    assert [k for k, _ in t.inorder()] == ["eggs", "milk", "rice"]
    assert [k for k, _ in t.reverse_inorder()] == ["rice", "milk", "eggs"]
    assert t.min_key() == "eggs"


def test_avl_stays_balanced_on_sorted_input():
    t = AVLTree()
    n = 5000
    for i in range(n):                      # worst case for a plain BST: already sorted
        t.insert(f"{i:05d}", i)
    assert t.height <= 1.45 * math.log2(n + 2)      # a plain BST would have height 5000
    assert [k for k, _ in t.inorder()] == [f"{i:05d}" for i in range(n)]


def test_avl_delete_all_cases_and_rebalance():
    rng = random.Random(3)
    keys = rng.sample(range(10000), 600)
    t = AVLTree()
    for k in keys:
        t.insert(k, k)
    removed = rng.sample(keys, 300)
    for k in removed:
        assert t.remove(k) is True
    remaining = sorted(set(keys) - set(removed))
    assert [k for k, _ in t.inorder()] == remaining and len(t) == 300
    assert t.height <= 1.45 * math.log2(302)
    assert t.remove(-1) is False and t.remove(remaining[0], value="wrong") is False
    t2 = AVLTree(); t2.insert("a", 1); t2.insert("a", 2)
    assert t2.remove("a", 1) and t2.search("a") == [2]       # remove one of two values
    assert t2.remove("a", 2) and len(t2) == 0 and t2.search("a") == []
    with pytest.raises(ValueError):
        t2.min_key()


def test_avl_prefix_search():
    t = AVLTree()
    for w in ["apple", "apricot", "banana", "app", "avocado", "ap"]:
        t.insert(w, w)
    assert [k for k, _ in t.prefix_search("ap")] == ["ap", "app", "apple", "apricot"]
    assert t.prefix_search("zz") == [] and len(t.prefix_search("")) == 6


# ------------------------------------------------------------------ Stack
def test_stack_lifo_boundaries():
    s = LinkedStack()
    with pytest.raises(IndexError):
        s.pop()
    with pytest.raises(IndexError):
        s.peek()
    for x in (1, 2, 3):
        s.push(x)
    assert s.peek() == 3 and len(s) == 3 and list(s) == [3, 2, 1]
    assert [s.pop(), s.pop(), s.pop()] == [3, 2, 1] and s.is_empty()


# ------------------------------------------------------------------ sorting / searching
@pytest.mark.parametrize("data", [[], [1], [2, 1], [3] * 5, list(range(50)), list(range(50, 0, -1)),
                                  random.Random(5).choices(range(20), k=300)])
def test_sorts_match_builtin(data):
    for fn in (insertion_sort, merge_sort, heap_sort):
        assert fn(data) == sorted(data), fn.__name__


def test_merge_and_insertion_sorts_are_stable():
    data = [(1, "b"), (0, "x"), (1, "a"), (0, "y")]
    expected = [(0, "x"), (0, "y"), (1, "b"), (1, "a")]
    assert merge_sort(data, key=lambda t: t[0]) == expected
    assert insertion_sort(data, key=lambda t: t[0]) == expected


def test_sorts_do_not_mutate_input():
    data = [3, 1, 2]
    for fn in (insertion_sort, merge_sort, heap_sort):
        fn(data)
    assert data == [3, 1, 2]


def test_searches_agree():
    data = sorted(random.Random(9).choices(range(100), k=400))
    for target in [0, 50, 99, 100, -5]:
        lin = linear_search(data, target)
        b = binary_search(data, target)
        assert (b == -1) == (lin == []) and (b == lin[0] if lin else True)
    assert binary_search([], 1) == -1 and binary_search([7], 7) == 0


# ------------------------------------------------------------------ app integration
def test_top_k_matches_fefo(app, user):
    for i, d in enumerate([9, 3, 1, 7, 2, 5, 4]):
        make_item(user, f"Item{i}", days=d)
    make_item(user, "Gone", days=-3)                     # expired: excluded from top-k
    top = top_k(list(user.foods), 3)
    assert [e.item.food_name for e in top] == ["Item2", "Item4", "Item1"]


def test_name_index_helpers(app, user):
    items = [make_item(user, n, days=3) for n in ["pear", "Apple", "banana", "apple"]]
    assert [i.food_name for i in sorted_by_name(items)] == ["Apple", "apple", "banana", "pear"]
    assert [i.food_name for i in sorted_by_name(items, True)][0] == "pear"
    assert len(build_name_index(items).search("apple")) == 2


def test_inventory_name_sort_and_duplicate_warning(app, auth_client, user):
    make_item(user, "Milk", days=3)
    r = auth_client.post("/inventory/add", data={
        "food_name": "milk", "category": "Dairy", "quantity": "1", "unit": "Liters",
        "purchase_date": "2026-11-12", "expiration_date": "2026-11-20",
        "storage_location": "Refrigerator", "estimated_price": "2"}, follow_redirects=True)
    assert b"you already had 2 liters of milk" in r.data
    make_item(user, "Zucchini", days=3); make_item(user, "Apple", days=3)
    html = auth_client.get("/inventory?sort=name").get_data(as_text=True)
    assert html.index("<strong>Apple") < html.index("<strong>Milk") < html.index("<strong>Zucchini")
    html = auth_client.get("/inventory?sort=name&dir=desc").get_data(as_text=True)
    assert html.index("<strong>Zucchini") < html.index("<strong>Apple")


def test_undo_uses_stack_lifo(app, auth_client, user):
    a = make_item(user, "A", days=3, qty=4, price=8)
    b = make_item(user, "B", days=3, qty=2, price=4)
    svc.consume(a, 1)
    svc.discard(b, 2, "Spoiled")                        # b completed; most recent action
    assert undo_service.last_action(user.id).food_name_snapshot == "B"
    r = auth_client.post("/history/undo", follow_redirects=True)
    assert b"Undid discarded" in r.data
    assert b.quantity == 2 and not b.is_completed
    auth_client.post("/history/undo")                  # now undoes A's partial consumption
    assert a.quantity == 4
    r = auth_client.post("/history/undo", follow_redirects=True)
    assert b"nothing to undo" in r.data
    assert b"Undo last action" not in auth_client.get("/history").data


def test_undo_blocked_when_item_deleted(app, auth_client, user):
    a = make_item(user, "A", days=3, qty=2, price=4)
    svc.consume(a)
    auth_client.post(f"/inventory/{a.id}/delete")
    r = auth_client.post("/history/undo", follow_redirects=True)
    assert b"was deleted" in r.data


def test_algorithm_lab(app, auth_client):
    html = auth_client.get("/algorithms").get_data(as_text=True)
    assert "Min-heap" in html and "Insertion" in html and "AVL" in html
    for n in ["sorting", "topk", "search"]:
        r = auth_client.get(f"/algorithms/{n}.png")
        assert r.status_code == 200 and r.data[:4] == b"\x89PNG"
    assert auth_client.get("/algorithms/bad.png").status_code == 404


def test_benchmark_outputs_verified_and_scale():
    res = benchmark_service.run(sizes=(50, 400, 1600), lookups=20)   # asserts correctness inside
    assert [r["n"] for r in res["sort"]] == [50, 400, 1600]
    assert res["sort"][-1]["insertion"] > res["sort"][-1]["merge"]    # quadratic loses at scale
    assert res["search"][-1]["linear"] > res["search"][-1]["avl"]


def test_charts_render_correctly_under_concurrent_requests(app, auth_client):
    """Browsers fetch all charts at the same time; rendering must be thread-safe."""
    from concurrent.futures import ThreadPoolExecutor
    paths = [f"/algorithms/{n}.png" for n in ("sorting", "topk", "search")] * 4 + \
            [f"/charts/{n}.png" for n in ("consumed_vs_discarded", "waste_by_category",
                                          "consumption_trend", "waste_trend", "money_saved_lost")] * 2

    def fetch(p):
        return app.test_client().get(p)
    # the logged-in session lives in auth_client's cookie jar; reuse it per thread
    cookies = auth_client._cookies if hasattr(auth_client, "_cookies") else None

    def fetch_auth(p):
        c = app.test_client()
        c.post("/login", data={"email": "a@example.com", "password": "Password123"})
        return c.get(p)
    with ThreadPoolExecutor(8) as ex:
        results = list(ex.map(fetch_auth, paths))
    assert all(r.status_code == 200 and r.data[:4] == b"\x89PNG" for r in results)
