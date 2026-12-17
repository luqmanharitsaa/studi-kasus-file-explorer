# CLI Virtual File Explorer

File explorer in-memory untuk tugas Algoritma & Struktur Data. Program tidak membaca atau mengubah disk asli.

Anggota: Luqman Harits Abdul Aziz, Muhammad Rasyid Setyadi Dwi Putra

## Pembagian tugas

| Bagian | Pemilik |
|---|---|
| Hash table (`explorer/hash_table.py`) | Luqman |
| B-tree (`explorer/btree.py`) | Luqman |
| BST (`explorer/bst.py`) | Rasyid |
| Directed graph (`explorer/graph.py`) | Rasyid |
| Node, filesystem (`explorer/node.py`, `explorer/filesystem.py`) | Luqman |
| CLI & entry point (`explorer/cli.py`, `main.py`) | Rasyid |
| Eksperimen (`experiments.py`), debugging | Rasyid |
| Unit test BST, graph, CLI (`tests/test_bst.py`, `tests/test_graph.py`, `tests/test_cli.py`) | Rasyid |
| Unit test hash table, B-tree, filesystem (`tests/test_hash_table.py`, `tests/test_btree.py`, `tests/test_filesystem.py`) | Luqman |

Kontrak API dan alur kerja Git ada di `DESIGN.md`.

## Kebutuhan

- Python 3.13
- Tanpa dependency eksternal

## Menjalankan

```
python main.py
```

Order B-tree bisa diatur, minimal 3, default 16:

```
python main.py --order 3
```

## Menjalankan test

Semua test:

```
python -m unittest discover -s tests -t .
```

Per bagian, misalnya `python -m unittest tests.test_filesystem`:

| File | Isi |
|---|---|
| `tests/test_hash_table.py` | insert, lookup, delete, collision, resize di batas load factor 0.75 |
| `tests/test_bst.py` | insert, search, 3 kasus delete, inorder, tinggi, node dikunjungi |
| `tests/test_btree.py` | split di order 3, 4, 5, 16, 128, range search, lazy delete, node dikunjungi |
| `tests/test_graph.py` | edge containment dan link, cycle, broken link |
| `tests/test_filesystem.py` | konsistensi keempat index setelah setiap command, termasuk 600 command acak |
| `tests/test_cli.py` | parsing command dan format output |

## Menjalankan eksperimen

```
python experiments.py
```

- Eksperimen 1: 1.000 nama di-insert ke BST secara terurut lalu acak. Mencetak tinggi pohon dan
  jumlah node yang dikunjungi saat insert dan search.
- Eksperimen 2: 10.000 file di B-tree order 3, 16, dan 128. Mencetak tinggi, jumlah node, dan
  jumlah node yang dikunjungi `find --size` untuk range sempit, sedang (sekitar 1% data), dan
  lebar (sekitar 50% data).

Seed random tetap, jadi hasilnya sama setiap kali dijalankan.

## Struktur

```
explorer/
  node.py         Node (file, folder, link)
  hash_table.py   full path -> node
  bst.py          isi folder, urut nama
  btree.py        index ukuran file
  graph.py        edge containment dan symlink
  filesystem.py   integrasi semua index
  cli.py          REPL dan parser command
main.py           entry point
experiments.py    eksperimen BST dan B-tree
tests/            unit test
DESIGN.md         keputusan desain
AI_DISCLOSURE.md  catatan pemakaian AI
```

## Command

| Command | Perilaku | Struktur data |
|---|---|---|
| `mkdir <name>` | Membuat folder di folder saat ini. Nama duplikat ditolak | BST (cek duplikat), hash table, graph |
| `touch <name> --size <n>` | Membuat file berukuran `n` byte (default 0). Bentuk singkat `touch <name> <n>` juga diterima | BST, hash table, B-tree, graph |
| `ln <target> <name>` | Membuat symlink ke path `target`. Target boleh belum ada (link langsung broken) | hash table, graph |
| `cd [path]` | Pindah folder. Tanpa argumen ke `/`. Mendukung path absolut, relatif, `.`, `..`, dan link ke folder | hash table |
| `ls` | Isi folder saat ini, urut nama | BST (inorder traversal) |
| `stat <path>` | Info node: nama, path, jenis, ukuran (file), jumlah isi (folder), target (link) | hash table |
| `tree [--follow-links]` | Pohon mulai dari folder saat ini. Dengan `--follow-links`, isi target link ikut ditampilkan dan cycle ditandai `[CYCLE]` | graph |
| `find --size <min>..<max>` | File dengan ukuran di rentang inklusif, urut ukuran | B-tree (range search) |
| `rm <name>` | Menghapus file, link, atau folder beserta seluruh isinya dari semua index | semua |
| `help`, `exit` | Bantuan, keluar | - |

Nama untuk `mkdir`, `touch`, `ln`, dan `rm` harus berada di folder saat ini: tidak boleh kosong,
mengandung `/`, atau berupa `.` / `..`.

Link menyimpan path target. Link yang targetnya tidak ada ditampilkan `[BROKEN]`, dan otomatis valid
lagi kalau path target dibuat ulang.

### Contoh sesi

```
/> mkdir dokumen
/> touch catatan.txt --size 120
/> cd dokumen
/dokumen> touch tugas.pdf --size 5000
/dokumen> touch laporan.docx --size 800
/dokumen> cd ..
/> ln /dokumen pintasan
/> ln / balik
/> ls
balik -> /
catatan.txt  120 B
dokumen/
pintasan -> /dokumen
/> find --size 100..1000
/catatan.txt  120 B
/dokumen/laporan.docx  800 B
2 files found
/> tree --follow-links
/
├── balik -> / [CYCLE]
├── catatan.txt  120 B
├── dokumen/
│   ├── laporan.docx  800 B
│   └── tugas.pdf  5000 B
└── pintasan -> /dokumen
    ├── laporan.docx  800 B
    └── tugas.pdf  5000 B
/> rm dokumen
/> ls
balik -> /
catatan.txt  120 B
pintasan -> /dokumen [BROKEN]
```