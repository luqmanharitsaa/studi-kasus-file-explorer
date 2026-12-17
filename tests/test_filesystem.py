import random
import unittest
from explorer.filesystem import FileSystem, FsError, join_path, normalize_path


def check_consistency(fs: FileSystem) -> None:
    assert fs.root is not None, "Root tidak boleh None"
    assert fs.nodes[0] is fs.root, "nodes[0] harus berupa root"
    assert fs.cwd is not None, "cwd tidak boleh None"
    assert 0 <= fs.cwd.id < len(fs.nodes) and fs.nodes[fs.cwd.id] is fs.cwd, "cwd tidak valid di nodes"
    assert fs.cwd.is_folder(), "cwd harus berupa folder"

    live_nodes = [n for n in fs.nodes if n is not None]
    live_ids = [n.id for n in live_nodes]
    assert len(set(live_ids)) == len(live_ids), "Duplikasi ID pada live_nodes"

    for n in live_nodes:
        assert 0 <= n.id < len(fs.nodes) and fs.nodes[n.id] is n, f"Mismatch nodes[{n.id}]"
        if n is fs.root:
            assert n.parent is None, "Root tidak boleh punya parent"
            assert n.path == "/", "Path root harus '/'"
        else:
            assert n.parent is not None, f"Node {n.path} harus punya parent"
            assert fs.nodes[n.parent.id] is n.parent, f"Parent node {n.path} sudah dihapus"
            assert n.parent.is_folder(), f"Parent node {n.path} bukan folder"
            assert n.path == join_path(n.parent.path, n.name), f"Path tidak konsisten untuk {n.name}"

    # 1. Verifikasi HashTable (paths)
    assert len(fs.paths) == len(live_nodes), (
        f"Jumlah paths ({len(fs.paths)}) != live_nodes ({len(live_nodes)})"
    )
    for n in live_nodes:
        assert fs.paths.contains(n.path), f"Path {n.path} hilang dari paths"
        assert fs.paths.get(n.path) is n, f"Object di paths[{n.path}] tidak cocok"

    path_entries = 0
    for bucket in fs.paths.buckets:
        for key, val in bucket:
            path_entries += 1
            assert val in live_nodes, f"Node mati tertinggal di paths: {key}"
            assert val.path == key, f"Key {key} tidak cocok dengan val.path {val.path}"
    assert path_entries == len(live_nodes), "Total entri bucket paths tidak sesuai"

    # 2. Verifikasi BST children tiap folder
    for n in live_nodes:
        if n.is_folder():
            assert n.children is not None, f"Folder {n.path} tidak punya BST children"
            expected_children = [c for c in live_nodes if c.parent is n]
            expected_sorted = sorted(expected_children, key=lambda item: item.name)

            assert len(n.children) == len(expected_sorted), (
                f"len(children) pada {n.path} ({len(n.children)}) != {len(expected_sorted)}"
            )

            inorder_raw = n.children.inorder()
            inorder_nodes = [fs._extract_child_node(n, item) for item in inorder_raw]
            assert inorder_nodes == expected_sorted, (
                f"Urutan inorder BST pada {n.path} tidak sesuai"
            )

            for child in expected_sorted:
                assert n.children.search(child.name) == child.id, (
                    f"BST search '{child.name}' di {n.path} tidak mengembalikan id {child.id}"
                )
        else:
            assert n.children is None, f"Non-folder {n.path} tidak boleh punya children"

    # 3. Verifikasi BTree (size_index)
    live_files = [n for n in live_nodes if n.is_file()]
    expected_files_sorted = sorted(live_files, key=lambda f: (f.size, f.id))
    assert len(fs.size_index) == len(expected_files_sorted), (
        f"len(size_index) ({len(fs.size_index)}) != jumlah file hidup ({len(expected_files_sorted)})"
    )

    indexed_files = fs.size_index.range_search((0, -1), (float("inf"), float("inf")))
    assert indexed_files == expected_files_sorted, (
        "Isi BTree size_index tidak sama persis dengan file yang masih hidup"
    )

    # 4. Verifikasi Graph (vertices, contain edges, link edges)
    trav = fs.graph.traverse(0, follow_links=False)
    trav_ids = [item[0] for item in trav]
    assert len(trav_ids) == len(live_ids), (
        f"Jumlah vertex terjangkau di graph ({len(trav_ids)}) != live_nodes ({len(live_ids)})"
    )
    assert set(trav_ids) == set(live_ids), "Set vertex di graph berbeda dengan live_nodes"

    for n in live_nodes:
        out_edges = fs.graph.out_edges(n.id)
        contain_targets = []
        link_targets = []
        for edge in out_edges:
            dst, kind = edge[0], edge[1]
            if kind == "contain":
                contain_targets.append(dst)
            elif kind == "link":
                link_targets.append(dst)

        if n.is_folder():
            expected_child_ids = sorted([c.id for c in live_nodes if c.parent is n])
            assert sorted(contain_targets) == expected_child_ids, (
                f"Contain edges dari {n.path} tidak cocok"
            )
        else:
            assert contain_targets == [], f"Non-folder {n.path} tidak boleh punya contain edge"

        if n.is_link():
            target_node = fs.paths.get(n.target_path)
            if target_node is not None:
                assert fs.graph.has_link_target(n.id), f"Link hidup {n.path} kehilangan target di graph"
                assert not fs.is_broken(n), f"is_broken({n.path}) harusnya False"
                assert link_targets == [target_node.id], (
                    f"Link edge {n.path} harus menuju {target_node.id}, dapat {link_targets}"
                )
            else:
                assert not fs.graph.has_link_target(n.id), f"Broken link {n.path} masih punya edge di graph"
                assert fs.is_broken(n), f"is_broken({n.path}) harusnya True"
                assert link_targets == [], f"Broken link {n.path} tidak boleh punya link edge"
        else:
            assert link_targets == [], f"Non-link {n.path} tidak boleh punya link edge"

    # 5. Verifikasi waiting_links konsisten dengan live link nodes
    live_links = [n for n in live_nodes if n.is_link()]
    total_waiters = 0
    for bucket in fs.waiting_links.buckets:
        for target_path, waiters in bucket:
            assert len(waiters) > 0, f"Daftar waiting_links kosong untuk {target_path}"
            for lnk in waiters:
                total_waiters += 1
                assert lnk in live_links, f"Link mati tertinggal di waiting_links[{target_path}]"
                assert lnk.target_path == target_path, "Target path di waiting_links tidak sesuai"
    assert total_waiters == len(live_links), "Jumlah entri waiting_links != jumlah link hidup"
    for lnk in live_links:
        waiters = fs.waiting_links.get(lnk.target_path)
        assert waiters is not None and lnk in waiters, f"Link {lnk.path} tidak terdaftar di waiting_links"


class TestFileSystem(unittest.TestCase):
    def test_initial_state_and_path_helpers(self):
        fs = FileSystem(btree_order=4)
        self.assertEqual(fs.root.path, "/")
        self.assertIs(fs.cwd, fs.root)
        self.assertEqual(fs.ls(), [])
        self.assertEqual(fs.item_count(fs.root), 0)

        self.assertEqual(normalize_path("/a/b/../c/./d"), "/a/c/d")
        self.assertEqual(normalize_path("../../x", base="/a/b/c"), "/a/x")
        self.assertEqual(normalize_path("../../../..", base="/a"), "/")
        self.assertEqual(join_path("/", "docs"), "/docs")
        self.assertEqual(join_path("/docs", "note.txt"), "/docs/note.txt")
        check_consistency(fs)

    def test_mkdir_touch_ls_stat_and_validation(self):
        fs = FileSystem(btree_order=4)
        f_zeta = fs.mkdir("zeta")
        f_alpha = fs.mkdir("alpha")
        file_b = fs.touch("beta.txt", size=120)
        file_a = fs.touch("aardvark.log", size=0)

        # ls harus urut alfabetis sesuai inorder BST
        self.assertEqual(fs.ls(), [file_a, f_alpha, file_b, f_zeta])
        self.assertEqual(fs.item_count(fs.root), 4)

        # stat relatif, absolut, titik, dan symlink (tidak dereference)
        self.assertIs(fs.stat("alpha"), f_alpha)
        self.assertIs(fs.stat("/beta.txt"), file_b)
        self.assertIs(fs.stat("."), fs.root)
        self.assertIs(fs.stat(".."), fs.root)

        lnk = fs.ln("/beta.txt", "beta_link")
        self.assertIs(fs.stat("beta_link"), lnk)
        self.assertTrue(fs.stat("beta_link").is_link())

        # Validasi error
        invalid_names = ["", "a/b", ".", "..", "alpha"]
        for bad in invalid_names:
            with self.assertRaises(FsError):
                fs.mkdir(bad)
            with self.assertRaises(FsError):
                fs.touch(bad, 10)

        for bad_size in [-1, True, False, 3.14, "100"]:
            with self.assertRaises(FsError):
                fs.touch("valid_name", size=bad_size)

        with self.assertRaises(FsError):
            fs.item_count(file_b)
        with self.assertRaises(FsError):
            fs.is_broken(file_b)

        check_consistency(fs)

    def test_cd_navigation_symlinks_and_errors(self):
        fs = FileSystem(btree_order=4)
        docs = fs.mkdir("docs")
        fs.cd("docs")
        self.assertIs(fs.cwd, docs)

        sub = fs.mkdir("sub")
        fs.touch("readme.md", size=50)
        fs.cd("./sub")
        self.assertIs(fs.cwd, sub)

        # Navigasi titik satu dan titik dua
        fs.cd(".")
        self.assertIs(fs.cwd, sub)
        fs.cd("..")
        self.assertIs(fs.cwd, docs)
        fs.cd("..")
        self.assertIs(fs.cwd, fs.root)
        fs.cd("..")
        self.assertIs(fs.cwd, fs.root)

        # Masuk lewat rantai symlink folder
        fs.ln("/docs/sub", "link_to_sub")
        fs.ln("link_to_sub", "chain_link")
        fs.cd("chain_link")
        self.assertIs(fs.cwd, sub)
        fs.cd("/")
        self.assertIs(fs.cwd, fs.root)

        # Error cd ke file biasa & symlink ke file biasa
        fs.ln("/docs/readme.md", "link_to_file")
        with self.assertRaises(FsError):
            fs.cd("/docs/readme.md")
        with self.assertRaises(FsError):
            fs.cd("link_to_file")
        with self.assertRaises(FsError):
            fs.cd("/tidak_ada")

        # Error cd ke broken link
        fs.ln("/belum_ada", "broken_dir_link")
        with self.assertRaises(FsError):
            fs.cd("broken_dir_link")

        # Error cd ke symlink cycle (mandiri & saling menunjuk)
        fs.ln("/self_loop", "self_loop")
        with self.assertRaises(FsError):
            fs.cd("self_loop")

        fs.ln("/loop_b", "loop_a")
        fs.ln("/loop_a", "loop_b")
        with self.assertRaises(FsError):
            fs.cd("loop_a")

        self.assertIs(fs.cwd, fs.root)
        check_consistency(fs)

    def test_broken_link_revive_and_rebreak_lifecycle(self):
        fs = FileSystem(btree_order=4)

        # 1. Buat link sebelum target ada -> broken
        lnk1 = fs.ln("/target_dir/data.txt", "link1")
        lnk2 = fs.ln("/target_dir/data.txt", "link2")
        self.assertTrue(fs.is_broken(lnk1))
        self.assertTrue(fs.is_broken(lnk2))
        check_consistency(fs)

        # 2. Buat folder target dan file target -> kedua link hidup lagi
        tdir = fs.mkdir("target_dir")
        fs.cd("target_dir")
        fs.touch("data.txt", size=256)
        fs.cd("/")

        self.assertFalse(fs.is_broken(lnk1))
        self.assertFalse(fs.is_broken(lnk2))
        check_consistency(fs)

        # 3. Hapus satu link -> link satunya tetap hidup
        fs.rm("link1")
        self.assertFalse(fs.is_broken(lnk2))
        check_consistency(fs)

        # 4. Hapus file target -> link2 kembali broken
        fs.cd("target_dir")
        fs.rm("data.txt")
        fs.cd("/")
        self.assertTrue(fs.is_broken(lnk2))
        check_consistency(fs)

        # 5. Buat ulang file target -> link2 hidup lagi
        fs.cd("target_dir")
        fs.touch("data.txt", size=512)
        fs.cd("/")
        self.assertFalse(fs.is_broken(lnk2))

        # 6. Hapus folder induk target secara rekursif -> link2 kembali broken
        self.assertEqual(fs.item_count(tdir), 1)
        fs.rm("target_dir")
        self.assertTrue(fs.is_broken(lnk2))
        check_consistency(fs)

    def test_find_size(self):
        fs = FileSystem(btree_order=4)
        fs.mkdir("folder_besar")
        f1 = fs.touch("tiny.txt", size=10)
        f2 = fs.touch("mid_a.txt", size=100)
        fs.cd("folder_besar")
        f3 = fs.touch("mid_b.txt", size=100)
        f4 = fs.touch("large.bin", size=500)
        fs.cd("/")
        fs.ln("/large.bin", "link_large")

        self.assertEqual(fs.find_size(0, 1000), [f1, f2, f3, f4])
        self.assertEqual(fs.find_size(100, 100), [f2, f3])
        self.assertEqual(fs.find_size(50, 499), [f2, f3])
        self.assertEqual(fs.find_size(600, 900), [])

        with self.assertRaises(FsError):
            fs.find_size(200, 100)
        with self.assertRaises(FsError):
            fs.find_size(-5, 10)
        with self.assertRaises(FsError):
            fs.find_size(True, 10)

        fs.rm("mid_a.txt")
        self.assertEqual(fs.find_size(100, 100), [f3])
        check_consistency(fs)

    def test_recursive_rm_nested_hierarchy(self):
        fs = FileSystem(btree_order=4)
        root_dir = fs.mkdir("project")
        fs.ln("/project/src/main.py", "ext_link_to_main")

        fs.cd("project")
        src = fs.mkdir("src")
        docs = fs.mkdir("docs")
        fs.touch("README.md", size=40)

        fs.cd("src")
        fs.touch("main.py", size=300)
        utils = fs.mkdir("utils")
        fs.cd("utils")
        fs.touch("helper.py", size=150)
        fs.ln("/project/docs", "internal_link")

        fs.cd("/project/docs")
        fs.touch("guide.pdf", size=1024)
        fs.cd("/")

        self.assertEqual(fs.item_count(root_dir), 3)
        self.assertEqual(fs.item_count(src), 2)
        self.assertEqual(fs.item_count(utils), 2)
        self.assertEqual(fs.item_count(docs), 1)
        check_consistency(fs)

        # Hapus folder project secara rekursif
        fs.rm("project")

        self.assertEqual(len(fs.paths), 2)  # hanya "/" dan "/ext_link_to_main"
        self.assertEqual(fs.find_size(0, 10000), [])
        ext_lnk = fs.stat("ext_link_to_main")
        self.assertTrue(fs.is_broken(ext_lnk))
        check_consistency(fs)

    def test_tree_normal_and_follow_links(self):
        fs = FileSystem(btree_order=4)
        real_dir = fs.mkdir("real_dir")
        fs.cd("real_dir")
        inner_file = fs.touch("inside.txt", size=64)
        fs.cd("/")

        # Rantai symlink: chain_start -> chain_mid -> real_dir
        chain_mid = fs.ln("/real_dir", "chain_mid")
        chain_start = fs.ln("/chain_mid", "chain_start")

        # Symlink ke file langsung
        file_link = fs.ln("/real_dir/inside.txt", "file_link")

        # Symlink cycle: cyc_a -> cyc_b -> cyc_a
        cyc_a = fs.ln("/cyc_b", "cyc_a")
        cyc_b = fs.ln("/cyc_a", "cyc_b")

        # 1. tree(follow_links=False)
        plain_tree = fs.tree(follow_links=False)
        plain_simplified = [(node.name, depth, is_cyc) for node, depth, is_cyc in plain_tree]
        self.assertEqual(
            plain_simplified,
            [
                ("chain_mid", 1, False),
                ("chain_start", 1, False),
                ("cyc_a", 1, False),
                ("cyc_b", 1, False),
                ("file_link", 1, False),
                ("real_dir", 1, False),
                ("inside.txt", 2, False),
            ],
        )

        # 2. tree(follow_links=True)
        # Target langsung dan target perantara disembunyikan agar isi target
        # tampil langsung di depth + 1 dari link awal tanpa bergeser 1 level
        followed_tree = fs.tree(follow_links=True)
        followed_simplified = [
            (node.name, depth, is_cyc) for node, depth, is_cyc in followed_tree
        ]
        self.assertEqual(
            followed_simplified,
            [
                ("chain_mid", 1, False),
                ("inside.txt", 2, False),
                ("chain_start", 1, False),
                ("inside.txt", 2, False),
                ("cyc_a", 1, True),
                ("cyc_b", 1, True),
                ("file_link", 1, False),
                ("real_dir", 1, False),
                ("inside.txt", 2, False),
            ],
        )
        check_consistency(fs)

    def test_random_simulation_600_steps(self):
        random.seed(42)
        rng = random.Random(42)
        fs = FileSystem(btree_order=5)

        folder_names = ["dir_a", "dir_b", "dir_c", "sub", "data", "logs", "tmp"]
        file_names = ["f1.txt", "f2.txt", "app.py", "notes.md", "img.png", "cfg.json"]
        link_names = ["lnk_1", "lnk_2", "lnk_3", "shortcut", "alias"]

        for step in range(600):
            action = rng.choices(
                ["mkdir", "touch", "ln", "cd", "rm", "ls", "stat", "find_size", "tree"],
                weights=[18, 22, 16, 16, 14, 4, 4, 3, 3],
                k=1,
            )[0]

            try:
                if action == "mkdir":
                    fs.mkdir(rng.choice(folder_names))

                elif action == "touch":
                    fs.touch(rng.choice(file_names), size=rng.randint(0, 2000))

                elif action == "ln":
                    live_paths = [n.path for n in fs.nodes if n is not None]
                    phantom_paths = [
                        "/dir_a/f1.txt",
                        "/dir_b/sub/app.py",
                        "/data/notes.md",
                        "/phantom_target",
                        "/lnk_1",
                        "/lnk_2",
                    ]
                    target = rng.choice(live_paths + phantom_paths)
                    fs.ln(target, rng.choice(link_names))

                elif action == "cd":
                    choices = ["..", ".", "/"] + [
                        item.name for item in fs.ls() if item.is_folder() or item.is_link()
                    ]
                    fs.cd(rng.choice(choices))

                elif action == "rm":
                    children = fs.ls()
                    if children:
                        victim = rng.choice(children)
                        fs.rm(victim.name)
                    else:
                        fs.rm("tidak_ada")

                elif action == "ls":
                    items = fs.ls()
                    names = [n.name for n in items]
                    self.assertEqual(names, sorted(names))

                elif action == "stat":
                    children = fs.ls()
                    if children:
                        target_item = rng.choice(children)
                        self.assertIs(fs.stat(target_item.name), target_item)
                    else:
                        self.assertIs(fs.stat("."), fs.cwd)

                elif action == "find_size":
                    lo = rng.randint(0, 1000)
                    hi = lo + rng.randint(0, 1000)
                    res = fs.find_size(lo, hi)
                    for item in res:
                        self.assertTrue(item.is_file())
                        self.assertGreaterEqual(item.size, lo)
                        self.assertLessEqual(item.size, hi)

                elif action == "tree":
                    follow = rng.choice([False, True])
                    entries = fs.tree(follow_links=follow)
                    for node, depth, is_cyc in entries:
                        self.assertIsNotNone(node)
                        self.assertGreaterEqual(depth, 1)
                        self.assertIsInstance(is_cyc, bool)

            except FsError:
                pass

            check_consistency(fs)


if __name__ == "__main__":
    unittest.main()