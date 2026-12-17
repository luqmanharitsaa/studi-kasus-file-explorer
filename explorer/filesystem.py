from explorer.node import Node
from explorer.hash_table import HashTable
from explorer.bst import BST
from explorer.btree import BTree
from explorer.graph import Graph


class FsError(Exception):
    pass


def normalize_path(path: str, base: str | None = None) -> str:
    if not isinstance(path, str) or path == "":
        raise FsError("Path tidak boleh kosong")

    parts = []
    if not path.startswith("/"):
        if base is not None:
            if not isinstance(base, str) or base == "":
                raise FsError("Base path tidak valid")
            norm_base = normalize_path(base, None)
            if norm_base != "/":
                for seg in norm_base.split("/"):
                    if seg != "":
                        parts.append(seg)

    for seg in path.split("/"):
        if seg == "" or seg == ".":
            continue
        if seg == "..":
            if len(parts) > 0:
                parts.pop()
        else:
            parts.append(seg)

    if len(parts) == 0:
        return "/"
    return "/" + "/".join(parts)


def join_path(parent_path: str, name: str) -> str:
    if parent_path == "/":
        return "/" + name
    return parent_path.rstrip("/") + "/" + name


class FileSystem:
    def __init__(self, btree_order: int = 16):
        self.paths = HashTable()
        self.waiting_links = HashTable()
        self.size_index = BTree(order=btree_order)
        self.graph = Graph()
        self.nodes = []
        self.next_id = 0

        root_node = Node(
            id=0,
            name="/",
            kind="folder",
            size=0,
            parent=None,
            path="/",
            target_path=None,
            children=BST(),
        )
        self.next_id = 1
        self.nodes.append(root_node)
        self.paths.put("/", root_node)
        self.graph.add_vertex(0)
        self.root = root_node
        self.cwd = root_node

    def _extract_child_node(self, folder: Node, item) -> Node | None:
        if isinstance(item, tuple):
            val = item[1]
            if isinstance(val, Node):
                return val
            return self.nodes[val]
        if isinstance(item, Node):
            return item
        if isinstance(item, int) and not isinstance(item, bool):
            return self.nodes[item]
        if isinstance(item, str):
            cid = folder.children.search(item)
            if cid is None:
                return None
            return self.nodes[cid]
        return None

    def _follow_link_chain(self, node: Node) -> Node:
        visited = [node.path]
        curr = node
        while curr.is_link():
            target_path = curr.target_path
            if target_path in visited:
                raise FsError(f"Terdeteksi circular symlink pada '{target_path}'")
            next_node = self.paths.get(target_path)
            if next_node is None:
                raise FsError(f"Broken link: target '{target_path}' tidak ditemukan")
            visited.append(target_path)
            curr = next_node
        return curr

    def _lookup_path(self, path: str, follow_final_link: bool = False) -> Node:
        norm_path = normalize_path(path, base=self.cwd.path)
        direct = self.paths.get(norm_path)
        if direct is not None:
            if follow_final_link and direct.is_link():
                return self._follow_link_chain(direct)
            return direct

        if norm_path == "/":
            return self.root

        segments = [seg for seg in norm_path.split("/") if seg != ""]
        curr = self.root
        for i in range(len(segments)):
            if curr.is_link():
                curr = self._follow_link_chain(curr)
            if not curr.is_folder():
                raise FsError(f"Path tidak ditemukan: '{norm_path}'")
            child_id = curr.children.search(segments[i])
            if child_id is None:
                raise FsError(f"Path tidak ditemukan: '{norm_path}'")
            curr = self.nodes[child_id]
            if curr is None:
                raise FsError(f"Path tidak ditemukan: '{norm_path}'")

        if follow_final_link and curr.is_link():
            return self._follow_link_chain(curr)
        return curr

    def _new_node(
        self,
        name: str,
        kind: str,
        size: int = 0,
        target_path: str | None = None,
        parent: Node | None = None,
    ) -> Node:
        if parent is None:
            parent = self.cwd

        if not parent.is_folder():
            raise FsError("Parent bukan folder")

        if not isinstance(name, str) or name == "":
            raise FsError("Nama tidak boleh kosong")

        if "/" in name:
            raise FsError("Nama tidak boleh mengandung '/'")

        if name == "." or name == "..":
            raise FsError("Nama tidak boleh '.' atau '..'")

        if parent.children.search(name) is not None:
            raise FsError(f"Item '{name}' sudah ada")

        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise FsError("Size harus berupa integer >= 0")

        node_id = self.next_id
        self.next_id += 1
        path = join_path(parent.path, name)
        children = BST() if kind == "folder" else None

        node = Node(
            id=node_id,
            name=name,
            kind=kind,
            size=size,
            parent=parent,
            path=path,
            target_path=target_path,
            children=children,
        )

        self.graph.add_vertex(node.id)
        self.nodes.append(node)
        self.paths.put(path, node)
        parent.children.insert(name, node.id)
        self.graph.add_edge(parent.id, node.id, "contain")

        if node.is_file():
            self.size_index.insert((size, node.id), node)

        waiters = self.waiting_links.get(path)
        if waiters is not None:
            alive_waiters = []
            for lnk in waiters:
                if 0 <= lnk.id < len(self.nodes) and self.nodes[lnk.id] is lnk:
                    self.graph.add_edge(lnk.id, node.id, "link")
                    alive_waiters.append(lnk)
            if len(alive_waiters) > 0:
                self.waiting_links.put(path, alive_waiters)
            else:
                self.waiting_links.remove(path)

        return node

    def mkdir(self, name: str) -> Node:
        return self._new_node(name=name, kind="folder", size=0, target_path=None, parent=self.cwd)

    def touch(self, name: str, size: int = 0) -> Node:
        return self._new_node(name=name, kind="file", size=size, target_path=None, parent=self.cwd)

    def ln(self, target: str, name: str) -> Node:
        if not isinstance(target, str) or target == "":
            raise FsError("Target link tidak boleh kosong")

        target_path = normalize_path(target, base=self.cwd.path)
        node = self._new_node(
            name=name,
            kind="link",
            size=0,
            target_path=target_path,
            parent=self.cwd,
        )

        waiters = self.waiting_links.get(target_path)
        if waiters is None:
            self.waiting_links.put(target_path, [node])
        else:
            waiters.append(node)

        target_node = self.paths.get(target_path)
        if target_node is not None:
            self.graph.add_edge(node.id, target_node.id, "link")

        return node

    def rm(self, name: str) -> None:
        if not isinstance(name, str) or name == "" or "/" in name or name == "." or name == "..":
            raise FsError("Nama item tidak valid")

        target_id = self.cwd.children.search(name)
        if target_id is None:
            raise FsError(f"Item '{name}' tidak ditemukan")

        root_target = self.nodes[target_id]
        if root_target is None:
            raise FsError(f"Item '{name}' tidak ditemukan")

        to_delete = []
        stack = [root_target]
        while len(stack) > 0:
            curr = stack.pop()
            to_delete.append(curr)
            if curr.is_folder() and curr.children is not None:
                items = curr.children.inorder()
                for item in items:
                    child_node = self._extract_child_node(curr, item)
                    if child_node is not None:
                        stack.append(child_node)

        for n in to_delete:
            self.paths.remove(n.path)
            self.graph.remove_vertex(n.id)

            if n.is_file():
                self.size_index.delete((n.size, n.id))

            if n.is_link() and n.target_path is not None:
                waiters = self.waiting_links.get(n.target_path)
                if waiters is not None:
                    updated_waiters = [w for w in waiters if w is not n and w.id != n.id]
                    if len(updated_waiters) > 0:
                        self.waiting_links.put(n.target_path, updated_waiters)
                    else:
                        self.waiting_links.remove(n.target_path)

            self.nodes[n.id] = None

        self.cwd.children.remove(name)

    def cd(self, path: str) -> Node:
        target = self._lookup_path(path, follow_final_link=True)
        if not target.is_folder():
            raise FsError(f"'{path}' bukan folder")
        self.cwd = target
        return self.cwd

    def stat(self, path: str) -> Node:
        return self._lookup_path(path, follow_final_link=False)

    def ls(self) -> list:
        result = []
        for item in self.cwd.children.inorder():
            node = self._extract_child_node(self.cwd, item)
            if node is not None:
                result.append(node)
        return result

    def find_size(self, lo: int, hi: int) -> list:
        if (
            isinstance(lo, bool)
            or not isinstance(lo, int)
            or isinstance(hi, bool)
            or not isinstance(hi, int)
        ):
            raise FsError("Batas ukuran harus berupa integer")
        if lo < 0 or hi < 0 or lo > hi:
            raise FsError("Rentang ukuran tidak valid")
        return self.size_index.range_search((lo, -1), (hi, float("inf")))

    def is_broken(self, link_node: Node) -> bool:
        if link_node is None or not isinstance(link_node, Node) or not link_node.is_link():
            raise FsError("Node bukan symlink")
        return not self.graph.has_link_target(link_node.id)

    def item_count(self, folder_node: Node) -> int:
        if folder_node is None or not isinstance(folder_node, Node) or not folder_node.is_folder():
            raise FsError("Node bukan folder")
        return len(folder_node.children)

    def tree(self, follow_links: bool = False) -> list:
        raw = self.graph.traverse(
            self.cwd.id,
            follow_links=follow_links,
            order_key=lambda vid: self.nodes[vid].name,
        )

        result = []
        hidden_depths = []
        expect_target_depth = None
        chain_root_idx = None

        for vid, depth, status in raw[1:]:
            while len(hidden_depths) > 0 and hidden_depths[-1] >= depth:
                hidden_depths.pop()

            if expect_target_depth is not None and depth < expect_target_depth:
                expect_target_depth = None
                chain_root_idx = None

            node = self.nodes[vid]

            if expect_target_depth is not None and depth == expect_target_depth:
                if status == "cycle":
                    result[chain_root_idx][2] = True
                    expect_target_depth = None
                    chain_root_idx = None
                elif status == "ok":
                    hidden_depths.append(depth)
                    if node.is_link() and not self.is_broken(node):
                        expect_target_depth = depth + 1
                    else:
                        expect_target_depth = None
                        chain_root_idx = None
                continue

            display_depth = depth - len(hidden_depths)
            result.append([node, display_depth, status == "cycle"])

            if follow_links and node.is_link() and not self.is_broken(node):
                expect_target_depth = depth + 1
                chain_root_idx = len(result) - 1
            else:
                expect_target_depth = None
                chain_root_idx = None

        return [(item[0], item[1], item[2]) for item in result]