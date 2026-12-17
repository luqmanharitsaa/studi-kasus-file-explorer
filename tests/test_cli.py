import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from explorer.cli import CLI


class TestCLI(unittest.TestCase):
    def test_execute_returns_lines_without_calling_print(self):
        cli = CLI()
        with patch("builtins.print") as mock_print:
            self.assertEqual(cli.execute(""), [])
            self.assertEqual(cli.execute("   "), [])
            self.assertEqual(cli.execute("mkdir docs"), [])
            self.assertEqual(cli.execute("ls"), ["docs/"])
            mock_print.assert_not_called()

    def test_touch_all_syntax_variations_and_invalid_sizes(self):
        cli = CLI()

        # Empat variasi sintaks touch yang valid
        self.assertEqual(cli.execute("touch default.txt"), [])
        self.assertEqual(cli.execute("touch positional.txt 25"), [])
        self.assertEqual(cli.execute("touch flag_after.txt --size 50"), [])
        self.assertEqual(cli.execute("touch --size 100 flag_before.txt"), [])

        self.assertEqual(
            cli.execute("ls"),
            [
                "default.txt  0 B",
                "flag_after.txt  50 B",
                "flag_before.txt  100 B",
                "positional.txt  25 B",
            ],
        )

        # Input size salah (negatif, bukan integer, argumen kurang/berlebih)
        invalid_commands = [
            "touch neg1.txt -1",
            "touch neg2.txt --size -10",
            "touch --size -5 neg3.txt",
            "touch text_size.txt abc",
            "touch float_size.txt --size 12.5",
            "touch --size abc text_size2.txt",
            "touch",
            "touch --size",
            "touch only_flag.txt --size",
            "touch --size 10",
        ]
        for cmd in invalid_commands:
            out = cli.execute(cmd)
            self.assertEqual(len(out), 1, f"Seharusnya 1 baris error untuk: {cmd}")
            self.assertTrue(
                out[0].startswith("Error:"),
                f"Seharusnya diawali 'Error:' untuk '{cmd}', dapat: {out}",
            )

        # Pastikan file gagal tidak masuk ke direktori
        self.assertEqual(len(cli.execute("ls")), 4)

    def test_ls_formatting_folder_file_and_links(self):
        cli = CLI()
        self.assertEqual(cli.execute("mkdir src"), [])
        self.assertEqual(cli.execute("touch main.py 128"), [])
        self.assertEqual(cli.execute("ln /src src_link"), [])
        self.assertEqual(cli.execute("ln /tidak_ada broken_link"), [])

        self.assertEqual(
            cli.execute("ls"),
            [
                "broken_link -> /tidak_ada [BROKEN]",
                "main.py  128 B",
                "src/",
                "src_link -> /src",
            ],
        )

        # Hapus target asli sehingga src_link berubah menjadi broken
        self.assertEqual(cli.execute("rm src"), [])
        self.assertEqual(
            cli.execute("ls"),
            [
                "broken_link -> /tidak_ada [BROKEN]",
                "main.py  128 B",
                "src_link -> /src [BROKEN]",
            ],
        )

    def test_stat_for_file_folder_and_links(self):
        cli = CLI()
        cli.execute("mkdir docs")
        cli.execute("touch docs/guide.txt 64")
        cli.execute("ln /docs/guide.txt guide_link")
        cli.execute("ln /ghost ghost_link")

        file_stat = cli.execute("stat /docs/guide.txt")
        self.assertEqual(file_stat[:4], [
            "Name: guide.txt",
            "Path: /docs/guide.txt",
            "Type: file",
            "Size: 64 B",
        ])
        self.assertTrue(file_stat[4].startswith("ID: "))

        folder_stat = cli.execute("stat /docs")
        self.assertEqual(folder_stat[:4], [
            "Name: docs",
            "Path: /docs",
            "Type: folder",
            "Items: 1",
        ])
        self.assertTrue(folder_stat[4].startswith("ID: "))

        ok_link_stat = cli.execute("stat guide_link")
        self.assertEqual(ok_link_stat[:5], [
            "Name: guide_link",
            "Path: /guide_link",
            "Type: link",
            "Target: /docs/guide.txt",
            "Status: OK",
        ])
        self.assertTrue(ok_link_stat[5].startswith("ID: "))

        broken_link_stat = cli.execute("stat ghost_link")
        self.assertEqual(broken_link_stat[:5], [
            "Name: ghost_link",
            "Path: /ghost_link",
            "Type: link",
            "Target: /ghost",
            "Status: BROKEN",
        ])

        missing_stat = cli.execute("stat /tidak_ada")
        self.assertEqual(len(missing_stat), 1)
        self.assertTrue(missing_stat[0].startswith("Error:"))

    def test_find_size_range_and_empty_result(self):
        cli = CLI()
        cli.execute("mkdir sub")
        cli.execute("touch tiny.txt 5")
        cli.execute("touch exact_low.txt 10")
        cli.execute("touch sub/mid.txt 55")
        cli.execute("touch sub/exact_high.txt 100")
        cli.execute("touch huge.txt 250")

        found_flag = cli.execute("find --size 10..100")
        self.assertEqual(
            sorted(found_flag),
            [
                "/exact_low.txt (10 B)",
                "/sub/exact_high.txt (100 B)",
                "/sub/mid.txt (55 B)",
            ],
        )

        # Sintaks alternatif find <min> <max>
        found_pos = cli.execute("find 10 100")
        self.assertEqual(sorted(found_pos), sorted(found_flag))

        # Rentang tanpa hasil
        self.assertEqual(cli.execute("find --size 500..1000"), ["No files found."])

        # Validasi batas rentang tidak valid
        self.assertTrue(cli.execute("find --size 100..10")[0].startswith("Error:"))
        self.assertTrue(cli.execute("find --size -5..50")[0].startswith("Error:"))
        self.assertTrue(cli.execute("find --size abc..50")[0].startswith("Error:"))

    def test_tree_and_tree_follow_links_branch_lines(self):
        cli = CLI()
        cli.execute("mkdir alpha")
        cli.execute("touch alpha/a1.txt 10")
        cli.execute("touch alpha/a2.txt 20")
        cli.execute("mkdir beta")
        cli.execute("ln /alpha link_alpha")
        cli.execute("cd beta")
        cli.execute("ln /alpha sub_link")
        cli.execute("touch z.txt 30")
        cli.execute("cd /")

        # Tanpa --follow-links: link tidak ditelusuri isinya
        self.assertEqual(
            cli.execute("tree"),
            [
                "/",
                "├── alpha/",
                "│   ├── a1.txt",
                "│   └── a2.txt",
                "├── beta/",
                "│   ├── sub_link -> /alpha",
                "│   └── z.txt",
                "└── link_alpha -> /alpha",
            ],
        )

        # Dengan --follow-links: isi target link ikut tampil dengan indentasi yang tepat
        self.assertEqual(
            cli.execute("tree --follow-links"),
            [
                "/",
                "├── alpha/",
                "│   ├── a1.txt",
                "│   └── a2.txt",
                "├── beta/",
                "│   ├── sub_link -> /alpha",
                "│   │   ├── a1.txt",
                "│   │   └── a2.txt",
                "│   └── z.txt",
                "└── link_alpha -> /alpha",
                "    ├── a1.txt",
                "    └── a2.txt",
            ],
        )

    def test_tree_broken_and_cycle_labels(self):
        cli = CLI()
        cli.execute("mkdir loop_dir")
        cli.execute("ln /loop_dir loop_dir/self_ref")
        cli.execute("ln /missing dead_ref")

        self.assertEqual(
            cli.execute("tree --follow-links"),
            [
                "/",
                "├── dead_ref -> /missing [BROKEN]",
                "└── loop_dir/",
                "    └── self_ref -> /loop_dir [CYCLE]",
            ],
        )

    def test_unknown_command_unclosed_quote_and_navigation_errors(self):
        cli = CLI()

        unknown = cli.execute("copy a b")
        self.assertEqual(
            unknown,
            ["Error: Unknown command 'copy'. Type 'help' for available commands."],
        )

        unclosed = cli.execute('mkdir "folder tanpa tutup')
        self.assertEqual(len(unclosed), 1)
        self.assertTrue(unclosed[0].startswith("Error:"))

        bad_cd = cli.execute("cd /folder_tidak_ada")
        self.assertEqual(len(bad_cd), 1)
        self.assertTrue(bad_cd[0].startswith("Error:"))

        self.assertEqual(cli.execute("pwd"), ["/"])
        self.assertTrue(len(cli.execute("help")) > 0)


if __name__ == "__main__":
    unittest.main()