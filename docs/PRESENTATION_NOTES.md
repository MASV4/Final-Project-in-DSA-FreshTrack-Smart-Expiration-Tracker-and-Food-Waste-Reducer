# Presentation notes (8–10 min) – map to the required defense items

1. **Introduction (1 min)** – Problem: households forget food until it spoils. Goal: know what to eat next, avoid double-buying, measure waste. Non-technical wording: "FreshTrack tells you what to eat first."
2. **Demo (3–4 min)** – log in (demo@example.com / FreshTrack123): Dashboard → Consume First → click *Mark as Consumed* (list updates) → add an item already in stock (duplicate warning) → History → *Undo last action* → Analytics charts.
3. **DSA implementation (2 min)** – Min-heap (FEFO), AVL tree (name index), linked stack (undo), plus sorting/search comparison. Open `services/dsa/min_heap.py` and show `_sift_down`; show `_rebalance` in `avl_tree.py`.
4. **Selection & justification (1.5 min)** – Open the *Algorithm Lab* page. Insertion sort ~100x slower than merge sort at 10,000 items (O(n^2)). Merge sort is slightly faster than heap sort for ONE full sort – say so honestly – but FEFO is a priority-queue problem (insert + "what's next"), and the heap's top-5 is ~7x faster than sorting everything. AVL lookup ~700x faster than linear search; AVL beats a sorted array because inserts stay O(log n); plain BST would degrade on sorted input.
5. **Testing & debugging (1 min)** – `python -m pytest -q` -> 86 passed. Mention normal/boundary/invalid cases and the real bugs found (thread-safety of charts, .local e-mail, Jinja syntax) – see report 6.4.
6. **Q&A prep**
   - *Why not just use sorted()?* It is faster in Python (C code), but the project must show we understand the algorithm; Algorithm Lab includes it as a baseline.
   - *Why rebuild structures per request?* Inventories are small; SQLite is the persistent store; structures give the ordering/lookup.
   - *Heap sort stable?* No – we add the item id to the key so order is deterministic.
   - *AVL rotations?* Four cases LL, RR, LR, RL – see `_rebalance`.
   - *Complexity of top-5?* heapify O(n) + 5 pops O(log n).
   - *What if item is deleted then undo?* Undo refuses (tested).
