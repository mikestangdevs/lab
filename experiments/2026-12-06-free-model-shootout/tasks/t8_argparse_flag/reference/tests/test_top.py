from wc_tool import main


def test_top_limits_lines(tmp_path, capsys):
    p = tmp_path / "t.txt"
    p.write_text("a a a b b c")
    assert main([str(p), "--top", "2"]) == 0
    assert capsys.readouterr().out == "3\ta\n2\tb\n"
