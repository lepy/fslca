from fslca import example_bom, write
from fslca.cli import main
from fslca.sdata_io import read


def _bom(tmp_path):
    path = tmp_path / "bom.json"
    assert main(["example", "bom", "-o", str(path)]) == 0
    return path


def test_compute_example(tmp_path, capsys):
    bom = _bom(tmp_path)
    capsys.readouterr()
    assert main(["compute", str(bom), "-o", str(tmp_path / "e.json")]) == 0
    out = capsys.readouterr()
    assert out.out.strip() == (
        "Total global warming potential: 11.19 / 15.83 / 24.08 kg CO2e (min / mode / max)"
    )
    assert "Example data for trying out the package, not verified emission factors" in out.err


def test_compute_with_factors_file(tmp_path, capsys):
    bom = _bom(tmp_path)
    fac = tmp_path / "f.json"
    assert main(["example", "factors", "-o", str(fac)]) == 0
    capsys.readouterr()
    assert main(["compute", str(bom), "--factors", str(fac), "-o", str(tmp_path / "e.json")]) == 0
    out = capsys.readouterr()
    assert "11.19 / 15.83 / 24.08" in out.out
    assert "Example data" not in out.err


def test_output_file(tmp_path):
    bom = _bom(tmp_path)
    target = tmp_path / "e.json"
    assert main(["compute", str(bom), "-o", str(target)]) == 0
    e = read(target)
    assert "gwp_mode" in e.df.columns
    assert e.metadata.get("gwp_total_mode").value > 15


def test_input_error_exit_2(tmp_path, capsys):
    broken = tmp_path / "k.json"
    broken.write_text("{not json", encoding="utf-8")
    assert main(["compute", str(broken), "-o", str(tmp_path / "e.json")]) == 2
    err = capsys.readouterr().err
    assert err and "Traceback" not in err

    bom = tmp_path / "negative.json"
    _bom(tmp_path)
    obj = example_bom()
    obj.df.loc[0, "mass_kg"] = -1.0
    write(obj, bom)
    assert main(["compute", str(bom), "-o", str(tmp_path / "e.json")]) == 2
    err = capsys.readouterr().err
    assert "mass" in err and "Traceback" not in err


def test_missing_file_exit_2(tmp_path, capsys):
    assert main(["compute", str(tmp_path / "does-not-exist.json"), "-o", str(tmp_path / "e.json")]) == 2
    assert "Traceback" not in capsys.readouterr().err


def test_example_files(tmp_path):
    for kind in ("bom", "factors"):
        target = tmp_path / f"{kind}.json"
        assert main(["example", kind, "-o", str(target)]) == 0
        assert read(target).df.shape[0] >= 2


def test_not_sdata_exit_2(tmp_path, capsys):
    for content in ("[]", "null", "{}", '{"a": 1}'):
        file = tmp_path / "x.json"
        file.write_text(content, encoding="utf-8")
        assert main(["compute", str(file), "-o", str(tmp_path / "e.json")]) == 2
        err = capsys.readouterr().err
        assert "sdata" in err and "Traceback" not in err


def test_bom_without_mass_exit_2(tmp_path, capsys):
    obj = example_bom()
    del obj.df["mass_kg"]
    file = tmp_path / "b.json"
    write(obj, file)
    assert main(["compute", str(file), "-o", str(tmp_path / "e.json")]) == 2
    err = capsys.readouterr().err
    assert "mass_kg" in err and "Traceback" not in err


def test_bom_in_grams_exit_2(tmp_path, capsys):
    obj = example_bom()
    obj.set_column("mass_kg", unit="g")
    file = tmp_path / "g.json"
    write(obj, file)
    assert main(["compute", str(file), "-o", str(tmp_path / "e.json")]) == 2
    err = capsys.readouterr().err
    assert "'g'" in err and "Traceback" not in err


def test_note_only_after_valid_input(tmp_path, capsys):
    obj = example_bom()
    obj.df.loc[0, "mass_kg"] = -1.0
    file = tmp_path / "n.json"
    write(obj, file)
    assert main(["compute", str(file), "-o", str(tmp_path / "e.json")]) == 2
    assert "Note:" not in capsys.readouterr().err


def test_no_openpyxl_warning_on_stderr(tmp_path):
    import subprocess
    import sys

    bom = _bom(tmp_path)
    proc = subprocess.run(
        [sys.executable, "-m", "fslca.cli", "compute", str(bom), "-o", str(tmp_path / "e.json")],
        capture_output=True, text=True,
    )
    assert proc.returncode == 0
    assert "openpyxl" not in proc.stderr
    assert proc.stderr.startswith("Note: ")
