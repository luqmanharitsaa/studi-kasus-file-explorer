import inspect
import os
import random
import sys

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from explorer.bst import BST
from explorer.btree import BTree


def measure_btree_iterative(btree):
    if btree.root is None:
        return 0, 0

    height = 0
    total_nodes = 0
    stack = [(btree.root, 1)]

    while len(stack) > 0:
        node, depth = stack.pop()
        total_nodes += 1
        if depth > height:
            height = depth

        for child in node.children:
            if child is not None:
                stack.append((child, depth + 1))

    return height, total_nodes


def run_bst_experiment(n=1000):
    sorted_names = [f"file_{i:04d}.txt" for i in range(n)]

    # 1. Insert & search urutan menaik (worst-case skewed tree)
    bst_sorted = BST()
    sorted_insert_visited = 0
    for idx, name in enumerate(sorted_names):
        bst_sorted.insert(name, idx)
        sorted_insert_visited += bst_sorted.last_visited

    sorted_height = bst_sorted.height()
    sorted_search_visited = 0
    for name in sorted_names:
        bst_sorted.search(name)
        sorted_search_visited += bst_sorted.last_visited

    # 2. Insert & search urutan acak (average-case tree)
    shuffled_names = list(sorted_names)
    random.shuffle(shuffled_names)

    bst_shuffled = BST()
    shuffled_insert_visited = 0
    for idx, name in enumerate(shuffled_names):
        bst_shuffled.insert(name, idx)
        shuffled_insert_visited += bst_shuffled.last_visited

    shuffled_height = bst_shuffled.height()
    shuffled_search_visited = 0
    for name in shuffled_names:
        bst_shuffled.search(name)
        shuffled_search_visited += bst_shuffled.last_visited

    print("=" * 94)
    print("EKSPERIMEN 1: PERFORMA BST (1.000 DATA TERURUT VS ACAK)")
    print("=" * 94)
    header = (
        f"{'Skenario':<18} | {'Tinggi':>8} | {'Total Insert':>14} | "
        f"{'Rata2 Insert':>14} | {'Total Search':>14} | {'Rata2 Search':>14}"
    )
    print(header)
    print("-" * len(header))
    print(
        f"{'Terurut (Sorted)':<18} | {sorted_height:>8} | {sorted_insert_visited:>14} | "
        f"{sorted_insert_visited / n:>14.2f} | {sorted_search_visited:>14} | "
        f"{sorted_search_visited / n:>14.2f}"
    )
    print(
        f"{'Acak (Shuffled)':<18} | {shuffled_height:>8} | {shuffled_insert_visited:>14} | "
        f"{shuffled_insert_visited / n:>14.2f} | {shuffled_search_visited:>14} | "
        f"{shuffled_search_visited / n:>14.2f}"
    )
    print("=" * 94)
    print()


def run_btree_experiment(n=10000):
    dataset = [(random.randint(0, 100000), i) for i in range(n)]
    orders = [3, 16, 128]
    trees = {}
    stats = {}

    for order in orders:
        btree = BTree(order)
        insert_params = inspect.signature(btree.insert).parameters
        use_two_args = len(insert_params) >= 2

        for idx, key in enumerate(dataset):
            if use_two_args:
                btree.insert(key, idx)
            else:
                btree.insert(key)

        height, total_nodes = measure_btree_iterative(btree)
        trees[order] = btree
        stats[order] = (height, total_nodes)

    ranges = [
        ("Sempit (50000)", (50000, -1), (50000, 10**9)),
        ("Sedang (49500..50500)", (49500, -1), (50500, 10**9)),
        ("Lebar (25000..75000)", (25000, -1), (75000, 10**9)),
    ]

    print("=" * 102)
    print("EKSPERIMEN 2: PERFORMA RANGE SEARCH B-TREE (10.000 DATA, ORDER 3 VS 16 VS 128)")
    print("=" * 102)
    header = (
        f"{'Rentang Pencarian':<23} | {'Order':>6} | {'Tinggi':>7} | {'Total Node':>11} | "
        f"{'last_visited':>13} | {'Node Dibuka':>12} | {'Hasil':>7}"
    )
    print(header)
    print("-" * len(header))

    for label, lo_key, hi_key in ranges:
        counts = []
        for order in orders:
            btree = trees[order]
            height, total_nodes = stats[order]
            results = btree.range_search(lo_key, hi_key)
            visited = btree.last_visited
            pct_opened = (visited / total_nodes * 100.0) if total_nodes > 0 else 0.0
            result_count = len(results)
            counts.append(result_count)

            print(
                f"{label:<23} | {order:>6} | {height:>7} | {total_nodes:>11} | "
                f"{visited:>13} | {pct_opened:>11.2f}% | {result_count:>7}"
            )

        assert len(set(counts)) == 1, (
            f"Jumlah hasil tidak konsisten pada {label}: {counts}"
        )
        print("-" * len(header))

    print("=" * 102)


def main():
    random.seed(42)
    run_bst_experiment(1000)
    run_btree_experiment(10000)


if __name__ == "__main__":
    main()