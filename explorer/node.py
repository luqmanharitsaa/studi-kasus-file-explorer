class Node:
    def __init__(
        self,
        id: int,
        name: str,
        kind: str,
        size: int = 0,
        parent=None,
        path: str = "/",
        target_path: str | None = None,
        children=None,
    ):
        self.id = id
        self.name = name
        self.kind = kind
        self.size = size
        self.parent = parent
        self.path = path
        self.target_path = target_path
        self.children = children

    def is_file(self) -> bool:
        return self.kind == "file"

    def is_folder(self) -> bool:
        return self.kind == "folder"

    def is_link(self) -> bool:
        return self.kind == "link"