class BSTNode:
    def __init__(self, key, value, left=None, right=None):
        self.key = key
        self.value = value
        self.left = left
        self.right = right


class BST:
    def __init__(self):
        self.root = None
        self.size = 0
        self.last_visited = 0

    def insert(self, key, value):
        self.last_visited = 0

        if self.root is None:
            self.root = BSTNode(key, value)
            self.size += 1
            return True

        curr = self.root
        while curr is not None:
            self.last_visited += 1
            if key == curr.key:
                return False
            elif key < curr.key:
                if curr.left is None:
                    curr.left = BSTNode(key, value)
                    self.size += 1
                    return True
                curr = curr.left
            else:
                if curr.right is None:
                    curr.right = BSTNode(key, value)
                    self.size += 1
                    return True
                curr = curr.right

        return False

    def search(self, key):
        self.last_visited = 0

        curr = self.root
        while curr is not None:
            self.last_visited += 1
            if key == curr.key:
                return curr.value
            elif key < curr.key:
                curr = curr.left
            else:
                curr = curr.right

        return None

    def remove(self, key):
        parent = None
        node = self.root

        while node is not None and node.key != key:
            parent = node
            if key < node.key:
                node = node.left
            else:
                node = node.right

        if node is None:
            return False

        # Kasus 3: node memiliki dua anak -> ganti dengan inorder successor
        if node.left is not None and node.right is not None:
            succ_parent = node
            succ = node.right
            while succ.left is not None:
                succ_parent = succ
                succ = succ.left

            node.key = succ.key
            node.value = succ.value
            node = succ
            parent = succ_parent

        # Kasus 1 & 2: node kini maksimal memiliki satu anak
        child = node.left if node.left is not None else node.right

        if parent is None:
            self.root = child
        elif parent.left is node:
            parent.left = child
        else:
            parent.right = child

        self.size -= 1
        return True

    def inorder(self):
        result = []
        stack = []
        curr = self.root

        while curr is not None or len(stack) > 0:
            while curr is not None:
                stack.append(curr)
                curr = curr.left
            curr = stack.pop()
            result.append((curr.key, curr.value))
            curr = curr.right

        return result

    def height(self):
        if self.root is None:
            return 0

        max_depth = 0
        stack = [(self.root, 1)]

        while len(stack) > 0:
            node, depth = stack.pop()
            if depth > max_depth:
                max_depth = depth
            if node.left is not None:
                stack.append((node.left, depth + 1))
            if node.right is not None:
                stack.append((node.right, depth + 1))

        return max_depth

    def __len__(self):
        return self.size
