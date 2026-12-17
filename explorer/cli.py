import shlex
import sys

from explorer.filesystem import FileSystem, FsError


class CLI:
    def __init__(self, fs=None, order=16):
        self.fs = fs if fs is not None else FileSystem(btree_order=order)
        self.running = True

    def _parse_non_negative_int(self, raw):
        try:
            value = int(raw)
        except ValueError:
            return None
        if value < 0:
            return None
        return value

    def _normalize_path(self, path: str) -> str:
        if path.startswith("/"):
            parts = []
        else:
            parts = [p for p in self.fs.cwd.path.split("/") if p]

        for seg in path.split("/"):
            if seg == "" or seg == ".":
                continue
            if seg == "..":
                if len(parts) > 0:
                    parts.pop()
            else:
                parts.append(seg)

        return "/" + "/".join(parts)

    def _run_in_parent(self, raw_path: str, action):
        if "/" in raw_path and not raw_path.endswith("/"):
            full_path = self._normalize_path(raw_path)
            if full_path != "/":
                slash_idx = full_path.rfind("/")
                parent_path = "/" if slash_idx == 0 else full_path[:slash_idx]
                item_name = full_path[slash_idx + 1:]
                orig_cwd = self.fs.cwd
                try:
                    self.fs.cd(parent_path)
                    return action(item_name)
                finally:
                    if self.fs.nodes[orig_cwd.id] is orig_cwd:
                        self.fs.cwd = orig_cwd
                    else:
                        self.fs.cwd = self.fs.root
        return action(raw_path)

    def execute(self, line: str) -> list[str]:
        if not line or not line.strip():
            return []

        try:
            tokens = shlex.split(line)
        except ValueError as exc:
            return [f"Error: {exc}"]

        if not tokens:
            return []

        try:
            return self.run_command(tokens)
        except FsError as exc:
            return [f"Error: {exc}"]

    def run_command(self, tokens: list[str]) -> list[str]:
        cmd = tokens[0]

        if cmd == "exit" or cmd == "quit":
            if len(tokens) != 1:
                return [f"Error: Usage: {cmd}"]
            self.running = False
            return []

        if cmd == "help":
            if len(tokens) != 1:
                return ["Error: Usage: help"]
            return [
                "Available commands:",
                "  mkdir <name>                        Create a new folder",
                "  touch <name> [size | --size <n>]    Create a new file (default size 0)",
                "  ln <target> <name>                  Create a symbolic link",
                "  rm <name>                           Remove a file, link, or empty folder",
                "  cd <path>                           Change current directory",
                "  pwd                                 Print current working directory",
                "  ls                                  List directory contents",
                "  stat <path>                         Show metadata of a node",
                "  find --size <min>..<max>            Find files within byte size range",
                "  find <min> <max>                    Find files within byte size range",
                "  tree [--follow-links]               Display directory tree",
                "  help                                Show this help message",
                "  exit | quit                         Exit the program",
            ]

        if cmd == "mkdir":
            if len(tokens) != 2:
                return ["Error: Usage: mkdir <name>"]
            self._run_in_parent(tokens[1], self.fs.mkdir)
            return []

        if cmd == "touch":
            return self._cmd_touch(tokens)

        if cmd == "ln":
            if len(tokens) != 3:
                return ["Error: Usage: ln <target> <name>"]
            target = tokens[1]
            raw_name = tokens[2]
            if "/" in raw_name and not raw_name.endswith("/"):
                resolved_target = self._normalize_path(target) if target else target
                self._run_in_parent(
                    raw_name,
                    lambda item_name: self.fs.ln(resolved_target, item_name),
                )
            else:
                self.fs.ln(target, raw_name)
            return []

        if cmd == "rm":
            if len(tokens) != 2:
                return ["Error: Usage: rm <name>"]
            self._run_in_parent(tokens[1], self.fs.rm)
            return []

        if cmd == "cd":
            if len(tokens) != 2:
                return ["Error: Usage: cd <path>"]
            self.fs.cd(tokens[1])
            return []

        if cmd == "pwd":
            if len(tokens) != 1:
                return ["Error: Usage: pwd"]
            return [self.fs.cwd.path]

        if cmd == "ls":
            if len(tokens) != 1:
                return ["Error: Usage: ls"]
            return self._cmd_ls()

        if cmd == "stat":
            if len(tokens) != 2:
                return ["Error: Usage: stat <path>"]
            return self._cmd_stat(tokens[1])

        if cmd == "find":
            return self._cmd_find(tokens)

        if cmd == "tree":
            return self._cmd_tree(tokens)

        return [f"Error: Unknown command '{cmd}'. Type 'help' for available commands."]

    def _cmd_touch(self, tokens: list[str]) -> list[str]:
        if len(tokens) == 2:
            if tokens[1] == "--size":
                return ["Error: Usage: touch <name> [--size <n> | <n>]"]
            name = tokens[1]
            size = 0
        elif len(tokens) == 3:
            if tokens[1] == "--size" or tokens[2] == "--size":
                return ["Error: Usage: touch <name> [--size <n> | <n>]"]
            name = tokens[1]
            size = self._parse_non_negative_int(tokens[2])
            if size is None:
                return ["Error: Size must be a non-negative integer."]
        elif len(tokens) == 4:
            if tokens[2] == "--size":
                name = tokens[1]
                raw_size = tokens[3]
            elif tokens[1] == "--size":
                raw_size = tokens[2]
                name = tokens[3]
            else:
                return ["Error: Usage: touch <name> [--size <n> | <n>]"]
            size = self._parse_non_negative_int(raw_size)
            if size is None:
                return ["Error: Size must be a non-negative integer."]
        else:
            return ["Error: Usage: touch <name> [--size <n> | <n>]"]

        self._run_in_parent(name, lambda item_name: self.fs.touch(item_name, size))
        return []

    def _cmd_ls(self) -> list[str]:
        entries = self.fs.ls()
        lines = []
        for node in entries:
            if node.is_folder():
                lines.append(f"{node.name}/")
            elif node.is_file():
                lines.append(f"{node.name}  {node.size} B")
            elif node.is_link():
                line = f"{node.name} -> {node.target_path}"
                if self.fs.is_broken(node):
                    line += " [BROKEN]"
                lines.append(line)
        return lines

    def _cmd_stat(self, path: str) -> list[str]:
        node = self.fs.stat(path)
        lines = [
            f"Name: {node.name}",
            f"Path: {node.path}",
            f"Type: {node.kind}",
        ]
        if node.is_file():
            lines.append(f"Size: {node.size} B")
            lines.append(f"ID: {node.id}")
        elif node.is_folder():
            lines.append(f"Items: {self.fs.item_count(node)}")
            lines.append(f"ID: {node.id}")
        elif node.is_link():
            status = "BROKEN" if self.fs.is_broken(node) else "OK"
            lines.append(f"Target: {node.target_path}")
            lines.append(f"Status: {status}")
            lines.append(f"ID: {node.id}")
        return lines

    def _cmd_find(self, tokens: list[str]) -> list[str]:
        if len(tokens) != 3:
            return ["Error: Usage: find --size <min>..<max> | find <min> <max>"]

        if tokens[1] == "--size":
            parts = tokens[2].split("..")
            if len(parts) != 2 or parts[0] == "" or parts[1] == "":
                return ["Error: Usage: find --size <min>..<max>"]
            lo = self._parse_non_negative_int(parts[0])
            hi = self._parse_non_negative_int(parts[1])
        else:
            lo = self._parse_non_negative_int(tokens[1])
            hi = self._parse_non_negative_int(tokens[2])

        if lo is None or hi is None:
            return ["Error: Size bounds must be non-negative integers."]
        if lo > hi:
            return ["Error: Minimum size cannot exceed maximum size."]

        matches = self.fs.find_size(lo, hi)
        if not matches:
            return ["No files found."]

        return [f"{node.path} ({node.size} B)" for node in matches]

    def _cmd_tree(self, tokens: list[str]) -> list[str]:
        if len(tokens) == 1:
            follow_links = False
        elif len(tokens) == 2 and tokens[1] == "--follow-links":
            follow_links = True
        else:
            return ["Error: Usage: tree [--follow-links]"]

        entries = self.fs.tree(follow_links=follow_links)
        lines = [self.fs.cwd.path]
        if not entries:
            return lines

        depth_offset = 1 if entries[0][1] == 0 else 0
        n = len(entries)
        max_depth = 0
        for _, depth, _ in entries:
            eff_depth = depth + depth_offset
            if eff_depth > max_depth:
                max_depth = eff_depth

        # Tahap 1: jalan dari belakang ke depan untuk menandai anak terakhir di level-nya
        is_last = [False] * n
        has_next_sibling = [False] * (max_depth + 1)

        i = n - 1
        while i >= 0:
            _, depth, _ = entries[i]
            eff_depth = depth + depth_offset
            is_last[i] = not has_next_sibling[eff_depth]
            has_next_sibling[eff_depth] = True
            k = eff_depth + 1
            while k <= max_depth:
                has_next_sibling[k] = False
                k += 1
            i -= 1

        # Tahap 2: jalan dari depan untuk menyusun garis vertikal leluhur dan label node
        ancestor_is_last = [False] * (max_depth + 1)

        i = 0
        while i < n:
            node, depth, is_cycle = entries[i]
            eff_depth = depth + depth_offset
            ancestor_is_last[eff_depth] = is_last[i]

            parts = []
            lvl = 1
            while lvl < eff_depth:
                if ancestor_is_last[lvl]:
                    parts.append("    ")
                else:
                    parts.append("│   ")
                lvl += 1
            parts.append("└── " if is_last[i] else "├── ")
            prefix = "".join(parts)

            if node.is_folder():
                label = f"{node.name}/"
            elif node.is_link():
                label = f"{node.name} -> {node.target_path}"
            else:
                label = f"{node.name}"

            if node.is_link() and self.fs.is_broken(node):
                label += " [BROKEN]"
            if is_cycle:
                label += " [CYCLE]"

            lines.append(f"{prefix}{label}")
            i += 1

        return lines


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    args = sys.argv[1:] if argv is None else list(argv)
    order = 16

    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--order":
            if i + 1 >= len(args):
                print("Error: --order requires an integer value.")
                return
            try:
                order = int(args[i + 1])
            except ValueError:
                print("Error: --order must be an integer.")
                return
            if order < 3:
                print("Error: --order must be at least 3.")
                return
            i += 2
        elif arg.startswith("--order="):
            raw_val = arg[len("--order="):]
            try:
                order = int(raw_val)
            except ValueError:
                print("Error: --order must be an integer.")
                return
            if order < 3:
                print("Error: --order must be at least 3.")
                return
            i += 1
        else:
            print(f"Error: Unknown argument '{arg}'.")
            return

    cli = CLI(order=order)

    while cli.running:
        try:
            line = input(f"{cli.fs.cwd.path}> ")
        except (EOFError, KeyboardInterrupt):
            print()
            break

        stripped = line.strip()
        if stripped == "exit" or stripped == "quit":
            break

        output = cli.execute(line)
        for out_line in output:
            print(out_line)
