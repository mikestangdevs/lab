from wc_tool import main


def test_counts(tmp_path, capsys):
    p = tmp_path / "t.txt"
    p.write_text("b a b")
    assert main([str(p)]) == 0
    assert capsys.readouterr().out == "2\tb\n1\ta\n"
