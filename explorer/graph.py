class Graph:
    def __init__(self):
        self.adj = []
        self.incoming = []
        self.alive = []

    def _ensure_capacity(self, v):
        while len(self.alive) <= v:
            self.adj.append([])
            self.incoming.append([])
            self.alive.append(False)

    def add_vertex(self, v):
        if v < 0:
            return False
        self._ensure_capacity(v)
        if self.alive[v]:
            return False
        self.adj[v] = []
        self.incoming[v] = []
        self.alive[v] = True
        return True

    def add_edge(self, u, v, kind):
        if u < 0 or v < 0 or u >= len(self.alive) or v >= len(self.alive):
            return False
        if not self.alive[u] or not self.alive[v]:
            return False
        if kind != "contain" and kind != "link":
            return False

        for target, edge_kind in self.adj[u]:
            if target == v and edge_kind == kind:
                return False

        self.adj[u].append((v, kind))

        already_in = False
        for src in self.incoming[v]:
            if src == u:
                already_in = True
                break
        if not already_in:
            self.incoming[v].append(u)

        return True

    def remove_edge(self, u, v, kind=None):
        if u < 0 or v < 0 or u >= len(self.alive) or v >= len(self.alive):
            return False
        if not self.alive[u] or not self.alive[v]:
            return False

        new_adj = []
        removed = False
        still_connected = False

        for target, edge_kind in self.adj[u]:
            if target == v and (kind is None or edge_kind == kind):
                removed = True
            else:
                new_adj.append((target, edge_kind))
                if target == v:
                    still_connected = True

        if not removed:
            return False

        self.adj[u] = new_adj
        if not still_connected:
            self.incoming[v] = [src for src in self.incoming[v] if src != u]

        return True

    def remove_vertex(self, v):
        if v < 0 or v >= len(self.alive) or not self.alive[v]:
            return False

        for src in self.incoming[v]:
            if src != v and self.alive[src]:
                self.adj[src] = [
                    (target, kind)
                    for target, kind in self.adj[src]
                    if target != v
                ]

        for target, _ in self.adj[v]:
            if target != v and self.alive[target]:
                self.incoming[target] = [
                    src for src in self.incoming[target] if src != v
                ]

        self.adj[v] = []
        self.incoming[v] = []
        self.alive[v] = False
        return True

    def has_link_target(self, u):
        if u < 0 or u >= len(self.alive) or not self.alive[u]:
            return False
        for _, kind in self.adj[u]:
            if kind == "link":
                return True
        return False

    def out_edges(self, u):
        if u < 0 or u >= len(self.alive) or not self.alive[u]:
            return []
        return list(self.adj[u])

    def traverse(self, start, follow_links=False, order_key=None):
        if start < 0 or start >= len(self.alive) or not self.alive[start]:
            return []

        result = []
        in_path = [False] * len(self.alive)
        stack = [("enter", start, 0)]

        while len(stack) > 0:
            action, v, depth = stack.pop()

            if action == "exit":
                in_path[v] = False
                continue

            if in_path[v]:
                result.append((v, depth, "cycle"))
                continue

            result.append((v, depth, "ok"))
            in_path[v] = True
            stack.append(("exit", v, depth))

            targets = []
            for target, kind in self.adj[v]:
                if not self.alive[target]:
                    continue
                if kind == "contain" or (follow_links and kind == "link"):
                    targets.append(target)

            if order_key is not None:
                targets.sort(key=order_key)

            for i in range(len(targets) - 1, -1, -1):
                stack.append(("enter", targets[i], depth + 1))

        return result
