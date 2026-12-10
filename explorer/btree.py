class BTreeNode:
    def __init__(self):
        self.keys = []
        self.values = []
        self.deleted = []
        self.children = []


def _find_pos(keys, key) -> int:
    lo = 0
    hi = len(keys)
    while lo < hi:
        mid = (lo + hi) // 2
        if keys[mid] < key:
            lo = mid + 1
        else:
            hi = mid
    return lo


class BTree:
    def __init__(self, order: int = 16):
        if order < 3:
            raise ValueError("B-Tree order must be at least 3")
        self.order = order
        self.root = None
        self.last_visited = 0
        self.count = 0

    def __len__(self) -> int:
        return self.count

    def insert(self, key, value) -> None:
        if self.root is None:
            node = BTreeNode()
            node.keys.append(key)
            node.values.append(value)
            node.deleted.append(False)
            self.root = node
            self.count += 1
            return

        path = []
        node = self.root

        while True:
            pos = _find_pos(node.keys, key)
            if pos < len(node.keys) and node.keys[pos] == key:
                node.values[pos] = value
                if node.deleted[pos]:
                    node.deleted[pos] = False
                    self.count += 1
                return

            if len(node.children) == 0:
                break

            path.append((node, pos))
            node = node.children[pos]

        node.keys.insert(pos, key)
        node.values.insert(pos, value)
        node.deleted.insert(pos, False)
        self.count += 1

        while len(node.keys) == self.order:
            mid = len(node.keys) // 2
            med_key = node.keys[mid]
            med_val = node.values[mid]
            med_del = node.deleted[mid]

            right = BTreeNode()
            right.keys = node.keys[mid + 1 :]
            right.values = node.values[mid + 1 :]
            right.deleted = node.deleted[mid + 1 :]
            if len(node.children) > 0:
                right.children = node.children[mid + 1 :]

            node.keys = node.keys[:mid]
            node.values = node.values[:mid]
            node.deleted = node.deleted[:mid]
            if len(node.children) > 0:
                node.children = node.children[: mid + 1]

            if len(path) == 0:
                new_root = BTreeNode()
                new_root.keys = [med_key]
                new_root.values = [med_val]
                new_root.deleted = [med_del]
                new_root.children = [node, right]
                self.root = new_root
                break

            parent, idx = path.pop()
            parent.keys.insert(idx, med_key)
            parent.values.insert(idx, med_val)
            parent.deleted.insert(idx, med_del)
            parent.children.insert(idx + 1, right)
            node = parent

    def delete(self, key) -> bool:
        node = self.root
        while node is not None:
            pos = _find_pos(node.keys, key)
            if pos < len(node.keys) and node.keys[pos] == key:
                if not node.deleted[pos]:
                    node.deleted[pos] = True
                    self.count -= 1
                    return True
                return False

            if len(node.children) == 0:
                return False
            node = node.children[pos]

        return False

    def range_search(self, lo, hi) -> list:
        self.last_visited = 0
        results = []
        if self.root is None or lo > hi:
            return results
        self._range_search_node(self.root, lo, hi, results)
        return results

    def _range_search_node(self, node: BTreeNode, lo, hi, results: list) -> None:
        self.last_visited += 1
        n = len(node.keys)
        is_leaf = len(node.children) == 0
        i = _find_pos(node.keys, lo)

        while True:
            if (
                not is_leaf
                and (i == n or node.keys[i] > lo)
                and (i == 0 or node.keys[i - 1] < hi)
            ):
                self._range_search_node(node.children[i], lo, hi, results)

            if i == n or node.keys[i] > hi:
                break

            if not node.deleted[i]:
                results.append(node.values[i])

            i += 1