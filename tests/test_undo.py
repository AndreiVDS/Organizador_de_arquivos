from organizador.cli import main
from organizador.history import FILE_NAME


def make(folder, *names):
    for n in names:
        (folder / n).write_text(n, encoding="utf-8")


def test_undo_puts_files_back(tmp_path):
    make(tmp_path, "a.pdf", "b.png")
    assert main([str(tmp_path)]) == 0
    assert not (tmp_path / "a.pdf").exists()

    assert main([str(tmp_path), "--undo"]) == 0
    assert (tmp_path / "a.pdf").read_text(encoding="utf-8") == "a.pdf"
    assert (tmp_path / "b.png").is_file()


def test_undo_only_reverts_the_last_run(tmp_path):
    make(tmp_path, "a.pdf")
    main([str(tmp_path)])
    make(tmp_path, "b.pdf")
    main([str(tmp_path)])

    main([str(tmp_path), "--undo"])
    assert (tmp_path / "b.pdf").is_file()  # second run undone
    assert (tmp_path / "PDF" / "a.pdf").is_file()  # first run kept


def test_undo_never_overwrites(tmp_path):
    make(tmp_path, "a.pdf")
    main([str(tmp_path)])
    (tmp_path / "a.pdf").write_text("new file with the same name", encoding="utf-8")

    main([str(tmp_path), "--undo"])
    assert (tmp_path / "a.pdf").read_text(encoding="utf-8") == "new file with the same name"
    assert (tmp_path / "a (1).pdf").read_text(encoding="utf-8") == "a.pdf"


def test_history_file_is_never_sorted(tmp_path):
    make(tmp_path, "a.pdf")
    main([str(tmp_path)])
    make(tmp_path, "b.pdf")
    main([str(tmp_path)])
    assert (tmp_path / FILE_NAME).is_file()


def test_dry_run_records_nothing_and_undo_with_no_history_is_ok(tmp_path):
    make(tmp_path, "a.pdf")
    main([str(tmp_path), "--dry-run"])
    assert not (tmp_path / FILE_NAME).exists()
    assert main([str(tmp_path), "--undo"]) == 0
